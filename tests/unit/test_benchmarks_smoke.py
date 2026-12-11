import json

from benchmarks.run import METHODS, field_match, run_benchmark
from evotune.core.types import DatasetRecord


def test_tiny_mock_benchmark():
    result = run_benchmark("prompt_compression", "mock", seeds=(42,), record_limit=3, tiny=True)
    json.dumps(result, allow_nan=False)
    assert result["synthetic"] and result["seeds"] == [42]
    runs = {row["method"]: row for row in result["runs"]}
    assert tuple(runs) == METHODS
    assert len({row["max_model_calls"] for row in runs.values()}) == 1
    mandatory_lines = [line for line in result["config"]["baseline"]["system_prompt"].splitlines()
                       if line.startswith("[MANDATORY]")]
    assert len(mandatory_lines) >= 2
    for row in runs.values():
        assert row["dev"]["records"] == row["holdout"]["records"] == 3
        assert row["total"]["model_calls"] <= row["max_model_calls"]
        assert row["total"]["model_calls"] == 6 + row["optimisation"]["model_calls"]
        assert row["total"]["token_source"] == "estimated"
        assert row["total"]["cost_source"] == "estimated"
        assert all(line in row["selected_config"]["system_prompt"] for line in mandatory_lines)
    assert runs["random"]["search_candidate_evaluations"] == runs["evolution"]["search_candidate_evaluations"] > 0
    assert runs["baseline"]["optimisation"]["model_calls"] == runs["compression"]["optimisation"]["model_calls"] == 0
    assert runs["baseline"]["holdout"]["quality"] == 1
    assert sum(row["wall_time_s"] for row in runs.values()) < 10


def test_field_match_checks_schema_and_values():
    record = DatasetRecord(id="example", input="synthetic", expected={"answer": "kit", "reference": "X-12"})
    params = {"schema": {"type": "object", "required": ["answer", "reference"]}}
    assert field_match('{"answer": "kit", "reference": "X-12"}', record, params).score == 1.0
    assert field_match('{"answer": "kit", "reference": "Y-12"}', record, params).score == 0.5
    assert not field_match('{"answer": "kit"}', record, params).valid
