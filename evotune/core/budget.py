"""BudgetLedger: hard resource controls (PRD §20, FR-013).

Paid request protocol: estimate max cost -> reserve -> verify -> execute -> reconcile -> release.
Monetary limit applies to *paid* providers (real money). Simulated/estimated costs from local or
mock providers are tracked per category but never block execution.
Limitation (documented, PRD §20): provider billing discrepancies and in-flight requests mean the
ledger cannot give absolute guarantees; it is conservative by reserving the estimated maximum.
"""
from __future__ import annotations

import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

CATEGORIES = ("baseline", "generation", "evaluation", "mutation", "validation", "retry", "judge")


class BudgetError(Exception):
    """Base class for budget refusals."""


class BudgetExhausted(BudgetError):
    def __init__(self, resource: str, detail: str = ""):
        self.resource = resource
        super().__init__(f"budget exhausted: {resource} {detail}".strip())


class PaidRequestBlocked(BudgetError):
    """Paid request refused (zero-dollar budget or remote not allowed)."""


class PricingUnavailable(BudgetError):
    """Paid request refused: no reliable maximum cost estimate."""


@dataclass
class Reservation:
    id: int
    category: str
    est_cost: float
    est_tokens: int
    paid: bool
    open: bool = True


@dataclass
class _Usage:
    cost_usd: float = 0.0
    tokens: int = 0
    model_calls: int = 0
    cache_hits: int = 0

    def as_dict(self) -> dict[str, Any]:
        return {"cost_usd": round(self.cost_usd, 10), "tokens": self.tokens,
                "model_calls": self.model_calls, "cache_hits": self.cache_hits}


