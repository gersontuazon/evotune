"""Experiment lifecycle, progress queries and result downloads."""
import json
from typing import Literal

from fastapi import APIRouter, Query, Request, Response
from sqlalchemy import delete, func, select

from evotune.api.schemas import APIError, ExperimentCreate, Resume, invalid
from evotune.api.schemas.security import check_provider_access, contains_credentials, redact
from evotune.core.budget import BudgetLedger
from evotune.core.config import ExperimentConfig
from evotune.core.evaluator import SCORERS
from evotune.core.states import RESUMABLE
from evotune.core.types import ExperimentStatus as S
from evotune.engines import get_engine
from evotune.runtime import registry
from evotune.runtime.scheduler import configured_provider, experiment_records, transition
from evotune.storage.models import Artifact, Candidate, Dataset, EventLog, Experiment, Generation
from evotune.storage.progress import latest_checkpoint

router = APIRouter(prefix="/v1/experiments", tags=["experiments"])


def conflict(message):
    return APIError(409, "conflict", message)


def get_experiment(session, experiment_id):
    row = session.get(Experiment, experiment_id)
    if row is None:
        raise APIError(404, "not_found", "Experiment not found")
    return row


def generation_stats(session, experiment_id):
    return list(session.scalars(select(Generation.stats_json)
        .filter_by(experiment_id=experiment_id).order_by(Generation.index)))


def experiment_response(row, *, summary=False):
    result = row.result_json or {}
    comparison = result.get("comparison") or None
    dev = (comparison or {}).get("dev") or {}
    best = result.get("best") or {}
    data = {
        "id": row.id, "name": row.name, "engine": row.engine, "provider": row.provider, "model": row.model,
        "status": row.status, "created_at": row.created_at, "updated_at": row.updated_at,
        "best_fitness": best.get("fitness", (row.metrics_json or {}).get("best_fitness")),
        "token_reduction_pct": dev.get("token_reduction_pct"),
        "quality_retention": dev.get("quality_retention"),
    }
    if not summary:
        data.update(config=row.config_json, stop_reason=row.stop_reason, error=row.error,
                    current_generation=row.current_generation, comparison=comparison,
                    notes=result.get("notes", []))
    return data


def validate_provider(config):
    if config.provider not in registry.available_providers():
        raise invalid("Unknown provider")
    if config.provider == "litellm":
        if not config.budget.max_cost_usd:
            raise invalid("Paid providers require max_cost_usd > 0")
        if not config.allow_remote:
            raise invalid("Remote providers require allow_remote=true")
    if set(config.provider_options) & {"pricing_path", "transport", "allow_remote"}:
        raise invalid("Invalid provider options")
    try:
        provider = configured_provider(config)
    except Exception:
        raise invalid("Provider is unavailable or its options are invalid") from None
    try:
        check_provider_access(config, provider)
    except ValueError as exc:
        raise invalid(redact(str(exc))) from None
    if config.provider in {"mock", "litellm"}:
        if config.model not in {model.id for model in provider.list_models()}:
            raise invalid("Unknown model or missing model pricing")


@router.post("", status_code=201)
def create_experiment(request: Request, config: ExperimentCreate):
    if not config.model.strip() or not config.name.strip():
        raise invalid("Experiment name and model must not be blank")
    payload = config.to_payload()
    try:
        json.dumps(payload, allow_nan=False)
    except (ValueError, RecursionError):
        raise invalid("Invalid experiment configuration") from None
    if redact(payload) != payload or contains_credentials(config.provider_options):
        raise invalid("Configure provider credentials through environment variables")
    validate_provider(config)
    if config.evaluator.scorer not in SCORERS:
        raise invalid("Unknown evaluator scorer")
    try:
        violations = get_engine(config.engine, config).validate_baseline(config.baseline)
    except (AttributeError, TypeError, ValueError, OverflowError):
        raise invalid("Invalid baseline configuration") from None
    if violations:
        raise invalid("Invalid baseline configuration", redact(violations))
    with request.app.state.database.transaction() as session:
        dataset = session.get(Dataset, config.dataset_id)
        if dataset is None:
            raise APIError(404, "not_found", "Dataset not found")
        if dataset.split == "holdout":
            raise invalid("A holdout dataset cannot be used as the development dataset")
        if config.holdout_dataset_id is not None:
            holdout = session.get(Dataset, config.holdout_dataset_id)
            if holdout is None:
                raise APIError(404, "not_found", "Holdout dataset not found")
            if dataset.split == "mixed" or holdout.id == dataset.id or holdout.split == "dev":
                raise invalid("Use separate development and holdout datasets or an internally split dataset")
        dev, holdout_records = experiment_records(session, config)
        combined = [record.id for record in dev + (holdout_records or [])]
        if not dev or len(combined) != len(set(combined)):
            raise invalid("Development records are required and dev/holdout record IDs must be disjoint")
        if config.evaluator.scorer in {"exact_match", "classification", "contains"} and any(
            record.expected is None for record in dev
        ):
            raise invalid("The selected scorer requires an expected value for each development record")
        row = Experiment(name=config.name, engine=config.engine, provider=config.provider, model=config.model,
                         config_json=payload, status=S.DRAFT, dataset_id=config.dataset_id,
                         holdout_dataset_id=config.holdout_dataset_id)
        session.add(row)
        session.flush()
        return experiment_response(row)


