"""Adapter for the local llama.cpp server (experimental)."""
from __future__ import annotations

import os

import httpx

from evotune.providers.base import ProviderUnavailable
from evotune.providers.openai_compat import OpenAICompatProvider


class LlamaCppProvider(OpenAICompatProvider):
    name = "llamacpp"

    def __init__(self, base_url: str | None = None, *, timeout_s: float = 5.0,
                 transport: httpx.BaseTransport | None = None):
        super().__init__(base_url or os.environ.get("LLAMACPP_HOST") or "http://127.0.0.1:8080",
                         timeout_s=timeout_s, transport=transport)

    def _headers(self) -> dict[str, str]:
        return {}

    def check_available(self) -> None:
        data = self._request("GET", "/health")
        if data.get("status") != "ok":
            raise ProviderUnavailable("llamacpp: model is not ready")
