import json
import os
import random

import pytest

from evotune.core.config import Budget, ExperimentConfig
from evotune.core.evolution import EvolutionRunner, split_holdout
from evotune.core.selection import rank, select_elites, tournament_select
from evotune.core.states import InvalidTransition, can_transition, validate_transition
from evotune.core.types import AggregateEval, Candidate
from evotune.providers.mock import MockProvider
from evotune.runtime.cache import EvalCache, make_cache_key
from evotune.runtime.checkpoint import CheckpointStore


def cfg(base, **kw):
    d = dict(engine="prompt", baseline=base, population_size=5, generations=4, evaluator={"scorer": "classification"})
    d.update(kw)
    return ExperimentConfig(**d)


def strip(r):
    d = r.model_dump(mode="json")
    for k in ("expenditure", "events"):
        d.pop(k)
    for c in (d["baseline"], d["best"]):
        for s in ("dev", "holdout"):
            if c and c.get(s):
                c[s].pop("cpu_time_s")
                for rec in c[s]["records"]:
                    rec.pop("cpu_time_s")
    return json.dumps(d, sort_keys=True)


def test_determinism_same_seed(records, prompt_baseline):
    a = EvolutionRunner(cfg(prompt_baseline), records[:6], records[6:]).run()
    b = EvolutionRunner(cfg(prompt_baseline), records[:6], records[6:]).run()
    assert strip(a) == strip(b)
    c = EvolutionRunner(cfg(prompt_baseline, seed=7), records[:6], records[6:]).run()
    assert [x["config"] for x in c.candidates] != [x["config"] for x in a.candidates]


def test_lifecycle_events_and_holdout_only_at_end(records, prompt_baseline):
    seen = []
    gens = []
    r = EvolutionRunner(cfg(prompt_baseline), records[:6], records[6:],
                        on_event=lambda t, p: seen.append(t), on_generation=gens.append).run()
    assert seen[0] == "experiment_started" and "baseline_evaluated" in seen
    assert seen.index("holdout_evaluated") > max(i for i, t in enumerate(seen) if t == "generation_completed")
    assert len(gens) == len(r.generations) and r.best.holdout is not None
    # holdout records were never evaluated during search: only baseline+best carry holdout results
    assert sum(1 for c in r.candidates if c["is_baseline"]) == 1
    assert r.expenditure["by_category"]["validation"]["model_calls"] > 0
    assert r.expenditure["by_category"]["baseline"]["model_calls"] == 6


def test_elitism_monotone_best(records, prompt_baseline):
    r = EvolutionRunner(cfg(prompt_baseline, generations=5, early_stopping_patience=5), records[:6], records[6:]).run()
    fits = [g["best_fitness"] for g in r.generations]
    assert all(b >= a - 1e-12 for a, b in zip(fits, fits[1:]))


def test_cache_hits_and_dedup(records, prompt_baseline):
    cache = EvalCache()
    EvolutionRunner(cfg(prompt_baseline), records[:6], records[6:], cache=cache).run()
    r2 = EvolutionRunner(cfg(prompt_baseline), records[:6], records[6:], cache=cache).run()
    assert r2.expenditure["total"]["cache_hits"] > 0
    assert r2.expenditure["total"]["model_calls"] == 0
    assert r2.baseline.dev.cache_hits == 6


def test_cache_key_invalidation(records):
    base = dict(provider="mock", model="m", model_version="v1", candidate_config={"a": 1}, record=records[0],
                generation_params={"temperature": 0}, evaluator_version="1", scorer={"name": "x"}, seed=1)
    k = make_cache_key(**base)
    for field, val in [("provider", "other"), ("model", "m2"), ("model_version", "v2"), ("candidate_config", {"a": 2}),
                       ("record", records[1]), ("generation_params", {"temperature": 1}), ("evaluator_version", "2"),
                       ("scorer", {"name": "y"}), ("seed", 2)]:
        assert make_cache_key(**{**base, field: val}) != k, field
    assert make_cache_key(**base) == k


def test_cache_persistence(tmp_path):
    from evotune.core.types import EvalResult
    p = str(tmp_path / "c.json")
    c = EvalCache(p)
    c.put("k", EvalResult(record_id="r", quality=1))
    c.put("bad", EvalResult(record_id="r", quality=0, error="boom"))
    c.save()
    c2 = EvalCache(p)
    assert len(c2) == 1 and c2.get("k").cache_hit and c2.get("zz") is None


def test_checkpoint_resume_equals_full_run(records, prompt_baseline, tmp_path):
    full = EvolutionRunner(cfg(prompt_baseline, early_stopping_patience=10), records[:6], records[6:]).run()
    store = CheckpointStore(str(tmp_path))
    calls = {"n": 0}

    def stop():
        calls["n"] += 1
        return calls["n"] > 3
    part = EvolutionRunner(cfg(prompt_baseline, early_stopping_patience=10), records[:6], records[6:],
                           checkpoint_store=store, should_stop=stop, experiment_id="e1").run()
    assert part.status.value == "stopped"
    assert len(part.generations) < len(full.generations)
    state = CheckpointStore(str(tmp_path)).load("e1")
    resumed = EvolutionRunner(cfg(prompt_baseline, early_stopping_patience=10), records[:6], records[6:],
                              experiment_id="e1").run(resume_from=state)
    assert resumed.status.value == "completed"
    assert [g["best_fitness"] for g in resumed.generations] == [g["best_fitness"] for g in full.generations]
    assert resumed.best.config == full.best.config
    with pytest.raises(Exception):
        EvolutionRunner(cfg(prompt_baseline, seed=1), records[:6], records[6:])._restore(state)
    store.delete("e1")
    assert store.load("e1") is None


