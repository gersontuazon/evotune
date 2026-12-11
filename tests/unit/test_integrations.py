from pathlib import Path

import pytest
import yaml

from evotune.integrations import ManaEdAdapter, ManaSimAdapter
from evotune.integrations.camel import CamelAdapter
from evotune.integrations.oasis import OasisAdapter

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


@pytest.fixture(autouse=True)
def isolated_sdk_database(monkeypatch, tmp_path):
    monkeypatch.setenv("EVOTUNE_DB_URL", f"sqlite:///{tmp_path / 'integrations.sqlite'}")
    monkeypatch.setenv("EVOTUNE_HOST", "127.0.0.1")
    monkeypatch.delenv("EVOTUNE_API_KEY", raising=False)


def baseline_for(example):
    return yaml.safe_load((example / "baseline.yaml").read_text(encoding="utf-8"))


def assert_completed(adapter):
    result = adapter.run()
    assert result["status"] == "completed", result
    assert result["engine"] == "flow"
    assert result["provider"] == "mock"
    for split in ("dev", "holdout"):
        assert result["comparison"][split]["baseline_quality"] == 1.0
        assert result["comparison"][split]["best_quality"] == 1.0
    config = adapter.validated_config()
    assert config["context"] == "full"
    return config


def test_manaed_synthetic_optimization():
    example = EXAMPLES / "education"
    with ManaEdAdapter(holdout_dataset=example / "holdout.jsonl") as adapter:
        with pytest.raises(RuntimeError, match="Submit"):
            adapter.run()
        experiment = adapter.submit(baseline_for(example), example / "dev.jsonl")
        assert experiment.status()["status"] == "draft"
        with pytest.raises(RuntimeError, match="complete"):
            adapter.validated_config()
        config = assert_completed(adapter)

    nodes = {node["id"]: node for node in config["nodes"]}
    assert config["output"] == "feedback"
    assert nodes["feedback"]["depends_on"] == ["assessment"]
    assert nodes["assessment"]["depends_on"] == ["simulation"]


def test_manaed_cannot_export_feedback_missing_a_rubric_keyword():
    example = EXAMPLES / "education"
    baseline = baseline_for(example)
    baseline["rubric_keywords"].append("evidence")
    with ManaEdAdapter(holdout_dataset=example / "holdout.jsonl") as adapter:
        adapter.submit(baseline, example / "dev.jsonl")
        result = adapter.run()
        assert result["comparison"]["dev"]["baseline_quality"] == pytest.approx(2 / 3)
        with pytest.raises(RuntimeError, match="quality floor"):
            adapter.validated_config()


def test_manasim_synthetic_optimization_preserves_interactions():
    example = EXAMPLES / "business_simulation"
    with ManaSimAdapter(holdout_dataset=example / "holdout.jsonl") as adapter:
        adapter.submit(baseline_for(example), example / "dev.jsonl")
        config = assert_completed(adapter)

    nodes = {node["id"]: node for node in config["nodes"]}
    assert set(nodes) == {
        "round-1:operations", "round-1:planning", "round-2:operations", "round-2:planning", "decision",
    }
    assert set(nodes["round-2:planning"]["depends_on"]) == {"round-1:operations", "round-1:planning"}
    assert set(nodes["decision"]["depends_on"]) == {"round-2:operations", "round-2:planning"}


@pytest.mark.parametrize(("adapter", "backend"), [(CamelAdapter(), "CAMEL-AI"), (OasisAdapter(), "OASIS")])
def test_future_backend_stubs(adapter, backend):
    with pytest.raises(NotImplementedError, match=backend):
        adapter.run({}, "synthetic scenario")
