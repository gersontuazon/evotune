"""Adapter for a custom, self-hosted OpenAI-compatible endpoint (experimental)."""
from __future__ import annotations

import os
from time import monotonic

import httpx

from evotune.providers.base import (
    GenerateRequest, GenerateResponse, ModelInfo, Provider, ProviderCapabilities,
    ProviderError, ProviderTimeout, ProviderUnavailable,
)


class _HTTPProvider(Provider):
    def __init__(self, base_url: str, timeout_s: float, transport: httpx.BaseTransport | None):
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s
        self._transport = transport

    def _headers(self) -> dict[str, str]:
        return {}

    def _request(self, method: str, path: str, *, timeout_s: float | None = None, **kwargs) -> dict:
        try:
            with httpx.Client(transport=self._transport, trust_env=False, headers=self._headers(),
                              timeout=self.timeout_s if timeout_s is None else timeout_s) as client:
                response = client.request(method, self.base_url + path, **kwargs)
                response.raise_for_status()
                data = response.json()
                if isinstance(data, dict):
                    return data
            error = ProviderError(f"{self.name}: invalid response")
        except httpx.TimeoutException:
            error = ProviderTimeout(f"{self.name}: request timed out")
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            error_type = ProviderUnavailable if status in {401, 403, 404, 503} else ProviderError
            error = error_type(f"{self.name}: HTTP {status}")
        except (httpx.RequestError, httpx.InvalidURL):
            error = ProviderUnavailable(f"{self.name}: endpoint unreachable")
        except ValueError:
            error = ProviderError(f"{self.name}: invalid response")
        raise error

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(structured_output=True, token_reporting="provider_reported")

    def estimate_max_cost(self, req: GenerateRequest) -> float:
        return 0.0


def _chat_params(req: GenerateRequest) -> dict:
    messages = []
    if req.system:
        messages.append({"role": "system", "content": req.system})
    messages.append({"role": "user", "content": req.prompt})
    params = dict(model=req.model, messages=messages, temperature=req.temperature,
                  top_p=req.top_p, max_tokens=req.max_tokens, stream=False)
    if req.seed is not None:
        params["seed"] = req.seed
    if req.response_format == "json":
        params["response_format"] = {"type": "json_object"}
    return params


def _chat_response(provider: Provider, req: GenerateRequest, data: dict, latency: float) -> GenerateResponse:
    try:
        choice = data["choices"][0]
        content = choice["message"].get("content") or ""
        usage = data.get("usage") or {}
        input_tokens = usage.get("prompt_tokens")
        output_tokens = usage.get("completion_tokens")
        reported = input_tokens is not None and output_tokens is not None
        return GenerateResponse(
            text=content, model=data.get("model") or req.model,
            input_tokens=input_tokens if input_tokens is not None else
            provider.count_tokens(req.system) + provider.count_tokens(req.prompt),
            output_tokens=output_tokens if output_tokens is not None else provider.count_tokens(content),
            token_source="provider_reported" if reported else "estimated",
            latency_s=latency, finish_reason=choice.get("finish_reason") or "stop",
        )
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        pass
    raise ProviderError(f"{provider.name}: invalid completion response")


class OpenAICompatProvider(_HTTPProvider):
    name = "openai_compat"

    def __init__(self, base_url: str | None = None, *, api_key_env: str = "OPENAI_COMPAT_API_KEY",
                 timeout_s: float = 5.0, transport: httpx.BaseTransport | None = None):
        url = base_url or os.environ.get("OPENAI_COMPAT_BASE_URL") or "http://127.0.0.1:8080"
        super().__init__(url.rstrip("/").removesuffix("/v1"), timeout_s, transport)
        self._api_key_env = api_key_env

    def _headers(self) -> dict[str, str]:
        key = os.environ.get(self._api_key_env)
        return {"Authorization": f"Bearer {key}"} if key else {}

    def list_models(self) -> list[ModelInfo]:
        data = self._request("GET", "/v1/models")
        return [ModelInfo(id=model["id"], context_length=model.get("context_length"))
                for model in data.get("data", [])]

    def check_available(self) -> None:
        self.list_models()

    def generate(self, req: GenerateRequest) -> GenerateResponse:
        start = monotonic()
        data = self._request("POST", "/v1/chat/completions",
                             timeout_s=req.timeout_s, json=_chat_params(req))
        return _chat_response(self, req, data, monotonic() - start)
