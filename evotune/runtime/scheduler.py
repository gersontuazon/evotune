"""Sequential DB-backed worker and adapter for the core checkpoint protocol."""
import logging
from datetime import timedelta
from threading import Event, Thread

from sqlalchemy import delete, select

from evotune.api.schemas.security import check_provider_access, redact
from evotune.core.config import ExperimentConfig
from evotune.core.evolution import EvolutionRunner, split_holdout
from evotune.core.states import TERMINAL, validate_transition
from evotune.core.types import DatasetRecord as CoreRecord
from evotune.core.types import ExperimentStatus as S
from evotune.runtime import registry
from evotune.storage.models import Dataset, DatasetRecord, Experiment, utcnow
from evotune.storage.progress import (
    append_event, latest_checkpoint, save_artifacts, save_candidate, save_checkpoint,
    save_generation, save_usage,
)

log = logging.getLogger(__name__)


def transition(session, experiment, target):
    source = experiment.status
    experiment.status = validate_transition(source, target).value
    append_event(session, experiment, "state_changed", {"from": source, "to": experiment.status})


def load_records(session, dataset_id, split=None):
    query = select(DatasetRecord).filter_by(dataset_id=dataset_id)
    if split is not None:
        query = query.filter_by(split=split)
    return [
        CoreRecord(id=row.record_key, input=row.input, expected=row.expected_json,
                   metadata=row.metadata_json)
        for row in session.scalars(query.order_by(DatasetRecord.position))
    ]


def experiment_records(session, config):
    dataset = session.get(Dataset, config.dataset_id)
    if config.holdout_dataset_id:
        return (load_records(session, dataset.id),
                load_records(session, config.holdout_dataset_id, "holdout")
                if session.get(Dataset, config.holdout_dataset_id).split == "mixed"
                else load_records(session, config.holdout_dataset_id))
    if dataset.split == "mixed":
        return load_records(session, dataset.id, "dev"), load_records(session, dataset.id, "holdout")
    records = load_records(session, dataset.id)
    if dataset.split == "dev":
        return records, []
    fraction = min(config.holdout_fraction, (len(records) - 1) / max(len(records), 1))
    return split_holdout(records, fraction, config.seed)


def configured_provider(config):
    options = config.provider_options.copy()
    if config.provider == "litellm":
        # LiteLLM requires its own opt-in in addition to the core budget guard.
        options["allow_remote"] = config.allow_remote
    return registry.get_provider(config.provider, **options)


class CheckpointWriter:
    def __init__(self, database):
        self.database = database

    def save(self, key, state):
        with self.database.transaction() as session:
            save_checkpoint(session, key, redact(state))


class PersistentRunner(EvolutionRunner):
    """Resume a partially evaluated generation using core's existing population."""
    _continue_generation = False

    def _restore(self, state):
        super()._restore(state)
        self._continue_generation = not self.stats or self.stats[-1]["generation"] != self.gen
        if self._continue_generation:
            # Core resumes a completed generation and advances before evaluating.
            self.gen -= 1

    def _next_generation(self):
        if self._continue_generation:
            self.gen += 1
            self._continue_generation = False
        else:
            super()._next_generation()

    def emit(self, event_type, payload=None):
        if event_type in {"experiment_failed", "validation_failed"}:
            payload = redact(payload)
            if event_type == "experiment_failed":
                payload = {"error": "Experiment execution failed"}
        super().emit(event_type, payload)


