import random

import pytest

from evotune.core.config import Constraints, ExperimentConfig
from evotune.core.evolution import EvolutionRunner
from evotune.core.types import DatasetRecord
from evotune.engines import available_engines, get_engine
from evotune.engines.evo_flow import load_flow, topo_order
from evotune.engines.evo_model import evolve_weights
from evotune.engines.tools import calculator, run_tool

from tests.unit.conftest import RULES

CONCISE = RULES + "Reply with only the label."


def run(engine, baseline, records, **kw):
    cfg = ExperimentConfig(engine=engine, baseline=baseline, population_size=4, generations=3,
                           evaluator={"scorer": "classification"}, **kw)
    return EvolutionRunner(cfg, records[:6], records[6:]).run()


def test_registry():
    names = {e["name"] for e in available_engines()}
    assert names == {"prompt", "agent", "model", "flow", "swarm"}
    assert [e for e in available_engines() if e["name"] == "swarm"][0]["experimental"]
    with pytest.raises(KeyError):
        get_engine("nope")


def test_prompt_engine_e2e(records, prompt_baseline):
    r = run("prompt", prompt_baseline, records)
    assert r.status.value == "completed"
    d = r.comparison["dev"]
    assert d["best_mean_tokens"] <= d["baseline_mean_tokens"] and d["best_quality"] >= 0.95 * d["baseline_quality"]
    assert r.comparison["holdout"] is not None


AGENT_BASE = {"system_prompt": CONCISE, "tools": ["kb_lookup", "order_status"], "reasoning_budget": 32,
              "memory_policy": "all", "model": "mock-small"}


def test_agent_engine_e2e_and_allowlist(records):
    r = run("agent", AGENT_BASE, records, constraints=Constraints(tool_allowlist=["kb_lookup", "order_status"]))
    assert r.status.value == "completed"
    for c in r.candidates:
        assert set(c["config"].get("tools", [])) <= {"kb_lookup", "order_status"}
    e = get_engine("agent", ExperimentConfig(engine="agent", constraints=Constraints(tool_allowlist=["kb_lookup"])))
    errs = e.validate_baseline(AGENT_BASE)
    assert any("not on allowlist" in x for x in errs)
    e2 = get_engine("agent", ExperimentConfig(engine="agent"))
    assert e2.validate_baseline(AGENT_BASE) == []
    assert any("unauthorised tool" in v for v in e2.validate({**AGENT_BASE, "tools": ["calculator"]}))
    assert e2.validate({**AGENT_BASE, "temperature": 9})
    rng = random.Random(0)
    cfg = AGENT_BASE
    for _ in range(60):
        cfg, _ = e2.mutate(cfg, rng)
        assert set(cfg.get("tools", [])) <= {"kb_lookup", "order_status"}


def test_agent_tool_execution(records):
    from evotune.core.budget import BudgetLedger
    from evotune.core.evaluator import ExecContext
    from evotune.providers.mock import MockProvider
    e = get_engine("agent", ExperimentConfig(engine="agent"))
    e.validate_baseline(AGENT_BASE)
    p = MockProvider()
    rec = DatasetRecord(id="x", input="where is my order", expected="general", metadata={"tool": "order_status", "history": ["a", "b"]})
    t = e.execute(AGENT_BASE, rec, p, ExecContext(provider=p, ledger=BudgetLedger()))
    assert t.tool_calls == 1 and "order status" in t.output


def test_tools_safe():
    assert calculator("2+3*4") == "14"
    assert calculator("__import__('os')") == "calculator error"
    with pytest.raises(PermissionError):
        run_tool("kb_lookup", "x", [])
    with pytest.raises(PermissionError):
        run_tool("shell", "ls", ["shell"])


MODEL_BASE = {"model": "mock-large", "temperature": 0.8, "top_p": 0.9, "max_tokens": 256,
              "context_length": 4096, "quantization": "f16", "system_prompt": RULES}


def test_model_engine_e2e(records):
    r = run("model", MODEL_BASE, records, provider_options={"simulated_pricing": True},
            constraints=Constraints(allowed_models=["mock-tiny", "mock-small", "mock-large"]))
    assert r.status.value == "completed"
    assert r.fitness_params["cost_available"] and r.baseline.dev.cost_source == "estimated"
    assert r.comparison["dev"]["best_mean_cost_usd"] <= r.comparison["dev"]["baseline_mean_cost_usd"]