def test_budget_exhaustion_stops(records, prompt_baseline):
    r = EvolutionRunner(cfg(prompt_baseline, budget=Budget(max_model_calls=10)), records[:6], records[6:]).run()
    assert r.status.value == "budget_exhausted" and r.expenditure["total"]["model_calls"] <= 10
    assert any("holdout: skipped" in n for n in r.notes)
    assert r.best is not None


def test_paid_provider_zero_budget_validation_failed(records, prompt_baseline):
    p = MockProvider()
    p.is_paid = True
    r = EvolutionRunner(cfg(prompt_baseline), records, provider=p).run()
    assert r.status.value == "validation_failed" and "paid provider" in r.error
    assert r.expenditure["total"]["model_calls"] == 0


def test_validation_failures(records, prompt_baseline):
    r = EvolutionRunner(cfg({"system_prompt": ""}), records).run()
    assert r.status.value == "validation_failed"
    r = EvolutionRunner(cfg(prompt_baseline), []).run()
    assert r.status.value == "validation_failed"
    dup = records[:2] + records[:1]
    assert EvolutionRunner(cfg(prompt_baseline), dup, []).run().status.value == "validation_failed"


def test_provider_failures_retry_and_fail(records, prompt_baseline):
    r = EvolutionRunner(cfg(prompt_baseline), records[:6], records[6:], provider=MockProvider(fail_first_n=1)).run()
    assert r.status.value == "completed" and r.expenditure["by_category"]["retry"]["model_calls"] >= 1
    r = EvolutionRunner(cfg(prompt_baseline), records[:6], records[6:], provider=MockProvider(unavailable=True)).run()
    assert r.status.value == "failed" and "baseline evaluation failed" in r.error
    r = EvolutionRunner(cfg(prompt_baseline), records[:6], records[6:], provider=MockProvider(failure_rate=0.3, seed=3)).run()
    assert r.status.value in ("completed", "failed")


def test_split_holdout_deterministic(records):
    a = split_holdout(records, 0.25, 1)
    assert a == split_holdout(records, 0.25, 1) and len(a[1]) == 2
    assert split_holdout(records, 0, 1) == (records, [])


def _c(i, q, f, feas=True):
    return Candidate(id=f"c{i}", config={"i": i}, dev=AggregateEval(quality=q, mean_tokens=10, n_records=1),
                     fitness=f, feasible=feas, status="evaluated" if feas else "rejected")


def test_selection_and_elitism():
    cs = [_c(1, 1.0, 0.1), _c(2, 1.0, 0.5), _c(3, 0.2, 0.9, feas=False), _c(4, 0.9, 0.3)]
    assert [c.id for c in rank(cs)] == ["c2", "c4", "c1", "c3"]
    assert [c.id for c in select_elites(cs, 2)] == ["c2", "c4"]
    assert select_elites(cs, 0) == [] and select_elites(cs, -1) == []
    assert tournament_select(cs, len(cs) * 10, random.Random(0)).id == "c2"
    with pytest.raises(ValueError):
        tournament_select([], 2, random.Random(0))


def test_state_transitions():
    assert can_transition("draft", "queued") and can_transition("running", "stopping")
    assert can_transition("stopped", "queued")
    with pytest.raises(InvalidTransition):
        validate_transition("completed", "running")
    with pytest.raises(InvalidTransition):
        validate_transition("draft", "running")


def test_holdout_untouched_during_search_and_exports_have_no_secrets(records, prompt_baseline, monkeypatch, tmp_path):
    """PRD §9.4 / §21: holdout inputs reach the model only after all dev work; exports carry no env secrets."""
    from evotune.report import write_outputs
    secret = "sk-test-SECRET-1234567890abcdef"
    monkeypatch.setenv("OPENAI_API_KEY", secret)
    seen: list[str] = []

    class Spy(MockProvider):
        def generate(self, req):
            seen.append(req.prompt)
            return super().generate(req)

    dev, hold = records[:6], records[6:]
    r = EvolutionRunner(cfg(prompt_baseline), dev, hold, provider=Spy()).run()
    dev_idx = [i for i, p in enumerate(seen) if p in {x.input for x in dev}]
    hold_idx = [i for i, p in enumerate(seen) if p in {x.input for x in hold}]
    assert dev_idx and hold_idx and min(hold_idx) > max(dev_idx)
    out = write_outputs(r, str(tmp_path))
    assert out and all(secret not in open(p).read() for p in out.values())
