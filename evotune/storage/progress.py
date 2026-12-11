"""Persist the core runner's callback data inside the caller's transaction."""
from sqlalchemy import select

from evotune import report
from evotune.storage.models import (
    Artifact, BudgetEntry, Candidate, Checkpoint, Evaluation, EventLog, Generation, Metric,
)


def row_for(session, model, **identity):
    row = session.scalar(select(model).filter_by(**identity))
    if row is None:
        row = model(**identity)
        session.add(row)
    return row


def append_event(session, experiment, event_type, payload, generation=None):
    experiment.event_seq += 1
    session.add(EventLog(
        experiment_id=experiment.id, seq=experiment.event_seq, type=event_type,
        generation=experiment.current_generation if generation is None else generation,
        payload_json=payload,
    ))


def save_checkpoint(session, experiment_id, state):
    row_for(session, Checkpoint, experiment_id=experiment_id,
            generation=state["generation"]).state_json = state


def latest_checkpoint(session, experiment_id):
    return session.scalar(select(Checkpoint).filter_by(experiment_id=experiment_id)
                          .order_by(Checkpoint.generation.desc()).limit(1))


def save_candidate(session, experiment_id, candidate, clean):
    row = row_for(session, Candidate, experiment_id=experiment_id, candidate_key=candidate.id)
    summary = candidate.summary()
    summary.pop("id")
    summary["parent_ids_json"] = summary.pop("parent_ids")
    summary["violations_json"] = clean(summary.pop("violations"))
    summary["config_json"] = clean(candidate.config)
    for field, value in summary.items():
        setattr(row, field, value)
    session.flush()
    for aggregate in (candidate.dev, candidate.holdout):
        if aggregate is not None:
            row_for(session, Evaluation, candidate_id=row.id, split=aggregate.split
                    ).aggregate_json = clean(aggregate.model_dump(mode="json"))


def save_generation(session, experiment_id, stats, best):
    generation = stats["generation"]
    row_for(session, Generation, experiment_id=experiment_id, index=generation).stats_json = stats
    if best is None or best.dev is None:
        return
    metrics = {
        "quality": (best.dev.quality, None),
        "mean_tokens": (best.dev.mean_tokens, best.dev.token_source),
        "mean_cost_usd": (best.dev.mean_cost_usd, best.dev.cost_source),
        "mean_latency_s": (best.dev.mean_latency_s, "measured"),
        "fitness": (best.fitness, None),
    }
    for name, (value, source) in metrics.items():
        if value is not None:
            row = row_for(session, Metric, experiment_id=experiment_id, generation=generation, name=name)
            row.value, row.source = value, source


def save_usage(session, experiment, runner):
    expenditure = runner.ledger.summary()
    experiment.ledger_state_json = runner.ledger.state()
    baseline = runner.baseline.dev if runner.baseline else None
    info = baseline.model_dump(exclude={"records"}, mode="json") if baseline else None
    experiment.metrics_json = {
        "baseline": info,
        "best_fitness": runner.best_fitness,
        "fitness_params": runner.fparams.model_dump() | {"q_min": runner.fparams.q_min}
        if runner.fparams else None,
        "fitness_notes": runner.fnotes,
        "expenditure": expenditure,
        "cache": runner.cache.stats(),
    }
    for category, usage in expenditure["by_category"].items():
        row = row_for(session, BudgetEntry, experiment_id=experiment.id, category=category)
        for name, value in usage.items():
            setattr(row, name, value)
        row.limits_json = expenditure["limits"]


def save_artifacts(session, experiment_id, result):
    content = {
        "report_md": report.render_markdown(result),
        "export_json": report.export_config(result, "json"),
        "export_yaml": report.export_config(result, "yaml"),
        "metrics_csv": report.metrics_csv(result),
    }
    for kind, value in content.items():
        row_for(session, Artifact, experiment_id=experiment_id, kind=kind).content = value