def test_model_engine_es_and_validation():
    e = get_engine("model", ExperimentConfig(engine="model", constraints=Constraints(allowed_models=["mock-small", "mock-large"])))
    assert e.validate_baseline(MODEL_BASE) == []
    rng = random.Random(5)
    cfg = MODEL_BASE
    for _ in range(50):
        cfg, op = e.mutate(cfg, rng)
        assert e.validate(cfg) == [], (op, cfg)
    assert "_es" in cfg and "_es" not in e.export(cfg)
    assert e.validate({**MODEL_BASE, "model": "gpt-x"})
    assert e.validate({**MODEL_BASE, "temperature": 5})
    with pytest.raises(NotImplementedError, match="EXPERIMENTAL"):
        evolve_weights()


FLOW = """
output: classify
nodes:
  - {id: summarise, type: llm, optional: true, prompt: "Summarise."}
  - {id: kb, type: tool, tool: kb_lookup, optional: true, parallel: true}
  - id: classify
    type: llm
    depends_on: [summarise, kb]
    prompt: |
%s
""" % "\n".join("      " + ln for ln in CONCISE.splitlines())


def test_flow_engine_e2e(records):
    base = load_flow(FLOW)
    r = run("flow", base, records)
    assert r.status.value == "completed"
    assert r.comparison["dev"]["best_mean_tokens"] <= r.comparison["dev"]["baseline_mean_tokens"]


def test_flow_validation():
    base = load_flow(FLOW)
    e = get_engine("flow", ExperimentConfig(engine="flow"))
    assert e.validate_baseline(base) == []
    cyc = load_flow(FLOW)
    cyc["nodes"][0]["depends_on"] = ["classify"]
    assert any("cycle" in v for v in e.validate(cyc))
    missing = {"output": "summarise", "nodes": [n for n in base["nodes"] if n["id"] != "classify"]}
    assert any("required node removed" in v for v in e.validate(missing))
    bad_dep = load_flow(FLOW)
    bad_dep["nodes"][2]["depends_on"] = ["ghost"]
    assert any("unknown dependency" in v for v in e.validate(bad_dep))
    tool = load_flow(FLOW)
    tool["nodes"][1]["tool"] = "calculator"
    assert any("unauthorised tool" in v for v in e.validate(tool))
    e2 = get_engine("flow", ExperimentConfig(engine="flow", constraints=Constraints(tool_allowlist=["order_status"])))
    assert any("unauthorised" in v for v in e2.validate_baseline(base))
    order = load_flow(FLOW)
    order["order"] = ["classify", "summarise", "kb"]
    assert any("order violates" in v for v in e.validate(order))
    with pytest.raises(ValueError):
        topo_order([{"id": "a", "depends_on": ["b"]}, {"id": "b", "depends_on": ["a"]}])
    rng = random.Random(7)
    cfg = base
    for _ in range(40):
        cfg, op = e.mutate(cfg, rng)
        assert e.validate(cfg) == [], (op, cfg)


SWARM = {"agents": [{"role": "a", "instructions": CONCISE}, {"role": "b", "instructions": CONCISE},
                    {"role": "c", "instructions": CONCISE}], "rounds": 3, "topology": "broadcast", "termination": "fixed"}


def test_swarm_engine_e2e(records):
    r = run("swarm", SWARM, records)
    assert r.status.value == "completed"
    assert any("EXPERIMENTAL" in n for n in r.notes)
    assert r.comparison["dev"]["best_mean_tokens"] < r.comparison["dev"]["baseline_mean_tokens"]
    e = get_engine("swarm", ExperimentConfig(engine="swarm"))
    e.validate_baseline(SWARM)
    assert e.validate({**SWARM, "agents": SWARM["agents"][:1]})
    assert e.validate({**SWARM, "rounds": 9})
    rng = random.Random(8)
    cfg = SWARM
    for _ in range(40):
        cfg, op = e.mutate(cfg, rng)
        assert e.validate(cfg) == [], op


def test_drop_tool_removes_at_most_one():
    e = get_engine("agent", ExperimentConfig(engine="agent"))
    base = {**AGENT_BASE, "tools": ["kb_lookup", "order_status"]}
    for seed in range(200):
        rng = random.Random(seed)
        new, op = e.mutate(base, rng)
        if op == "drop_tool":
            assert len(new["tools"]) == 1
