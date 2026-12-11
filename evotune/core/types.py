"""Core data types shared by engines, evaluator, runner and API."""
from __future__ import annotations

import hashlib
import json
from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

TokenSource = Literal["measured", "provider_reported", "estimated"]
CostSource = Literal["measured", "provider_reported", "estimated", "unavailable"]


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def fingerprint(obj: Any) -> str:
    """Stable SHA-256 of a JSON-serialisable object (used for dedup + cache keys)."""
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


class ExperimentStatus(str, Enum):
    DRAFT = "draft"
    QUEUED = "queued"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    COMPLETED = "completed"
    FAILED = "failed"
    BUDGET_EXHAUSTED = "budget_exhausted"
    VALIDATION_FAILED = "validation_failed"


class DatasetRecord(BaseModel):
    id: str
    input: str
    expected: Any = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    def content_hash(self) -> str:
        return fingerprint(self.model_dump())


class ExecutionTrace(BaseModel):
    """What an engine produced for one dataset record (one or more model calls)."""
    output: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    token_source: TokenSource = "estimated"
    cost_usd: float = 0.0
    cost_source: CostSource = "unavailable"
    latency_s: float = 0.0
    model_calls: int = 0
    tool_calls: int = 0
    steps: int = 0
    violations: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvalResult(BaseModel):
    """Score + resource usage for one candidate on one record."""
    record_id: str
    quality: float
    output: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    token_source: TokenSource = "estimated"
    cost_usd: float = 0.0
    cost_source: CostSource = "unavailable"
    latency_s: float = 0.0
    cpu_time_s: float = 0.0
    model_calls: int = 0
    tool_calls: int = 0
    steps: int = 0
    valid: bool = True
    violations: list[str] = Field(default_factory=list)
    cache_hit: bool = False
    error: Optional[str] = None

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


_SOURCE_RANK = {"measured": 0, "provider_reported": 1, "estimated": 2, "unavailable": 3}


def weakest_source(sources: list[str], default: str) -> str:
    """Aggregate label = least reliable label present (never upgrade an estimate)."""
    if not sources:
        return default
    return max(sources, key=lambda s: _SOURCE_RANK.get(s, 3))


class AggregateEval(BaseModel):
    """Candidate-level aggregate over a dataset split."""
    split: Literal["dev", "holdout"] = "dev"
    n_records: int = 0
    quality: float = 0.0
    mean_tokens: float = 0.0
    total_tokens: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    token_source: TokenSource = "estimated"
    mean_cost_usd: float = 0.0
    total_cost_usd: float = 0.0
    cost_source: CostSource = "unavailable"
    mean_latency_s: float = 0.0
    cpu_time_s: float = 0.0
    model_calls: int = 0
    tool_calls: int = 0
    steps: int = 0
    valid: bool = True
    violations: list[str] = Field(default_factory=list)
    cache_hits: int = 0
    errors: int = 0
    records: list[EvalResult] = Field(default_factory=list)

    @classmethod
    def from_results(cls, results: list[EvalResult], split: str = "dev") -> "AggregateEval":
        n = len(results)
        if n == 0:
            return cls(split=split, valid=False, violations=["empty_dataset"])
        tot_in = sum(r.input_tokens for r in results)
        tot_out = sum(r.output_tokens for r in results)
        tot_cost = sum(r.cost_usd for r in results)
        viol: list[str] = []
        for r in results:
            for v in r.violations:
                if v not in viol:
                    viol.append(v)
        return cls(
            split=split,
            n_records=n,
            quality=sum(r.quality for r in results) / n,
            mean_tokens=(tot_in + tot_out) / n,
            total_tokens=tot_in + tot_out,
            input_tokens=tot_in,
            output_tokens=tot_out,
            token_source=weakest_source([r.token_source for r in results], "estimated"),
            mean_cost_usd=tot_cost / n,
            total_cost_usd=tot_cost,
            cost_source=weakest_source([r.cost_source for r in results], "unavailable"),
            mean_latency_s=sum(r.latency_s for r in results) / n,
            cpu_time_s=sum(r.cpu_time_s for r in results),
            model_calls=sum(r.model_calls for r in results),
            tool_calls=sum(r.tool_calls for r in results),
            steps=sum(r.steps for r in results),
            valid=all(r.valid for r in results),
            violations=viol,
            cache_hits=sum(1 for r in results if r.cache_hit),
            errors=sum(1 for r in results if r.error),
            records=results,
        )


class Candidate(BaseModel):
    id: str
    config: dict[str, Any]
    generation: int = 0
    parent_ids: list[str] = Field(default_factory=list)
    operator: str = "init"
    status: Literal["pending", "invalid", "evaluated", "rejected", "error"] = "pending"
    violations: list[str] = Field(default_factory=list)
    dev: Optional[AggregateEval] = None
    holdout: Optional[AggregateEval] = None
    fitness: Optional[float] = None
    feasible: bool = False
    fitness_reasons: list[str] = Field(default_factory=list)
    is_baseline: bool = False
    is_elite: bool = False

    @property
    def fingerprint(self) -> str:
        return fingerprint(self.config)

    def summary(self) -> dict[str, Any]:
        """Compact row for API/dashboard candidate tables (no per-record data)."""
        return {
            "id": self.id,
            "generation": self.generation,
            "parent_ids": self.parent_ids,
            "operator": self.operator,
            "status": self.status,
            "fitness": self.fitness,
            "feasible": self.feasible,
            "quality": self.dev.quality if self.dev else None,
            "mean_tokens": self.dev.mean_tokens if self.dev else None,
            "mean_cost_usd": self.dev.mean_cost_usd if self.dev else None,
            "violations": self.violations + self.fitness_reasons,
            "is_baseline": self.is_baseline,
            "is_elite": self.is_elite,
            "fingerprint": self.fingerprint,
        }
