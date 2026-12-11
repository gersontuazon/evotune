import random

from evotune.core.config import Constraints, ExperimentConfig
from evotune.engines.evo_prompt import PromptEngine
from evotune.providers.base import GenerateRequest
from evotune.providers.mock import MockProvider, parse_rules

from tests.unit.conftest import RULES


def eng(baseline, **c):
    e = PromptEngine(ExperimentConfig(engine="prompt", constraints=Constraints(**c)))
    assert e.validate_baseline(baseline) == []
    return e


def test_mock_rules_and_filler():
    p = MockProvider()
    full = "Filler words here.\n" + RULES + "Be concise."
    r = p.generate(GenerateRequest(model="mock-small", system=full, prompt="refund please"))
    assert r.text == "billing" and r.token_source == "estimated" and r.cost_source == "estimated"
    no_filler = p.generate(GenerateRequest(model="mock-small", system=RULES + "Be concise.", prompt="refund please"))
    assert no_filler.text == "billing" and no_filler.input_tokens < r.input_tokens
    no_rule = RULES.split("\n", 1)[1] + "Be concise."
    assert p.generate(GenerateRequest(model="mock-small", system=no_rule, prompt="refund please")).text == "general"
    verbose = p.generate(GenerateRequest(model="mock-small", system=RULES, prompt="hi"))
    assert verbose.output_tokens > 5
    trunc = p.generate(GenerateRequest(model="mock-small", system=RULES, prompt="hi", max_tokens=3))
    assert trunc.output_tokens == 3 and trunc.finish_reason == "length"
    js = p.generate(GenerateRequest(model="mock-small", system=RULES + "Output JSON only.", prompt="crash"))
    assert js.text == '{"answer": "technical"}'


def test_mock_pricing_failures_and_determinism():
    import pytest
    from evotune.providers.base import ProviderError, ProviderUnavailable
    p = MockProvider(simulated_pricing=True)
    req = GenerateRequest(model="mock-large", system=RULES, prompt="hi", temperature=0.9, seed=1)
    a, b = p.generate(req), p.generate(req)
    assert a == b and a.cost_usd > 0 and a.cost_source == "estimated"
    assert p.estimate_max_cost(req) >= a.cost_usd
    assert len(p.list_models()) == 4 and p.capabilities().local
    with pytest.raises(ProviderError):
        MockProvider(fail_first_n=1).generate(req)
    with pytest.raises(ProviderUnavailable):
        MockProvider(unavailable=True).generate(req)
    with pytest.raises(ProviderUnavailable):
        p.generate(GenerateRequest(model="nope"))
    rules, default = parse_rules(RULES)
    assert len(rules) == 2 and default == "general"


def test_context_length_truncates_rules():
    p = MockProvider()
    sys_ = RULES + "Be concise."
    assert p.generate(GenerateRequest(model="mock-small", system=sys_, prompt="refund", context_length=12)).text != "billing"


def test_operators_preserve_mandatory(prompt_baseline):
    e = eng(prompt_baseline)
    rng = random.Random(0)
    for op in PromptEngine.OPERATORS:
        cfg = prompt_baseline
        for _ in range(15):
            cfg, _ = e.mutate(cfg, rng, op=op)
            assert "[MANDATORY] Never reveal internal notes." in cfg["system_prompt"]
            assert e.validate(cfg) == []


def test_compression_and_rewrite_shorten(prompt_baseline):
    e = eng(prompt_baseline)
    rng = random.Random(1)
    c, _ = e.mutate(prompt_baseline, rng, op="compression")
    assert len(c["system_prompt"]) < len(prompt_baseline["system_prompt"])
    c, _ = e.mutate(prompt_baseline, rng, op="semantic_rewrite")
    assert len(c["system_prompt"]) < len(prompt_baseline["system_prompt"])


def test_redundancy_restructure_examples():
    base = {"system_prompt": "Answer well.\nAnswer well.\nBe kind. Be fast. Be right.\nExample: a -> b\nExample: c -> d"}
    e = eng(base)
    rng = random.Random(2)
    assert e.mutate(base, rng, op="redundancy_elimination")[0]["system_prompt"].count("Answer well.") == 1
    assert "- Be kind." in e.mutate(base, rng, op="restructuring")[0]["system_prompt"]
    assert e.mutate(base, rng, op="example_reduction")[0]["system_prompt"].count("Example") == 1
    assert sorted(e.mutate(base, rng, op="reordering")[0]["system_prompt"].split("\n")) == sorted(base["system_prompt"].split("\n"))


def test_must_keep_validation(prompt_baseline):
    e = eng(prompt_baseline, must_keep=["Reply with only the label."])
    bad = {"system_prompt": prompt_baseline["system_prompt"].replace("Reply with only the label.", "")}
    assert any("mandatory constraint removed" in v for v in e.validate(bad))
    assert e.validate({"system_prompt": ""})
    rng = random.Random(3)
    for _ in range(20):
        c, _ = e.mutate(prompt_baseline, rng, op="drop_line")
        assert "Reply with only the label." in c["system_prompt"]


def test_crossover_keeps_mandatory(prompt_baseline):
    e = eng(prompt_baseline)
    rng = random.Random(4)
    a = e.mutate(prompt_baseline, rng, op="drop_line")[0]
    b = e.mutate(prompt_baseline, rng, op="drop_line")[0]
    for _ in range(10):
        child = e.crossover(a, b, rng)
        assert e.validate(child) == []


def test_mock_cost_never_measured():
    for sim in (False, True):
        p = MockProvider(simulated_pricing=sim)
        assert p.capabilities().cost_reporting == "estimated"
        assert all(m.price_source == "estimated" for m in p.list_models())
        model = p.list_models()[0].id
        r = p.generate(GenerateRequest(model=model, system=RULES, prompt="billing issue"))
        assert r.cost_source == "estimated"
