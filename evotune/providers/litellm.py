"""Opt-in paid model calls using the optional LiteLLM SDK."""
from __future__ import annotations

import importlib
from math import isfinite
from pathlib import Path
from time import monotonic

from evotune.providers.base import (
    GenerateRequest, GenerateResponse, ModelInfo, Provider, ProviderCapabilities,
    ProviderError, ProviderTimeout, ProviderUnavailable,
)
from evotune.providers.openai_compat import _chat_params, _chat_response
from evotune.providers.pricing import DEFAULT_PRICING_PATH, load_pricing


class LiteLLMProvider(Provider):
    name = "litellm"
    is_paid = True

    def __init__(self, *, allow_remote: bool = False,
                 pricing_path: str | Path = DEFAULT_PRICING_PATH):
        self._allow_remote = allow_remote is True
        self._prices = load_pricing(pricing_path)

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(structured_output=True, token_reporting="provider_reported",
                                    cost_reporting="provider_reported", local=False)

    def list_models(self) -> list[ModelInfo]:
        return [ModelInfo(id=model, input_price_per_1k=rates[0], output_price_per_1k=rates[1],
                          price_source="estimated", local=False)
                for model, rates in self._prices.items()]

    def count_tokens(self, text: str) -> int:
        # Byte count is a conservative estimate for subword tokenizers.
        return len(text.encode("utf-8"))

    def estimate_max_cost(self, req: GenerateRequest) -> float | None:
        if req.model not in self._prices or req.max_tokens <= 0:
            return None
        input_rate, output_rate = self._prices[req.model]
        # Include an allowance for role markers and chat framing.
        input_tokens = self.count_tokens(req.system) + self.count_tokens(req.prompt) + 16
        return (input_tokens * input_rate + req.max_tokens * output_rate) / 1000

    def generate(self, req: GenerateRequest) -> GenerateResponse:
        if not self._allow_remote:
            raise ProviderUnavailable("litellm: remote requests require allow_remote=true")
        estimate = self.estimate_max_cost(req)
        if estimate is None:
            raise ProviderUnavailable("litellm: valid model pricing and output limit required")

        try:
            sdk = importlib.import_module("litellm")
        except Exception:
            sdk = None
        if sdk is None:
            raise ProviderUnavailable("litellm: optional SDK could not be loaded")

        start = monotonic()
        try:
            # LiteLLM resolves credentials from the environment. The ledger owns retries.
            response = sdk.completion(**_chat_params(req), timeout=req.timeout_s, num_retries=0,
                                      **{"no-log": True})
            data = response if isinstance(response, dict) else response.model_dump()
        except Exception as exc:
            status = getattr(exc, "status_code", None)
            if "timeout" in type(exc).__name__.lower() or status in (408, 504):
                failure = ProviderTimeout("litellm: request timed out")
            elif status in (401, 403, 404):
                failure = ProviderUnavailable("litellm: authentication or model unavailable")
            else:
                failure = ProviderError("litellm: completion failed")
        else:
            result = _chat_response(self, req, data, monotonic() - start)
            self._reconcile_cost(sdk, response, req, result, estimate)
            return result
        # SDK exception messages can contain headers, URLs and request data.
        raise failure

    def _reconcile_cost(self, sdk, response, req: GenerateRequest,
                        result: GenerateResponse, estimate: float) -> None:
        try:
            hidden = getattr(response, "_hidden_params", None) or {}
            cost = hidden.get("response_cost")
            if cost is None and result.token_source == "provider_reported":
                cost = sdk.completion_cost(completion_response=response)
            cost = float(cost)
            if isfinite(cost) and cost >= 0:
                result.cost_usd = cost
                result.cost_source = "provider_reported" if hidden.get("response_cost") is not None else "estimated"
                return
        except Exception:
            pass
        result.cost_usd = estimate
        result.cost_source = "estimated"
        if result.token_source == "provider_reported":
            input_rate, output_rate = self._prices[req.model]
            result.cost_usd = (result.input_tokens * input_rate + result.output_tokens * output_rate) / 1000
