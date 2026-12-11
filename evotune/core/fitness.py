"""PRD §9 fitness: F = wT(1 - Ti/T0) + wC(1 - Ci/C0)  subject to  Qi >= Qmin.

Zero/invalid denominators (PRD §9.2):
- C0 == 0, C0 invalid, or cost unavailable  -> cost term disabled, weights renormalised (wT = 1).
- T0 == 0 or invalid                         -> token term disabled (wC = 1).
- both disabled                              -> fitness 0.0, flagged `no_objective`.
"""
from __future__ import annotations

import math
from typing import Optional

from pydantic import BaseModel, Field


class FitnessParams(BaseModel):
    q0: float
    t0: float
    c0: float
    cost_available: bool = True
    w_tokens: float = 0.5
    w_cost: float = 0.5
    min_quality_retention: float = 0.95
    min_quality_absolute: Optional[float] = None

    @property
    def q_min(self) -> float:
        rel = self.min_quality_retention * self.q0
        if self.min_quality_absolute is not None:
            return max(rel, self.min_quality_absolute)
        return rel

    def effective_weights(self) -> tuple[float, float, list[str]]:
        notes: list[str] = []
        token_ok = _valid_denominator(self.t0)
        cost_ok = self.cost_available and _valid_denominator(self.c0)
        if not token_ok:
            notes.append("token_term_disabled: baseline tokens T0 is zero or invalid")
        if not cost_ok:
            notes.append("cost_term_disabled: baseline cost C0 is zero, invalid or unavailable")
        wt = self.w_tokens if token_ok else 0.0
        wc = self.w_cost if cost_ok else 0.0
        s = wt + wc
        if s <= 0:
            if token_ok or cost_ok:  # user set weight 0 on the only valid term
                notes.append("no_objective: remaining objective has zero weight")
            else:
                notes.append("no_objective: both token and cost terms disabled")
            return 0.0, 0.0, notes
        return wt / s, wc / s, notes


class FitnessResult(BaseModel):
    fitness: float
    feasible: bool
    token_term: Optional[float] = None
    cost_term: Optional[float] = None
    w_tokens: float = 0.0
    w_cost: float = 0.0
    q_min: float = 0.0
    reasons: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    flagged: bool = False


def _valid_denominator(x: float) -> bool:
    return x is not None and isinstance(x, (int, float)) and math.isfinite(x) and x > 0


def compute_fitness(
    params: FitnessParams,
    quality: float,
    tokens: float,
    cost: Optional[float],
    valid: bool = True,
    violations: Optional[list[str]] = None,
) -> FitnessResult:
    wt, wc, notes = params.effective_weights()
    token_term = (1.0 - tokens / params.t0) if wt > 0 else None
    cost_term = None
    if wc > 0:
        if cost is None or not math.isfinite(cost):
            # baseline had cost but candidate cost unavailable: cannot compare
            wt, wc, cost_term = 1.0 if token_term is not None else 0.0, 0.0, None
            notes = notes + ["cost_term_disabled: candidate cost unavailable"]
        else:
            cost_term = 1.0 - cost / params.c0
    f = (wt * token_term if token_term is not None else 0.0) + (wc * cost_term if cost_term is not None else 0.0)
    reasons: list[str] = []
    q_min = params.q_min
    if quality + 1e-12 < q_min:
        reasons.append(f"quality_below_min: {quality:.4f} < {q_min:.4f}")
    if not valid:
        reasons.append("invalid_output")
    for v in violations or []:
        reasons.append(f"violation: {v}")
    flagged = any(n.startswith("no_objective") for n in notes)
    return FitnessResult(
        fitness=f, feasible=not reasons, token_term=token_term, cost_term=cost_term,
        w_tokens=wt, w_cost=wc, q_min=q_min, reasons=reasons, notes=notes, flagged=flagged,
    )
