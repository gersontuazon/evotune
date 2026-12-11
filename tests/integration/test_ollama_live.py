import os

import pytest

from evotune.providers.base import GenerateRequest
from evotune.runtime.registry import get_provider

pytestmark = pytest.mark.skipif(os.getenv("EVOTUNE_OLLAMA_LIVE") != "1",
                                reason="set EVOTUNE_OLLAMA_LIVE=1 for local Ollama")


def test_live_ollama_discovery_and_generation():
    provider = get_provider("ollama")
    model = "qwen2.5:0.5b"
    assert model in {info.id for info in provider.list_models()}
    result = provider.generate(GenerateRequest(model=model, prompt="Say hello.", max_tokens=8,
                                               context_length=512, timeout_s=30))
    assert result.text.strip()
    assert result.input_tokens > 0 and result.output_tokens > 0
    assert result.token_source == "provider_reported"
    assert (result.cost_usd, result.cost_source) == (0, "unavailable")
