"""Persistent entities. Core candidate keys are scoped to an experiment."""
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TypeDecorator


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UTCDateTime(TypeDecorator):
    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return value.astimezone(timezone.utc).replace(tzinfo=None) if value else None

    def process_result_value(self, value, dialect):
        return value.replace(tzinfo=timezone.utc) if value else None


class Base(DeclarativeBase):
    pass


class Entity:
    id: Mapped[str] = mapped_column(primary_key=True, default=lambda: str(uuid4()))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class SchemaVersion(Entity, Base):
    __tablename__ = "schema_version"
    version: Mapped[str] = mapped_column(unique=True)


class Dataset(Entity, Base):
    __tablename__ = "datasets"
    name: Mapped[str]
    split: Mapped[str | None]
    record_count: Mapped[int]
    checksum: Mapped[str]
    source_filename: Mapped[str | None]


class DatasetRecord(Entity, Base):
    __tablename__ = "dataset_records"
    __table_args__ = (UniqueConstraint("dataset_id", "record_key"),)
    dataset_id: Mapped[str] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"))
    record_key: Mapped[str]
    position: Mapped[int]
    split: Mapped[str | None]
    input: Mapped[str] = mapped_column(Text)
    expected_json: Mapped[Any] = mapped_column(JSON)
    metadata_json: Mapped[dict] = mapped_column(JSON)


class Experiment(Entity, Base):
    __tablename__ = "experiments"
    name: Mapped[str]
    engine: Mapped[str]
    provider: Mapped[str]
    model: Mapped[str]
    dataset_id: Mapped[str] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), index=True)
    holdout_dataset_id: Mapped[str | None] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"), index=True)
    config_json: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(index=True)
    stop_reason: Mapped[str | None]
    error: Mapped[str | None]
    current_generation: Mapped[int] = mapped_column(default=0)
    result_json: Mapped[dict | None] = mapped_column(JSON)
    metrics_json: Mapped[dict | None] = mapped_column(JSON)
    ledger_state_json: Mapped[dict | None] = mapped_column(JSON)
    event_seq: Mapped[int] = mapped_column(default=0)


class ExperimentChild:
    experiment_id: Mapped[str] = mapped_column(ForeignKey("experiments.id", ondelete="CASCADE"))


class Generation(Entity, ExperimentChild, Base):
    __tablename__ = "generations"
    __table_args__ = (UniqueConstraint("experiment_id", "index"),)
    index: Mapped[int]
    stats_json: Mapped[dict] = mapped_column(JSON)


class Candidate(Entity, ExperimentChild, Base):
    __tablename__ = "candidates"
    __table_args__ = (UniqueConstraint("experiment_id", "candidate_key"),)
    candidate_key: Mapped[str]
    generation: Mapped[int]
    parent_ids_json: Mapped[list] = mapped_column(JSON)
    operator: Mapped[str]
    status: Mapped[str]
    fitness: Mapped[float | None]
    feasible: Mapped[bool]
    quality: Mapped[float | None]
    mean_tokens: Mapped[float | None]
    mean_cost_usd: Mapped[float | None]
    fingerprint: Mapped[str]
    config_json: Mapped[dict] = mapped_column(JSON)
    violations_json: Mapped[list] = mapped_column(JSON)
    is_baseline: Mapped[bool]
    is_elite: Mapped[bool]


class Evaluation(Entity, Base):
    __tablename__ = "evaluations"
    __table_args__ = (UniqueConstraint("candidate_id", "split"),)
    candidate_id: Mapped[str] = mapped_column(ForeignKey("candidates.id", ondelete="CASCADE"))
    split: Mapped[str]
    aggregate_json: Mapped[dict] = mapped_column(JSON)


class Metric(Entity, ExperimentChild, Base):
    __tablename__ = "metrics"
    __table_args__ = (UniqueConstraint("experiment_id", "generation", "name"),)
    name: Mapped[str]
    value: Mapped[float]
    source: Mapped[str | None]
    generation: Mapped[int]


class BudgetEntry(Entity, ExperimentChild, Base):
    __tablename__ = "budget_ledger"
    __table_args__ = (UniqueConstraint("experiment_id", "category"),)
    category: Mapped[str]
    cost_usd: Mapped[float]
    tokens: Mapped[int]
    model_calls: Mapped[int]
    cache_hits: Mapped[int]
    limits_json: Mapped[dict] = mapped_column(JSON)


class Checkpoint(Entity, ExperimentChild, Base):
    __tablename__ = "checkpoints"
    __table_args__ = (UniqueConstraint("experiment_id", "generation"),)
    generation: Mapped[int]
    state_json: Mapped[dict] = mapped_column(JSON)


class Provider(Entity, Base):
    __tablename__ = "providers"
    name: Mapped[str] = mapped_column(unique=True)
    base_url: Mapped[str | None]
    options_json: Mapped[dict] = mapped_column(JSON)


class Artifact(Entity, ExperimentChild, Base):
    __tablename__ = "artifacts"
    __table_args__ = (UniqueConstraint("experiment_id", "kind"),)
    kind: Mapped[str]
    content: Mapped[str] = mapped_column(Text)


class EventLog(Entity, ExperimentChild, Base):
    __tablename__ = "event_logs"
    __table_args__ = (UniqueConstraint("experiment_id", "seq"),)
    seq: Mapped[int]
    type: Mapped[str]
    generation: Mapped[int]
    payload_json: Mapped[dict] = mapped_column(JSON)
