"""ExperimentConfig: mirrors the PRD §14.2 payload with PRD §8.2 defaults.

Shared by the CLI, the runner and (later) the REST API.
"""
from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

EngineName = Literal["prompt", "agent", "model", "flow", "swarm"]


class Objectives(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token_efficiency: float = Field(0.5, ge=0, le=1)
    cost_efficiency: float = Field(0.5, ge=0, le=1)

    @model_validator(mode="after")
    def _sum_to_one(self):
        s = self.token_efficiency + self.cost_efficiency
        if abs(s - 1.0) > 1e-6:
            raise ValueError("objectives must satisfy wT + wC = 1 (PRD §9)")
        return self


class Constraints(BaseModel):
    model_config = ConfigDict(extra="forbid")
    minimum_quality_retention: float = Field(0.95, ge=0, le=1)
    minimum_quality_absolute: Optional[float] = Field(None, ge=0, le=1)
    max_workers: int = Field(1, ge=1, le=64)
    must_keep: list[str] = Field(default_factory=list)
    tool_allowlist: list[str] = Field(default_factory=list)
    allowed_models: list[str] = Field(default_factory=list)
    mandatory_nodes: list[str] = Field(default_factory=list)


class Budget(BaseModel):
    """Hard resource limits (PRD §20). None = unlimited. max_cost_usd=0 blocks paid calls."""
    model_config = ConfigDict(extra="forbid")
    max_cost_usd: float = Field(0.0, ge=0)
    max_total_tokens: Optional[int] = Field(None, ge=0)
    max_model_calls: Optional[int] = Field(None, ge=0)
    max_runtime_seconds: Optional[float] = Field(None, ge=0)


class EvaluatorConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scorer: str = "exact_match"
    params: dict[str, Any] = Field(default_factory=dict)


class GenerationParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    temperature: float = Field(0.0, ge=0, le=2)
    top_p: float = Field(1.0, gt=0, le=1)
    max_tokens: int = Field(256, ge=1, le=32768)


class LLMMutationConfig(BaseModel):
    """LLM-assisted mutation: off by default, budget-accounted when on."""
    model_config = ConfigDict(extra="forbid")
    enabled: bool = False
    probability: float = Field(0.2, ge=0, le=1)
    model: Optional[str] = None


class ExperimentConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field("experiment", min_length=1, max_length=200)
    engine: EngineName = "prompt"
    provider: str = "mock"
    model: str = "mock-small"
    baseline: dict[str, Any] = Field(default_factory=dict)
    dataset_id: Optional[str] = None
    dataset_path: Optional[str] = None
    holdout_dataset_id: Optional[str] = None
    holdout_dataset_path: Optional[str] = None
    holdout_fraction: float = Field(0.3, ge=0, lt=1)
    population_size: int = Field(8, ge=2, le=256)
    generations: int = Field(10, ge=1, le=1000)
    elite_count: int = Field(2, ge=0)
    mutation_probability: float = Field(0.30, ge=0, le=1)
    crossover_probability: float = Field(0.20, ge=0, le=1)
    tournament_size: int = Field(3, ge=1)
    early_stopping_patience: int = Field(3, ge=1)
    seed: int = 42
    objectives: Objectives = Field(default_factory=Objectives)
    constraints: Constraints = Field(default_factory=Constraints)
    budget: Budget = Field(default_factory=Budget)
    allow_remote: bool = False
    evaluator: EvaluatorConfig = Field(default_factory=EvaluatorConfig)
    generation_params: GenerationParams = Field(default_factory=GenerationParams)
    provider_options: dict[str, Any] = Field(default_factory=dict)
    llm_mutation: LLMMutationConfig = Field(default_factory=LLMMutationConfig)

    @model_validator(mode="after")
    def _check(self):
        if self.elite_count >= self.population_size:
            raise ValueError("elite_count must be < population_size")
        return self

    def to_payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
