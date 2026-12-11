"""Provider abstraction (PRD §13, FR-007)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional

from pydantic import BaseModel, Field

from evotune.core.types import CostSource, TokenSource


class ProviderError(Exception):
    """Generic provider failure (retryable unless stated)."""


class ProviderUnavailable(ProviderError):
    """Provider/model not reachable or not installed."""


class ProviderTimeout(ProviderError):
    """Request exceeded its timeout."""


class ModelInfo(BaseModel):
    id: str
    context_length: Optional[int] = None
    input_price_per_1k: Optional[float] = None
    output_price_per_1k: Optional[float] = None
    price_source: CostSource = "unavailable"
    quantizations: list[str] = Field(default_factory=list)
    local: bool = True


class ProviderCapabilities(BaseModel):
    structured_output: bool = False
    token_reporting: TokenSource = "estimated"
    cost_reporting: CostSource = "unavailable"
    cancellation: bool = False
    streaming: bool = False
    local: bool = True


class GenerateRequest(BaseModel):
    model: str
    system: str = ""
    prompt: str = ""
    temperature: float = 0.0
    top_p: float = 1.0
    max_tokens: int = 256
    context_length: Optional[int] = None
    quantization: Optional[str] = None
    seed: Optional[int] = None
    timeout_s: Optional[float] = 60.0
    response_format: Optional[str] = None  # e.g. "json"
    metadata: dict[str, Any] = Field(default_factory=dict)


class GenerateResponse(BaseModel):
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    token_source: TokenSource
    cost_usd: float = 0.0
    cost_source: CostSource = "unavailable"
    latency_s: float = 0.0
    finish_reason: str = "stop"
    raw: dict[str, Any] = Field(default_factory=dict)


class Provider(ABC):
    name: str = "base"
    is_paid: bool = False

    @abstractmethod
    def capabilities(self) -> ProviderCapabilities: ...

    @abstractmethod
    def list_models(self) -> list[ModelInfo]: ...

    @abstractmethod
    def generate(self, req: GenerateRequest) -> GenerateResponse: ...

    def estimate_max_cost(self, req: GenerateRequest) -> Optional[float]:
        """Upper bound on request cost in USD, or None if pricing is unknown."""
        info = {m.id: m for m in self.list_models()}.get(req.model)
        if info is None or info.input_price_per_1k is None or info.output_price_per_1k is None:
            return None if self.is_paid else 0.0
        in_tok = self.count_tokens(req.system) + self.count_tokens(req.prompt)
        return in_tok / 1000 * info.input_price_per_1k + req.max_tokens / 1000 * info.output_price_per_1k

    def count_tokens(self, text: str) -> int:
        """Default estimate: whitespace tokens (label: estimated)."""
        return len(text.split())

    def model_version(self, model: str) -> str:
        return model
