import json
import os

import pytest
import yaml

from evotune.core.budget import BudgetLedger
from evotune.core.dataset import load_records, parse_records
from evotune.core.evaluator import (SCORERS, ExecContext, Evaluator, register_rubric, validate_json_schema)
from evotune.core.types import DatasetRecord
from evotune.providers.mock import MockProvider
from evotune.report import export_config, metrics_csv, render_markdown, savings_calculator

from tests.unit.conftest import EX


def S(scorer_name, out, exp, **params):
    return SCORERS[scorer_name](out, DatasetRecord(id="1", input="x", expected=exp), params)


def test_scorers():
    assert S("exact_match", " Billing. ", "billing").score == 1
    assert S("exact_match", "billing now", "billing").score == 0
    assert S("contains", "Refund in 5 days", ["refund", "5 days", "x"]).score == pytest.approx(2 / 3)
    assert S("contains", "anything", None).score == 1
    assert S("classification", '{"answer": "Billing"}', "billing").score == 1
    assert S("classification", "billing thanks", "billing").score == 1
    schema = {"type": "object", "required": ["answer"], "properties": {"answer": {"type": "string", "enum": ["a", "b"]}},
              "additionalProperties": False}
    assert S("json_schema", '{"answer": "a"}', None, schema=schema).score == 1
    bad = S("json_schema", "not json", None, schema=schema)
    assert bad.score == 0 and not bad.valid and "invalid_structured_output" in bad.violations[0]
    assert not S("json_schema", '{"answer": "z", "x": 1}', None, schema=schema).valid
    assert S("json_schema", '{"answer": "a"}', "b", schema=schema, check_answer=True).score == 0
    r = S("rule", "hello world", "hello", must_match=["hello"], must_not_match=["world"], max_words=1,
          must_not_is_safety=True, expected_label=True)
    assert r.score == pytest.approx(2 / 4) and not r.valid
    register_rubric("len", lambda o, rec: len(o) / 10)
    assert S("rubric", "abcde", None, name="len").score == 0.5
    with pytest.raises(KeyError):
        S("rubric", "a", None, name="missing")
    assert validate_json_schema([1, "a"], {"type": "array", "items": {"type": "integer"}}) == ["$[1]: expected integer"]
    assert validate_json_schema(True, {"type": "number"})


def test_llm_judge_accounted():
    class Judge(MockProvider):
        def generate(self, req):
            r = super().generate(req.model_copy(update={"system": 'Otherwise answer "0.8". Be concise.'}))
            return r
    p = Judge()
    led = BudgetLedger()
    ctx = ExecContext(provider=p, ledger=led)
    r = SCORERS["llm_judge"]("out", DatasetRecord(id="1", input="x", expected="y"), {}, ctx=ctx)
    assert r.score == pytest.approx(0.8) and led.usage["judge"].model_calls == 1
    with pytest.raises(ValueError):
        SCORERS["llm_judge"]("o", DatasetRecord(id="1", input="x"), {})


def test_evaluator_unknown_scorer():
    with pytest.raises(ValueError):
        Evaluator(None, MockProvider(), BudgetLedger(), None, scorer="nope")


def test_dataset_loading(tmp_path):
    recs = load_records(os.path.join(EX, "dev.jsonl"))
    assert len(recs) >= 16 and len(load_records(os.path.join(EX, "holdout.jsonl"))) >= 8
    p = tmp_path / "d.yaml"
    p.write_text(yaml.safe_dump({"records": [{"input": "a", "expected": "b"}]}))
    assert load_records(str(p))[0].id == "r00001"
    j = tmp_path / "d.json"
    j.write_text(json.dumps([{"id": 5, "input": "a"}]))
    assert load_records(str(j))[0].id == "5"
    with pytest.raises(ValueError):
        parse_records([{"expected": "x"}])
    with pytest.raises(ValueError):
        parse_records(["x"])
    t = tmp_path / "d.txt"
    t.write_text("x")
    with pytest.raises(ValueError):
        load_records(str(t))


def test_savings_calculator():
    s = savings_calculator(10000, 0.01, 0.004, 30.0, monthly_maintenance=10)
    assert s["monthly_gross_savings"] == pytest.approx(60) and s["monthly_net_savings"] == pytest.approx(50)
    assert s["first_year_net_savings"] == pytest.approx(570) and s["payback_months"] == pytest.approx(0.6)
    assert s["basis"] == "hypothetical projection"
    z = savings_calculator(1000, 0.01, 0.01, 5)
    assert z["payback_months"] is None and "no payback" in z["payback_note"]
    n = savings_calculator(1000, 0.01, 0.02, 5)
    assert n["payback_months"] is None and n["monthly_net_savings"] < 0
    assert savings_calculator(1000, 0.02, 0.01, 0, measured=True)["payback_months"] == 0.0


def test_cli_smoke_and_exports(tmp_path, capsys):
    from evotune.cli import main
    out = tmp_path / "out"
    rc = main(["run", os.path.join(EX, "config.yaml"), "--out", str(out), "--quiet"])
    assert rc == 0
    txt = capsys.readouterr().out
    assert "status=completed" in txt and "holdout" in txt
    for f in ("report.md", "export.json", "export.yaml", "metrics.csv", "result.json"):
        assert (out / f).exists()
    res = json.loads((out / "result.json").read_text())
    md = render_markdown(res)
    assert "Optimisation expenditure" in md and "Baseline vs best (holdout)" in md
    exp = json.loads(export_config(res, "json"))
    assert "[MANDATORY]" in exp["configuration"]["system_prompt"]
    assert yaml.safe_load(export_config(res, "yaml"))["engine"] == "prompt"
    assert metrics_csv(res).splitlines()[0].startswith("generation,")
    with pytest.raises(ValueError):
        export_config(res, "xml")
    assert res["comparison"]["dev"]["best_mean_tokens"] < res["comparison"]["dev"]["baseline_mean_tokens"]
    assert res["comparison"]["holdout"]["quality_retention"] >= 0.95
    assert main(["engines"]) == 0
    assert main(["run", str(tmp_path / "missing.yaml")]) == 2


@pytest.mark.parametrize("name", ["agent_config.yaml", "model_config.yaml", "flow_config.yaml"])
def test_example_configs(tmp_path, name):
    from evotune.cli import run
    result, _ = run(os.path.join(EX, name), str(tmp_path), quiet=True)
    assert result.status.value == "completed"


def test_registry_provider():
    from evotune.providers.base import ProviderUnavailable
    from evotune.runtime.registry import available_providers, get_provider
    assert get_provider("mock").name == "mock" and "ollama" in available_providers()
    with pytest.raises(ProviderUnavailable):
        get_provider("nope")
    assert get_provider("ollama").name == "ollama"  # module now installed (T04); construction makes no network call