@router.get("")
def list_experiments(request: Request, status: S | None = None, engine: str | None = None,
                     limit: int = Query(50, ge=1, le=1000), offset: int = Query(0, ge=0)):
    query = select(Experiment)
    if status is not None:
        query = query.filter_by(status=status)
    if engine is not None:
        query = query.filter_by(engine=engine)
    with request.app.state.database.transaction() as session:
        total = session.scalar(select(func.count()).select_from(query.subquery()))
        rows = session.scalars(query.order_by(Experiment.created_at.desc(), Experiment.id)
                               .limit(limit).offset(offset))
        return {"items": [experiment_response(row, summary=True) for row in rows], "total": total}


@router.get("/{experiment_id}")
def get(request: Request, experiment_id: str):
    with request.app.state.database.transaction() as session:
        return experiment_response(get_experiment(session, experiment_id))


@router.post("/{experiment_id}/start", status_code=202)
def start(request: Request, experiment_id: str):
    with request.app.state.database.transaction() as session:
        row = get_experiment(session, experiment_id)
        if row.status != S.DRAFT:
            raise conflict("Only a draft experiment can be started")
        transition(session, row, S.QUEUED)
        session.flush()
        response = experiment_response(row)
    request.app.state.scheduler.wake.set()
    return response


@router.post("/{experiment_id}/stop", status_code=202)
def stop(request: Request, experiment_id: str):
    with request.app.state.database.transaction() as session:
        row = get_experiment(session, experiment_id)
        if row.status == S.QUEUED:
            transition(session, row, S.STOPPED)
            row.stop_reason = "stop_requested"
        elif row.status == S.RUNNING:
            transition(session, row, S.STOPPING)
        else:
            raise conflict("Only a queued or running experiment can be stopped")
        session.flush()
        return experiment_response(row)


@router.post("/{experiment_id}/resume", status_code=202)
def resume(request: Request, experiment_id: str, change: Resume | None = None):
    with request.app.state.database.transaction() as session:
        row = get_experiment(session, experiment_id)
        if row.status not in RESUMABLE:
            raise conflict("Experiment is not resumable")
        if row.status == S.FAILED and latest_checkpoint(session, row.id) is None:
            raise conflict("Failed experiment has no checkpoint")
        config = dict(row.config_json)
        old_budget = config["budget"]
        new_budget = (old_budget | change.budget.model_dump(exclude_unset=True)
                      if change and change.budget is not None else old_budget)
        if row.status == S.BUDGET_EXHAUSTED:
            resource = (row.stop_reason or "").split(":")[-1]
            field = {
                "cost_usd": "max_cost_usd", "tokens": "max_total_tokens",
                "model_calls": "max_model_calls", "runtime": "max_runtime_seconds",
            }.get(resource)
            if field is None or old_budget[field] is None or (
                new_budget[field] is not None and new_budget[field] <= old_budget[field]
            ):
                raise conflict("Raise the exhausted budget limit before resuming")
        config["budget"] = new_budget
        if new_budget["max_cost_usd"] <= 0 < old_budget["max_cost_usd"]:
            validate_provider(ExperimentCreate.model_validate(config))
        row.config_json = config
        row.stop_reason = row.error = row.result_json = None
        transition(session, row, S.QUEUED)
        session.flush()
        response = experiment_response(row)
    request.app.state.scheduler.wake.set()
    return response


@router.delete("/{experiment_id}", status_code=204)
def remove(request: Request, experiment_id: str):
    with request.app.state.database.transaction() as session:
        row = get_experiment(session, experiment_id)
        if row.status in {S.QUEUED, S.RUNNING, S.STOPPING}:
            raise conflict("Stop the experiment before deleting it")
        session.execute(delete(Experiment).where(Experiment.id == row.id))
    return Response(status_code=204)


