from threading import Event
from time import monotonic

from evotune.runtime import registry


def test_registry_and_bounded_status(monkeypatch):
    unresponsive = Event()

    def probe(name):
        if name == "ollama":
            unresponsive.wait()
        if name == "llamacpp":
            raise RuntimeError("fixture secret")
        return "ready"

    monkeypatch.setattr(registry, "_probe", probe)
    start = monotonic()
    try:
        statuses = {row["name"]: row for row in registry.provider_status()}
        assert monotonic() - start < 2
    finally:
        unresponsive.set()
    assert set(statuses) == set(registry.available_providers())
    assert statuses["mock"]["available"]
    assert statuses["litellm"]["is_paid"]
    assert not statuses["ollama"]["available"]
    assert not statuses["llamacpp"]["available"]
    assert "fixture secret" not in repr(statuses)
    assert registry.get_provider("openai_compat").name == "openai_compat"
