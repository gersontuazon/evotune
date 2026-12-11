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


# ---- PRD §20 protocol proof with a fake paid provider (no network)
from evotune.core.evaluator import ExecContext  # noqa: E402
from evotune.providers.base import (GenerateRequest, GenerateResponse, ModelInfo,  # noqa: E402
                                    Provider, ProviderCapabilities)


class FakePaid(Provider):
    name = "fakepaid"
    is_paid = True

    def __init__(self, ledger, price=0.01, priced=True):
        self.ledger, self.price, self.priced = ledger, price, priced
        self.requests = 0
        self.events = []

    def capabilities(self):
        return ProviderCapabilities(local=False, cost_reporting="provider_reported")

    def list_models(self):
        p = self.price if self.priced else None
        return [ModelInfo(id="m", input_price_per_1k=p, output_price_per_1k=p, price_source="estimated", local=False)]

    def generate(self, req):
        # at execute time a reservation must already be open (reserve -> execute)
        self.events.append(("execute", self.ledger.reserved_cost))
        self.requests += 1
        return GenerateResponse(text="x", model="m", input_tokens=1, output_tokens=1, token_source="provider_reported",
                                cost_usd=self.price, cost_source="provider_reported")


def _ctx(ledger, **kw):
    return ExecContext(provider=FakePaid(ledger, **kw), ledger=ledger)


def test_paid_protocol_order_and_no_requests_after_exhaustion():
    ledger = BudgetLedger(max_cost_usd=0.05, allow_remote=True)
    ctx = _ctx(ledger)
    req = lambda: GenerateRequest(model="m", prompt="a b c", max_tokens=1000)  # est max ~ $0.01 each
    sent = 0
    with pytest.raises(BudgetExhausted):
        for _ in range(100):
            ctx.generate(req())
            sent += 1
    p = ctx.provider
    assert p.requests == sent and 1 <= sent <= 5          # reservation prevents overshoot of the cap
    assert all(r > 0 for _, r in p.events)                # reserved before every paid execute
    assert ledger.reserved_cost == 0 and ledger.paid_cost_usd <= 0.05
    before = p.requests
    with pytest.raises(BudgetExhausted):
        ctx.generate(req())
    assert p.requests == before                           # no new paid request after exhaustion


def test_paid_blocked_through_context_before_any_request():
    for kw, exc in (({}, PaidRequestBlocked),):
        ledger = BudgetLedger(max_cost_usd=0.0, allow_remote=True)
        ctx = _ctx(ledger)
        with pytest.raises(exc):
            ctx.generate(GenerateRequest(model="m", prompt="a"))
        assert ctx.provider.requests == 0
    ledger = BudgetLedger(max_cost_usd=1.0, allow_remote=True)
    ctx = _ctx(ledger, priced=False)
    with pytest.raises(PricingUnavailable):
        ctx.generate(GenerateRequest(model="m", prompt="a"))
    assert ctx.provider.requests == 0
    ctx = _ctx(BudgetLedger(max_cost_usd=1.0, allow_remote=False))
    with pytest.raises(PaidRequestBlocked):
        ctx.generate(GenerateRequest(model="m", prompt="a"))
    assert ctx.provider.requests == 0


def test_mutation_validation_retry_costs_are_ledgered():
    ledger = BudgetLedger(max_cost_usd=1.0, allow_remote=True)
    ctx = _ctx(ledger)
    for cat in ("mutation", "validation", "evaluation"):
        ctx.generate(GenerateRequest(model="m", prompt="a"), category=cat)
    u = ledger.summary()["by_category"]
    assert all(u[c]["model_calls"] == 1 and u[c]["cost_usd"] > 0 for c in ("mutation", "validation", "evaluation"))
    assert ledger.paid_cost_usd == pytest.approx(ledger.cost_used)