@router.get("/{experiment_id}/metrics")
def metrics(request: Request, experiment_id: str):
    with request.app.state.database.transaction() as session:
        row = get_experiment(session, experiment_id)
        snapshot = dict(row.metrics_json) if row.metrics_json else {
            "baseline": None, "fitness_params": None, "fitness_notes": [],
            "expenditure": BudgetLedger.from_config(ExperimentConfig.model_validate(row.config_json)).summary(),
            "cache": {"entries": 0, "hits": 0, "misses": 0},
        }
        snapshot.pop("best_fitness", None)
        result = row.result_json or {}
        return snapshot | {"experiment_id": row.id, "status": row.status,
                           "generations": generation_stats(session, row.id),
                           "comparison": result.get("comparison") or None}


@router.get("/{experiment_id}/candidates")
def candidates(request: Request, experiment_id: str, generation: int | None = Query(None, ge=0),
               status: Literal["pending", "invalid", "evaluated", "rejected", "error"] | None = None,
               feasible: bool | None = None, sort: Literal["fitness", "generation"] = "fitness",
               limit: int = Query(50, ge=1, le=1000), offset: int = Query(0, ge=0)):
    query = select(Candidate).filter_by(experiment_id=experiment_id)
    for name, value in {"generation": generation, "status": status, "feasible": feasible}.items():
        if value is not None:
            query = query.filter_by(**{name: value})
    order = Candidate.fitness.desc().nulls_last() if sort == "fitness" else Candidate.generation
    with request.app.state.database.transaction() as session:
        get_experiment(session, experiment_id)
        total = session.scalar(select(func.count()).select_from(query.subquery()))
        rows = session.scalars(query.order_by(order, Candidate.candidate_key).limit(limit).offset(offset))
        return {"total": total, "items": [{
            "id": row.candidate_key, "generation": row.generation, "parent_ids": row.parent_ids_json,
            "operator": row.operator, "status": row.status, "fitness": row.fitness,
            "feasible": row.feasible, "quality": row.quality, "mean_tokens": row.mean_tokens,
            "mean_cost_usd": row.mean_cost_usd, "violations": row.violations_json,
            "is_baseline": row.is_baseline, "is_elite": row.is_elite, "fingerprint": row.fingerprint,
            "config": row.config_json,
        } for row in rows]}


@router.get("/{experiment_id}/events")
def events(request: Request, experiment_id: str, after: int | None = Query(None, ge=0),
           after_seq: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000)):
    cursor = after_seq if after is None else after
    with request.app.state.database.transaction() as session:
        row = get_experiment(session, experiment_id)
        records = list(session.scalars(select(EventLog).filter_by(experiment_id=row.id)
                       .where(EventLog.seq > cursor).order_by(EventLog.seq).limit(limit)))
        return {"items": [{
            "seq": event.seq, "type": event.type, "generation": event.generation,
            "payload": event.payload_json, "created_at": event.created_at,
        } for event in records], "last_seq": records[-1].seq if records else min(cursor, row.event_seq)}


def artifact(session, experiment_id, kind, media_type):
    content = session.scalar(select(Artifact.content).filter_by(experiment_id=experiment_id, kind=kind))
    if content is None:
        raise conflict("Experiment output is not available")
    return Response(content, media_type=media_type)


@router.get("/{experiment_id}/export", response_class=Response)
def export(request: Request, experiment_id: str, format: Literal["json", "yaml", "csv"] = "json"):
    kind, media_type = {
        "json": ("export_json", "application/json"),
        "yaml": ("export_yaml", "application/yaml"),
        "csv": ("metrics_csv", "text/csv"),
    }[format]
    with request.app.state.database.transaction() as session:
        if get_experiment(session, experiment_id).result_json is None:
            raise conflict("Experiment output is not available")
        return artifact(session, experiment_id, kind, media_type)


@router.get("/{experiment_id}/report")
def report(request: Request, experiment_id: str, format: Literal["md", "json"] = "md"):
    with request.app.state.database.transaction() as session:
        row = get_experiment(session, experiment_id)
        if row.result_json is None:
            raise conflict("Experiment output is not available")
        if format == "json":
            result_events = list(session.scalars(select(EventLog).filter_by(experiment_id=row.id)
                                  .order_by(EventLog.seq)))
            return row.result_json | {"events": [
                {"seq": item.seq, "type": item.type, "generation": item.generation,
                 "payload": item.payload_json} for item in result_events
            ]}
        return artifact(session, experiment_id, "report_md", "text/markdown")
