"""Provider registry. Mock is built in; other providers (ollama, litellm, llamacpp) are loaded
lazily from `evotune.providers.<name>` (delivered by the providers workstream)."""
from __future__ import annotations

import importlib

from evotune.providers.base import Provider, ProviderUnavailable
from evotune.providers.mock import MockProvider

_BUILTIN = {"mock": MockProvider}
_LAZY = {"ollama": ("evotune.providers.ollama", "OllamaProvider"),
         "litellm": ("evotune.providers.litellm", "LiteLLMProvider"),
         "llamacpp": ("evotune.providers.llamacpp", "LlamaCppProvider")}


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