@dataclass
class BudgetLedger:
    max_cost_usd: float = 0.0
    max_total_tokens: Optional[int] = None
    max_model_calls: Optional[int] = None
    max_runtime_seconds: Optional[float] = None
    max_generations: Optional[int] = None
    allow_remote: bool = False
    clock: Callable[[], float] = time.monotonic
    usage: dict[str, _Usage] = field(default_factory=lambda: {c: _Usage() for c in CATEGORIES})
    paid_cost_usd: float = 0.0
    reserved_cost: float = 0.0
    reserved_tokens: int = 0
    reserved_calls: int = 0
    elapsed_offset: float = 0.0
    generations_run: int = 0
    exhausted_reason: Optional[str] = None

    def __post_init__(self):
        self._t0 = self.clock()
        self._ids = itertools.count(1)
        self._open: dict[int, Reservation] = {}

    @classmethod
    def from_config(cls, cfg, clock: Callable[[], float] = time.monotonic) -> "BudgetLedger":
        b = cfg.budget
        return cls(max_cost_usd=b.max_cost_usd, max_total_tokens=b.max_total_tokens,
                   max_model_calls=b.max_model_calls, max_runtime_seconds=b.max_runtime_seconds,
                   max_generations=cfg.generations, allow_remote=cfg.allow_remote, clock=clock)

    # ---- totals
    @property
    def tokens_used(self) -> int:
        return sum(u.tokens for u in self.usage.values())

    @property
    def calls_used(self) -> int:
        return sum(u.model_calls for u in self.usage.values())

    @property
    def cost_used(self) -> float:
        return sum(u.cost_usd for u in self.usage.values())

    def elapsed(self) -> float:
        return self.elapsed_offset + (self.clock() - self._t0)

    # ---- checks
    def _exhaust(self, resource: str, detail: str = "") -> None:
        self.exhausted_reason = resource
        raise BudgetExhausted(resource, detail)

    def check_runtime(self) -> None:
        if self.max_runtime_seconds is not None and self.elapsed() >= self.max_runtime_seconds:
            self._exhaust("runtime", f"{self.elapsed():.1f}s >= {self.max_runtime_seconds}s")

    def check_generation(self, next_generation: int) -> None:
        if self.max_generations is not None and next_generation > self.max_generations:
            self._exhaust("generations", f"{next_generation} > {self.max_generations}")

    def is_exhausted(self) -> bool:
        if self.exhausted_reason:
            return True
        try:
            self.check_runtime()
            if self.max_total_tokens is not None and self.tokens_used >= self.max_total_tokens:
                self._exhaust("tokens")
            if self.max_model_calls is not None and self.calls_used >= self.max_model_calls:
                self._exhaust("model_calls")
        except BudgetExhausted:
            return True
        return False

    def reserve(self, category: str, est_cost: Optional[float], est_tokens: int,
                paid: bool) -> Reservation:
        if category not in self.usage:
            raise ValueError(f"unknown ledger category {category!r}")
        if paid:
            if not self.allow_remote:
                raise PaidRequestBlocked("paid/remote requests disabled (allow_remote=false)")
            if self.max_cost_usd <= 0:
                raise PaidRequestBlocked("zero-dollar budget: paid requests are not permitted")
            if est_cost is None:
                raise PricingUnavailable("pricing unavailable: cannot establish maximum request cost")
        self.check_runtime()
        if self.max_model_calls is not None and self.calls_used + self.reserved_calls + 1 > self.max_model_calls:
            self._exhaust("model_calls", f"limit {self.max_model_calls}")
        if self.max_total_tokens is not None and self.tokens_used + self.reserved_tokens + est_tokens > self.max_total_tokens:
            self._exhaust("tokens", f"limit {self.max_total_tokens}")
        if paid and self.paid_cost_usd + self.reserved_cost + (est_cost or 0.0) > self.max_cost_usd + 1e-12:
            self._exhaust("cost_usd", f"limit {self.max_cost_usd}")
        r = Reservation(next(self._ids), category, est_cost or 0.0, int(est_tokens), paid)
        self._open[r.id] = r
        self.reserved_calls += 1
        self.reserved_tokens += r.est_tokens
        if paid:
            self.reserved_cost += r.est_cost
        return r

    def _close(self, r: Reservation) -> None:
        if not r.open:
            raise ValueError("reservation already closed")
        r.open = False
        self._open.pop(r.id, None)
        self.reserved_calls -= 1
        self.reserved_tokens -= r.est_tokens
        if r.paid:
            self.reserved_cost -= r.est_cost

    def reconcile(self, r: Reservation, actual_cost: float, actual_tokens: int,
                  category: Optional[str] = None) -> None:
        """Record actual usage and release the unused remainder of the reservation."""
        self._close(r)
        u = self.usage[category or r.category]
        u.cost_usd += actual_cost or 0.0
        u.tokens += int(actual_tokens)
        u.model_calls += 1
        if r.paid:
            self.paid_cost_usd += actual_cost or 0.0

    def release(self, r: Reservation, count_call: bool = False) -> None:
        """Release a reservation without usage (e.g. failed request)."""
        self._close(r)
        if count_call:
            self.usage[r.category].model_calls += 1

    def record_cache_hit(self, category: str) -> None:
        self.usage[category].cache_hits += 1

    # ---- (de)serialisation
    def summary(self) -> dict[str, Any]:
        return {
            "by_category": {c: u.as_dict() for c, u in self.usage.items()},
            "total": {"cost_usd": round(self.cost_used, 10), "paid_cost_usd": round(self.paid_cost_usd, 10),
                      "tokens": self.tokens_used, "model_calls": self.calls_used,
                      "cache_hits": sum(u.cache_hits for u in self.usage.values())},
            "limits": {"max_cost_usd": self.max_cost_usd, "max_total_tokens": self.max_total_tokens,
                       "max_model_calls": self.max_model_calls, "max_runtime_seconds": self.max_runtime_seconds,
                       "max_generations": self.max_generations},
            "elapsed_s": round(self.elapsed(), 3),
            "exhausted_reason": self.exhausted_reason,
        }

    def state(self) -> dict[str, Any]:
        return {"usage": {c: u.as_dict() for c, u in self.usage.items()},
                "paid_cost_usd": self.paid_cost_usd, "elapsed": self.elapsed(),
                "generations_run": self.generations_run}

    def load_state(self, st: dict[str, Any]) -> None:
        for c, d in st.get("usage", {}).items():
            self.usage[c] = _Usage(**d)
        self.paid_cost_usd = st.get("paid_cost_usd", 0.0)
        self.elapsed_offset = st.get("elapsed", 0.0)
        self._t0 = self.clock()
        self.generations_run = st.get("generations_run", 0)