class Scheduler:
    def __init__(self, database):
        self.database = database
        self.wake = Event()
        self.closing = Event()
        self.worker = Thread(target=self._work, name="evotune-worker", daemon=True)

    def start(self, retention_days=None):
        with self.database.transaction() as session:
            for experiment in session.scalars(select(Experiment).where(
                Experiment.status.in_([S.RUNNING, S.STOPPING])
            )):
                experiment.stop_reason = "server_restarted"
                transition(session, experiment, S.STOPPED)
            if retention_days is not None:
                cutoff = utcnow() - timedelta(days=retention_days)
                session.execute(delete(Experiment).where(
                    Experiment.status.in_(TERMINAL), Experiment.updated_at < cutoff,
                ))
        self.worker.start()
        self.wake.set()

    def close(self):
        self.closing.set()
        self.wake.set()
        self.worker.join()

    def _work(self):
        while not self.closing.is_set():
            self.wake.wait()
            self.wake.clear()
            try:
                while not self.closing.is_set():
                    with self.database.transaction() as session:
                        experiment = session.scalar(select(Experiment)
                            .where(Experiment.status == S.QUEUED)
                            .order_by(Experiment.updated_at, Experiment.id).limit(1))
                        if experiment is None:
                            break
                        transition(session, experiment, S.RUNNING)
                    self._run(experiment.id)
            except Exception:
                log.error("Experiment worker could not process the queue")

    def _run(self, experiment_id):
        runner = None
        try:
            with self.database.transaction() as session:
                experiment = session.get(Experiment, experiment_id)
                config = ExperimentConfig.model_validate(experiment.config_json)
                dev, holdout = experiment_records(session, config)
                checkpoint = latest_checkpoint(session, experiment_id)
                state = checkpoint.state_json if checkpoint else None
                ledger = experiment.ledger_state_json

            def should_stop():
                with self.database.transaction() as session:
                    experiment = session.get(Experiment, experiment_id)
                    return self.closing.is_set() or experiment.status == S.STOPPING

            def on_event(kind, event):
                payload = redact(event["payload"])
                generation = max(0, event["generation"])
                with self.database.transaction() as session:
                    experiment = session.get(Experiment, experiment_id)
                    experiment.current_generation = generation
                    append_event(session, experiment, kind, payload, generation)
                    save_usage(session, experiment, runner)
                    if "candidate_id" in payload:
                        save_candidate(session, experiment_id, runner.pop.archive[payload["candidate_id"]], redact)
                    if kind in {"generation_started", "generation_completed", "experiment_stopped"}:
                        for candidate in runner.pop.members():
                            save_candidate(session, experiment_id, candidate, redact)
                        if runner.baseline is not None and not runner._continue_generation:
                            save_checkpoint(session, experiment_id, redact(runner.checkpoint()))
                    if kind == "generation_completed":
                        best = runner.pop.archive[payload["best_candidate_id"]]
                        save_generation(session, experiment_id, payload, best)
                    if kind == "holdout_evaluated":
                        for candidate in runner.pop.archive.values():
                            if candidate.holdout is not None:
                                save_candidate(session, experiment_id, candidate, redact)

            provider = configured_provider(config)
            check_provider_access(config, provider)
            runner = PersistentRunner(
                config, dev, holdout, provider=provider, experiment_id=experiment_id, on_event=on_event,
                should_stop=should_stop, checkpoint_store=CheckpointWriter(self.database),
            )
            if state and state["baseline_id"]:
                # Core compares the complete config, including the old budget.
                state["config"] = config.to_payload()
                state["ledger"] = ledger or state["ledger"]
                runner.engine.validate_baseline(config.baseline)
            else:
                state = None
                if ledger:
                    runner.ledger.load_state(ledger)
            result = runner.run(resume_from=state)
            with self.database.transaction() as session:
                experiment = session.get(Experiment, experiment_id)
                if experiment.status == S.STOPPING and result.status in {S.COMPLETED, S.VALIDATION_FAILED}:
                    result.status = S.STOPPED
                    result.stop_reason = "stop_requested"
                transition(session, experiment, result.status)
                result.error = ("Experiment execution failed" if result.status == S.FAILED
                                else redact(result.error))
                experiment.stop_reason = result.stop_reason
                experiment.error = result.error
                payload = redact(result.model_dump(mode="json", exclude={"events"}))
                experiment.result_json = payload
                for candidate in runner.pop.archive.values():
                    save_candidate(session, experiment_id, candidate, redact)
                save_usage(session, experiment, runner)
                save_artifacts(session, experiment_id, payload)
        except Exception:
            log.error("Experiment execution failed")
            with self.database.transaction() as session:
                experiment = session.get(Experiment, experiment_id)
                transition(session, experiment, S.FAILED)
                experiment.error = "Experiment execution failed"
                append_event(session, experiment, "experiment_failed", {"error": experiment.error})
