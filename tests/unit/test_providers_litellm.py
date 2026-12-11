import json
import sys
from types import ModuleType
from unittest.mock import Mock

import pytest

from evotune.core.budget import BudgetExhausted, BudgetLedger, PaidRequestBlocked, PricingUnavailable
from evotune.core.evaluator import ExecContext
from evotune.providers.base import GenerateRequest, ProviderError, ProviderUnavailable
from evotune.providers.litellm import LiteLLMProvider
from evotune.providers.pricing import load_pricing


@pytest.fixture
def sdk(monkeypatch):
    # Stub the optional SDK before import so its initialization cannot access the network.
    module = ModuleType("litellm")
    module.completion = Mock(return_value={
        "choices": [{"message": {"content": "done"}}],
        "usage": {"prompt_tokens": 7, "completion_tokens": 2},
    })
    module.completion_cost = Mock(return_value=0.009)
    monkeypatch.setitem(sys.modules, "litellm", module)
    return module


def test_paid_reservation_reconciliation_and_exhaustion(sdk, tmp_path):
    table = tmp_path / "prices.json"
    table.write_text(json.dumps({"models": {"fixture/model": {
        "input_price_per_1k": 0.1, "output_price_per_1k": 1,
    }}}))
    provider = LiteLLMProvider(allow_remote=True, pricing_path=table)
    ledger = BudgetLedger(allow_remote=True, max_cost_usd=0.02)
    ctx = ExecContext(provider, ledger)
    request = GenerateRequest(model="fixture/model", prompt="hi", max_tokens=10)
    assert provider.estimate_max_cost(request) == pytest.approx(0.0118)

    response = sdk.completion.return_value

    def completion(**kwargs):
        assert ledger.reserved_cost == pytest.approx(0.0118)
        assert ledger.reserved_calls == 1
        assert kwargs["num_retries"] == 0
        assert kwargs["no-log"] is True
        return response

    sdk.completion.side_effect = completion
    result = ctx.generate(request)
    assert result.token_source == "provider_reported"
    assert ledger.tokens_used == 9
    assert ledger.paid_cost_usd == pytest.approx(0.009)
    assert ledger.reserved_cost == 0
    assert ledger.reserved_calls == 0
    with pytest.raises(BudgetExhausted):
        ctx.generate(request)
    sdk.completion.assert_called_once()


@pytest.mark.parametrize("budget,model,error", [
    (0, "openai/gpt-4o-mini", PaidRequestBlocked),
    (1, "unknown", PricingUnavailable),
])
def test_ledger_rejects_before_call(sdk, budget, model, error):
    ctx = ExecContext(LiteLLMProvider(allow_remote=True),
                      BudgetLedger(allow_remote=True, max_cost_usd=budget))
    with pytest.raises(error):
        ctx.generate(GenerateRequest(model=model))
    sdk.completion.assert_not_called()


def test_opt_in_and_key_redaction(sdk, monkeypatch, caplog):
    secret = "fixture-only-secret"
    monkeypatch.setenv("OPENAI_API_KEY", secret)
    request = GenerateRequest(model="openai/gpt-4o-mini")
    with pytest.raises(ProviderUnavailable, match="allow_remote"):
        LiteLLMProvider().generate(request)
    sdk.completion.assert_not_called()

    provider = LiteLLMProvider(allow_remote=True)
    sdk.completion.side_effect = RuntimeError(f"Authorization: Bearer {secret}")
    with pytest.raises(ProviderError) as error:
        provider.generate(request)
    assert secret not in str(error.value)
    assert error.value.__context__ is None
    assert secret not in repr(provider)
    assert secret not in caplog.text
    assert "api_key" not in sdk.completion.call_args.kwargs


def test_cost_falls_back_to_table_and_reported_usage(sdk):
    sdk.completion_cost.side_effect = ValueError
    result = LiteLLMProvider(allow_remote=True).generate(GenerateRequest(model="openai/gpt-4o-mini"))
    assert result.cost_usd == pytest.approx((7 * 0.00015 + 2 * 0.00060) / 1000)
    assert result.cost_source == "estimated"
    assert result.raw == {}


def test_bad_pricing_fails_closed(tmp_path):
    path = tmp_path / "pricing.yaml"
    path.write_text("models: {test: {input_price_per_1k: .nan, output_price_per_1k: 10}}")
    assert load_pricing(path) == {}
    assert load_pricing(tmp_path / "missing") == {}
