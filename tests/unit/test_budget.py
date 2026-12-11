import pytest

from evotune.core.budget import (BudgetExhausted, BudgetLedger, PaidRequestBlocked, PricingUnavailable)


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


def test_reserve_reconcile_release():
    l = BudgetLedger(max_cost_usd=1.0, allow_remote=True)
    r = l.reserve("evaluation", 0.4, 100, paid=True)
    assert l.reserved_cost == 0.4 and l.reserved_tokens == 100
    l.reconcile(r, 0.1, 60)
    assert l.reserved_cost == 0 and l.paid_cost_usd == 0.1 and l.tokens_used == 60 and l.calls_used == 1
    r2 = l.reserve("retry", 0.2, 10, paid=True)
    l.release(r2)
    assert l.reserved_cost == 0 and l.calls_used == 1
    with pytest.raises(ValueError):
        l.release(r2)


def test_cost_exhausted():
    l = BudgetLedger(max_cost_usd=0.5, allow_remote=True)
    l.reconcile(l.reserve("evaluation", 0.4, 1, True), 0.4, 1)
    with pytest.raises(BudgetExhausted) as e:
        l.reserve("evaluation", 0.2, 1, True)
    assert e.value.resource == "cost_usd" and l.is_exhausted()


def test_zero_dollar_blocks_paid_allows_local():
    l = BudgetLedger(max_cost_usd=0.0, allow_remote=True)
    with pytest.raises(PaidRequestBlocked):
        l.reserve("evaluation", 0.0, 1, paid=True)
    r = l.reserve("evaluation", 0.0, 1, paid=False)
    l.reconcile(r, 0.0, 1)
    assert l.calls_used == 1


def test_remote_disabled_blocks_paid():
    l = BudgetLedger(max_cost_usd=5.0, allow_remote=False)
    with pytest.raises(PaidRequestBlocked):
        l.reserve("evaluation", 0.01, 1, paid=True)


def test_unknown_pricing_rejected():
    l = BudgetLedger(max_cost_usd=5.0, allow_remote=True)
    with pytest.raises(PricingUnavailable):
        l.reserve("evaluation", None, 1, paid=True)


def test_token_and_call_limits():
    l = BudgetLedger(max_total_tokens=100, max_model_calls=2)
    l.reconcile(l.reserve("baseline", 0, 50, False), 0, 50)
    with pytest.raises(BudgetExhausted):
        l.reserve("evaluation", 0, 60, False)
    l2 = BudgetLedger(max_model_calls=1)
    l2.reconcile(l2.reserve("baseline", 0, 1, False), 0, 1)
    with pytest.raises(BudgetExhausted):
        l2.reserve("evaluation", 0, 1, False)


def test_runtime_and_generations():
    c = Clock()
    l = BudgetLedger(max_runtime_seconds=10, max_generations=3, clock=c)
    l.check_runtime()
    c.t = 11
    with pytest.raises(BudgetExhausted):
        l.check_runtime()
    with pytest.raises(BudgetExhausted):
        l.check_generation(4)


def test_categories_and_state_roundtrip():
    l = BudgetLedger()
    for cat in ("baseline", "generation", "evaluation", "mutation", "validation", "retry"):
        l.reconcile(l.reserve(cat, 0, 5, False), 0.001, 5)
    l.record_cache_hit("evaluation")
    s = l.summary()
    assert s["total"]["model_calls"] == 6 and s["by_category"]["evaluation"]["cache_hits"] == 1
    l2 = BudgetLedger()
    l2.load_state(l.state())
    assert l2.tokens_used == 30
    with pytest.raises(ValueError):
        l.reserve("bogus", 0, 1, False)
