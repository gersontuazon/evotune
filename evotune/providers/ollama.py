"""Adapter for a local Ollama server."""
from __future__ import annotations

import os
from time import monotonic

import httpx

from evotune.providers.base import GenerateRequest, GenerateResponse, ModelInfo, ProviderError
from evotune.providers.openai_compat import _HTTPProvider


class OllamaProvider(_HTTPProvider):
    name = "ollama"

    def __init__(self, base_url: str | None = None, *, timeout_s: float = 5.0,
                 transport: httpx.BaseTransport | None = None):
        host = base_url or os.environ.get("OLLAMA_HOST") or "http://127.0.0.1:11434"
        if "://" not in host:
            host = "http://" + host
        super().__init__(host, timeout_s, transport)

    def list_models(self) -> list[ModelInfo]:
        data = self._request("GET", "/api/tags")
        models = []
        for model in data.get("models", []):
            quantization = (model.get("details") or {}).get("quantization_level")
            models.append(ModelInfo(id=model.get("model") or model["name"],
                                    quantizations=[quantization] if quantization else []))
        return models

    def check_available(self) -> None:
        self.list_models()

    def generate(self, req: GenerateRequest) -> GenerateResponse:
        options = dict(temperature=req.temperature, top_p=req.top_p, num_predict=req.max_tokens)
        if req.context_length is not None:
            options["num_ctx"] = req.context_length
        if req.seed is not None:
            options["seed"] = req.seed
        payload = dict(model=req.model, system=req.system, prompt=req.prompt, stream=False, options=options)
        if req.response_format == "json":
            payload["format"] = "json"
        start = monotonic()
        data = self._request("POST", "/api/generate", timeout_s=req.timeout_s, json=payload)
        latency = monotonic() - start
        try:
            content = data["response"]
            input_tokens = data.get("prompt_eval_count")
            output_tokens = data.get("eval_count")
            reported = input_tokens is not None and output_tokens is not None
            return GenerateResponse(
                text=content, model=data.get("model") or req.model,
                input_tokens=input_tokens if input_tokens is not None else
                self.count_tokens(req.system) + self.count_tokens(req.prompt),
                output_tokens=output_tokens if output_tokens is not None else self.count_tokens(content),
                token_source="provider_reported" if reported else "estimated", latency_s=latency,
                finish_reason=data.get("done_reason") or "stop",
            )
        except (KeyError, TypeError, ValueError):
            pass
        raise ProviderError("ollama: invalid generation response")
