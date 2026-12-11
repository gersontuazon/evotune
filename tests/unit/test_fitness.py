import math

import pytest

from evotune.core.fitness import FitnessParams, compute_fitness


def P(**kw):
    d = dict(q0=1.0, t0=100.0, c0=0.01)
    d.update(kw)
    return FitnessParams(**d)


def test_formula_default_weights():
    r = compute_fitness(P(), quality=1.0, tokens=50, cost=0.005)
    assert r.feasible and math.isclose(r.fitness, 0.5 * 0.5 + 0.5 * 0.5)
    assert r.w_tokens == 0.5 and r.w_cost == 0.5


def test_custom_weights():
    r = compute_fitness(P(w_tokens=0.8, w_cost=0.2), 1.0, 80, 0.01)
    assert math.isclose(r.fitness, 0.8 * 0.2)


def test_zero_cost_baseline_disables_cost_and_renormalises():
    r = compute_fitness(P(c0=0.0), 1.0, 50, 0.0)
    assert r.w_tokens == 1.0 and r.w_cost == 0.0 and r.cost_term is None
    assert math.isclose(r.fitness, 0.5)
    assert any("cost_term_disabled" in n for n in r.notes)


def test_cost_unavailable_disables_cost():
    r = compute_fitness(P(cost_available=False), 1.0, 25, None)
    assert math.isclose(r.fitness, 0.75)


def test_candidate_cost_unavailable():
    r = compute_fitness(P(), 1.0, 50, None)
    assert math.isclose(r.fitness, 0.5) and r.w_cost == 0.0


def test_zero_token_baseline_disables_token_term():
    r = compute_fitness(P(t0=0.0), 1.0, 10, 0.005)
    assert r.token_term is None and r.w_cost == 1.0 and math.isclose(r.fitness, 0.5)


def test_both_disabled_flagged():
    r = compute_fitness(P(t0=0, c0=0), 1.0, 10, 0)
    assert r.fitness == 0.0 and r.flagged


def test_nan_denominator():
    r = compute_fitness(P(t0=float("nan")), 1.0, 10, 0.005)
    assert r.token_term is None


def test_quality_constraint_default_95pct():
    p = P(q0=0.8)
    assert math.isclose(p.q_min, 0.76)
    assert not compute_fitness(p, 0.75, 10, 0.001).feasible
    assert compute_fitness(p, 0.76, 10, 0.001).feasible


def test_stricter_absolute_threshold():
    p = P(q0=0.8, min_quality_absolute=0.9)
    assert p.q_min == 0.9
    r = compute_fitness(p, 0.85, 10, 0.001)
    assert not r.feasible and "quality_below_min" in r.reasons[0]


def test_invalid_and_violations_infeasible():
    r = compute_fitness(P(), 1.0, 10, 0.001, valid=False, violations=["x"])
    assert not r.feasible and "invalid_output" in r.reasons and "violation: x" in r.reasons


def test_objectives_must_sum_to_one():
    from evotune.core.config import Objectives
    with pytest.raises(ValueError):
        Objectives(token_efficiency=0.7, cost_efficiency=0.7)
