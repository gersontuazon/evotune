"""Provider registry. Mock is built in; other providers (ollama, litellm, llamacpp) are loaded
lazily from `evotune.providers.<name>` (delivered by the providers workstream)."""
from __future__ import annotations

import importlib
import importlib.util
from queue import Empty, SimpleQueue
from threading import Thread
from time import monotonic

from evotune.providers.base import Provider, ProviderUnavailable
from evotune.providers.mock import MockProvider

_BUILTIN = {"mock": MockProvider}
_LAZY = {"ollama": ("evotune.providers.ollama", "OllamaProvider"),
         "litellm": ("evotune.providers.litellm", "LiteLLMProvider"),
         "llamacpp": ("evotune.providers.llamacpp", "LlamaCppProvider"),
         "openai_compat": ("evotune.providers.openai_compat", "OpenAICompatProvider")}


def available_providers() -> list[str]:
    return sorted(set(_BUILTIN) | set(_LAZY))


def get_provider(name: str, **options) -> Provider:
    if name in _BUILTIN:
        return _BUILTIN[name](**options)
    if name in _LAZY:
        mod, cls = _LAZY[name]
        try:
            return getattr(importlib.import_module(mod), cls)(**options)
        except (ImportError, AttributeError) as e:
            raise ProviderUnavailable(f"provider {name!r} not installed: {e}") from e
    raise ProviderUnavailable(f"unknown provider {name!r}")


def _probe(name: str) -> str:
    """Return a status reason without exposing exception or endpoint details."""
    if name == "litellm":
        if importlib.util.find_spec("litellm") is None:
            raise ProviderUnavailable("optional LiteLLM SDK is missing")
        return "SDK installed; remote access requires opt-in and environment credentials"
    provider = get_provider(name, timeout_s=1.0)
    check = getattr(provider, "check_available", provider.list_models)
    check()
    return "ready"


def provider_status() -> list[dict]:
    """Check local endpoints concurrently with one wall-clock deadline."""
    deadline = monotonic() + 1.75
    results: SimpleQueue[tuple[str, bool, str]] = SimpleQueue()
    statuses = {}

    def probe(name: str) -> None:
        try:
            reason = _probe(name)
        except Exception:
            results.put((name, False, "dependency missing or endpoint unavailable"))
        else:
            results.put((name, True, reason))

    for name in available_providers():
        statuses[name] = dict(name=name, available=False, is_paid=name == "litellm",
                              reason="availability check timed out")
        try:
            Thread(target=probe, args=(name,), daemon=True).start()
        except RuntimeError:
            statuses[name]["reason"] = "availability check could not start"

    for _ in statuses:
        try:
            name, available, reason = results.get(timeout=max(0, deadline - monotonic()))
        except Empty:
            break
        statuses[name].update(available=available, reason=reason)
    return list(statuses.values())
