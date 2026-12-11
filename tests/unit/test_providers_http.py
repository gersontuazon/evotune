import json

import httpx
import pytest

from evotune.providers.base import GenerateRequest, ProviderTimeout, ProviderUnavailable
from evotune.providers.llamacpp import LlamaCppProvider
from evotune.providers.ollama import OllamaProvider
from evotune.providers.openai_compat import OpenAICompatProvider


def test_ollama_discovery_and_generation(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "ollama.test:11434")

    def handler(request):
        assert request.url.host == "ollama.test"
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [
                {"name": "tiny", "details": {"quantization_level": "Q4_0"}}
            ]})
        assert request.url.path == "/api/generate"
        body = json.loads(request.content)
        assert body == {
            "model": "tiny", "system": "system", "prompt": "prompt", "stream": False,
            "format": "json", "options": {"temperature": 0.2, "top_p": 0.9, "num_predict": 8,
                                          "num_ctx": 512, "seed": 1},
        }
        return httpx.Response(200, json={"response": "hello", "prompt_eval_count": 10,
                                         "eval_count": 2, "done_reason": "length"})

    provider = OllamaProvider(transport=httpx.MockTransport(handler))
    assert provider.list_models()[0].quantizations == ["Q4_0"]
    result = provider.generate(GenerateRequest(model="tiny", system="system", prompt="prompt",
                                               temperature=0.2, top_p=0.9, max_tokens=8,
                                               context_length=512, seed=1, response_format="json"))
    assert (result.input_tokens, result.output_tokens, result.token_source) == (10, 2, "provider_reported")
    assert (result.cost_usd, result.cost_source, result.finish_reason) == (0, "unavailable", "length")
    assert result.latency_s > 0


@pytest.mark.parametrize("provider_cls", [OllamaProvider, LlamaCppProvider, OpenAICompatProvider])
@pytest.mark.parametrize("failure,expected", [(httpx.ConnectError, ProviderUnavailable),
                                             (httpx.ReadTimeout, ProviderTimeout)])
def test_transport_errors(provider_cls, failure, expected):
    def handler(request):
        assert request.extensions["timeout"]["read"] == 0.2
        raise failure("private headers")

    provider = provider_cls(transport=httpx.MockTransport(handler))
    with pytest.raises(expected) as error:
        provider.generate(GenerateRequest(model="tiny", timeout_s=0.2))
    assert "private headers" not in str(error.value)
    assert error.value.__context__ is None


@pytest.mark.parametrize("provider_cls", [LlamaCppProvider, OpenAICompatProvider])
def test_openai_compatible_servers(provider_cls, monkeypatch):
    monkeypatch.setenv("OPENAI_COMPAT_API_KEY", "fixture-secret")

    def handler(request):
        if provider_cls is OpenAICompatProvider:
            assert request.headers["Authorization"] == "Bearer fixture-secret"
        else:
            assert "Authorization" not in request.headers
        if request.url.path == "/health":
            assert provider_cls is LlamaCppProvider
            return httpx.Response(200, json={"status": "ok"})
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "tiny"}]})
        assert request.url.path == "/v1/chat/completions"
        body = json.loads(request.content)
        assert body["messages"] == [{"role": "system", "content": "instructions"},
                                    {"role": "user", "content": "prompt"}]
        assert body["stream"] is False
        assert body["response_format"] == {"type": "json_object"}
        return httpx.Response(200, json={
            "choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 12, "completion_tokens": 1},
        })

    provider = provider_cls(base_url="http://test/v1/", transport=httpx.MockTransport(handler))
    provider.check_available()
    assert provider.list_models()[0].id == "tiny"
    response = provider.generate(GenerateRequest(model="tiny", system="instructions",
                                                  prompt="prompt", response_format="json"))
    assert (response.text, response.input_tokens, response.output_tokens) == ("{}", 12, 1)
    assert response.token_source == "provider_reported"
    assert not provider.is_paid
    assert "fixture-secret" not in repr(provider)
