"""EvolutionRunner: PRD §8.1 lifecycle end to end.

1 load baseline -> 2 validate dataset -> 3 measure baseline -> 4 init population -> 5 validate
-> 6 evaluate (cache + dedup) -> 7 fitness -> 8 reject infeasible -> 9 select (elitism+tournament)
-> 10 next population -> 11 repeat until stop -> 12 holdout eval of best ONLY at the end
-> 13 compare to baseline -> 14 export (report.py) -> 15 report (report.py).
The holdout split is never touched during search.
"""
from __future__ import annotations

import copy
import random
import time
from typing import Any, Callable, Optional

from pydantic import BaseModel, Field

from evotune import __version__
from evotune.core.budget import BudgetError, BudgetExhausted, BudgetLedger
from evotune.core.config import ExperimentConfig
from evotune.core.evaluator import Evaluator
from evotune.core.fitness import FitnessParams, compute_fitness
from evotune.core.mutation import make_offspring
from evotune.core.population import Population
from evotune.core.selection import rank, select_elites, tournament_select
from evotune.core.types import (AggregateEval, Candidate, DatasetRecord, ExperimentStatus as S,
                                fingerprint)
from evotune.runtime.cache import EvalCache
from evotune.runtime.checkpoint import CheckpointStore

CHECKPOINT_VERSION = 1


class ExperimentResult(BaseModel):
    experiment_id: str
    name: str
    engine: str
    status: S
    stop_reason: Optional[str] = None
    error: Optional[str] = None
    seed: int
    config: dict[str, Any]
    baseline: Optional[Candidate] = None
    best: Optional[Candidate] = None
    best_export: Optional[dict[str, Any]] = None
    fitness_params: Optional[dict[str, Any]] = None
    fitness_notes: list[str] = Field(default_factory=list)
    comparison: dict[str, Any] = Field(default_factory=dict)
    generations: list[dict[str, Any]] = Field(default_factory=list)
    candidates: list[dict[str, Any]] = Field(default_factory=list)
    expenditure: dict[str, Any] = Field(default_factory=dict)
    cache: dict[str, Any] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)
    events: list[dict[str, Any]] = Field(default_factory=list)
    version: str = __version__


def split_holdout(records: list[DatasetRecord], fraction: float, seed: int):
    """Deterministic dev/holdout split (used only when no explicit holdout dataset is given)."""
    if fraction <= 0 or len(records) < 2:
        return list(records), []
    idx = list(range(len(records)))
    random.Random(seed).shuffle(idx)
    n_hold = max(1, int(round(len(records) * fraction)))
    hold = set(idx[:n_hold])
    return ([r for i, r in enumerate(records) if i not in hold],
            [r for i, r in enumerate(records) if i in hold])


def _rng_state(rng: random.Random) -> list:
    v, st, g = rng.getstate()
    return [v, list(st), g]


def _set_rng_state(rng: random.Random, s: list) -> None:
    rng.setstate((s[0], tuple(s[1]), s[2]))


def _strip(agg: Optional[AggregateEval]) -> Optional[dict]:
    if agg is None:
        return None
    d = agg.model_dump(mode="json")
    d.pop("records", None)
    return d


class EvolutionRunner:
    def __init__(self, config: ExperimentConfig, dev_records: list[DatasetRecord],
                 holdout_records: Optional[list[DatasetRecord]] = None, *, provider=None, engine=None,
                 cache: Optional[EvalCache] = None, checkpoint_store: Optional[CheckpointStore] = None,
                 experiment_id: Optional[str] = None,
                 on_event: Optional[Callable[[str, dict], None]] = None,
                 on_generation: Optional[Callable[[dict], None]] = None,
                 should_stop: Optional[Callable[[], bool]] = None,
                 clock: Callable[[], float] = time.monotonic, max_retries: int = 1):
        from evotune.engines import get_engine
        from evotune.runtime.registry import get_provider
        self.cfg = config
        if holdout_records is None:
            dev_records, holdout_records = split_holdout(dev_records, config.holdout_fraction, config.seed)
        self.dev = list(dev_records)
        self.holdout = list(holdout_records)
        self.provider = provider or get_provider(config.provider, **config.provider_options)
        self.engine = engine or get_engine(config.engine, config)
        self.engine.bind(config)
        self.cache = cache if cache is not None else EvalCache()
        self.store = checkpoint_store
        self.experiment_id = experiment_id or f"exp-{fingerprint(config.to_payload())[:12]}"
        self._on_event = on_event
        self._on_generation = on_generation
        self._should_stop = should_stop or (lambda: False)
        self.ledger = BudgetLedger.from_config(config, clock=clock)
        self.rng = random.Random(config.seed)
        self.pop = Population()
        self.gen = 0
        self.stats: list[dict[str, Any]] = []
        self.events: list[dict[str, Any]] = []
        self.best_fitness: Optional[float] = None
        self.no_improve = 0
        self.baseline: Optional[Candidate] = None
        self.fparams: Optional[FitnessParams] = None
        self.fnotes: list[str] = []
        self.notes: list[str] = []
        self.status = S.QUEUED
        self.evaluator = Evaluator(
            self.engine, self.provider, self.ledger, self.cache, scorer=config.evaluator.scorer,
            scorer_params=config.evaluator.params, model=config.model,
            gen_params=config.generation_params.model_dump(), seed=config.seed,
            tool_allowlist=config.constraints.tool_allowlist, max_retries=max_retries)

    # ------------------------------------------------------------------ events
    def emit(self, etype: str, payload: Optional[dict] = None) -> None:
        ev = {"seq": len(self.events) + 1, "type": etype, "generation": self.gen, "payload": payload or {}}
        self.events.append(ev)
        if self._on_event:
            self._on_event(etype, ev)

    # ------------------------------------------------------------------ validation
    def validate_inputs(self) -> list[str]:
        errs: list[str] = []
        if not self.dev:
            errs.append("dataset: development split is empty")
        ids = [r.id for r in self.dev + self.holdout]
        if len(ids) != len(set(ids)):
            errs.append("dataset: duplicate record ids (or dev/holdout overlap)")
        if self.cfg.evaluator.scorer in ("exact_match", "classification", "contains") and \
                any(r.expected is None for r in self.dev):
            errs.append(f"dataset: scorer {self.cfg.evaluator.scorer} requires 'expected' on every record")
        if self.provider.is_paid and (not self.cfg.allow_remote or self.cfg.budget.max_cost_usd <= 0):
            errs.append("provider: paid provider requires allow_remote=true and max_cost_usd > 0")
        errs += [f"baseline: {v}" for v in self.engine.validate_baseline(self.cfg.baseline)]
        return errs

    # ------------------------------------------------------------------ evaluation
    def _evaluate(self, c: Candidate, category: str = "evaluation") -> None:
        viol = self.engine.validate(c.config)
        if viol:
            c.status, c.violations, c.feasible, c.fitness = "invalid", viol, False, None
            self.emit("candidate_rejected", {"candidate_id": c.id, "reasons": viol})
            return
        prior = self.pop.lookup_evaluated(c.config)
        if prior is not None and prior.id != c.id and prior.dev is not None:
            c.dev = prior.dev
            c.fitness, c.feasible, c.fitness_reasons, c.status = (prior.fitness, prior.feasible,
                                                                   list(prior.fitness_reasons), prior.status)
            c.operator += " (dedup)"
            self._dedup += 1
            return
        c.dev = self.evaluator.evaluate(c.config, self.dev, "dev", category)
        self._score(c)
        self.pop.register_evaluated(c)
        self.emit("candidate_evaluated" if c.feasible else "candidate_rejected",
                  {"candidate_id": c.id, "fitness": c.fitness, "feasible": c.feasible,
                   "quality": c.dev.quality, "mean_tokens": c.dev.mean_tokens, "reasons": c.fitness_reasons})

    def _score(self, c: Candidate) -> None:
        d = c.dev
        cost = None if d.cost_source == "unavailable" else d.mean_cost_usd
        fr = compute_fitness(self.fparams, d.quality, d.mean_tokens, cost, d.valid, d.violations)
        c.fitness, c.feasible, c.fitness_reasons = fr.fitness, fr.feasible, fr.reasons
        c.status = "evaluated" if fr.feasible else "rejected"

    def _measure_baseline(self) -> None:
        b = self.pop.add(copy.deepcopy(self.cfg.baseline), 0, "baseline", is_baseline=True)
        b.dev = self.evaluator.evaluate(b.config, self.dev, "dev", "baseline")
        d = b.dev
        self.fparams = FitnessParams(
            q0=d.quality, t0=d.mean_tokens, c0=d.mean_cost_usd,
            cost_available=d.cost_source != "unavailable",
            w_tokens=self.cfg.objectives.token_efficiency, w_cost=self.cfg.objectives.cost_efficiency,
            min_quality_retention=self.cfg.constraints.minimum_quality_retention,
            min_quality_absolute=self.cfg.constraints.minimum_quality_absolute)
        self.fnotes = self.fparams.effective_weights()[2]
        self._score(b)
        if d.errors == d.n_records:
            raise RuntimeError("baseline evaluation failed on every record (provider errors)")
        self.pop.register_evaluated(b)
        self.baseline = b
        self.emit("baseline_evaluated", {"candidate_id": b.id, "quality": d.quality, "mean_tokens": d.mean_tokens,
                                         "mean_cost_usd": d.mean_cost_usd, "q_min": self.fparams.q_min,
                                         "notes": self.fnotes})

    # ------------------------------------------------------------------ generation loop
    def _init_population(self) -> None:
        members = [self.baseline]
        for cfg, op in self.engine.initial_population(self.cfg.baseline, self.cfg.population_size, self.rng):
            if fingerprint(cfg) == self.baseline.fingerprint:
                continue
            members.append(self.pop.add(cfg, 0, op, [self.baseline.id]))
        self.pop.set_current(members[: self.cfg.population_size])

    def _run_generation(self) -> None:
        self._dedup = 0
        hits0, calls0 = self.cache.hits, self.ledger.calls_used
        self.emit("generation_started", {"generation": self.gen})
        for c in self.pop.members():
            if c.dev is None and c.status == "pending":
                if self.ledger.is_exhausted():
                    raise BudgetExhausted(self.ledger.exhausted_reason or "budget")
                self._evaluate(c)
        members = self.pop.members()
        elites = select_elites(members, self.cfg.elite_count)
        for c in members:
            c.is_elite = c in elites
        ranked = rank(members)
        top = ranked[0]
        feas = [c.fitness for c in members if c.feasible and c.fitness is not None]
        best_f = top.fitness if top.feasible else None
        if best_f is not None and (self.best_fitness is None or best_f > self.best_fitness + 1e-9):
            self.best_fitness, self.no_improve = best_f, 0
        else:
            self.no_improve += 1
        st = {
            "generation": self.gen, "population": len(members),
            "evaluated": sum(1 for c in members if c.dev is not None),
            "invalid": sum(1 for c in members if c.status == "invalid"),
            "rejected": sum(1 for c in members if c.status == "rejected"),
            "feasible": len(feas), "dedup_hits": self._dedup, "cache_hits": self.cache.hits - hits0,
            "model_calls": self.ledger.calls_used - calls0,
            "best_candidate_id": top.id, "best_fitness": best_f,
            "best_quality": top.dev.quality if top.dev else None,
            "best_mean_tokens": top.dev.mean_tokens if top.dev else None,
            "best_mean_cost_usd": top.dev.mean_cost_usd if top.dev else None,
            "mean_fitness": (sum(feas) / len(feas)) if feas else None,
            "cumulative_tokens": self.ledger.tokens_used, "cumulative_cost_usd": self.ledger.cost_used,
            "cumulative_model_calls": self.ledger.calls_used, "no_improve": self.no_improve,
        }
        self.stats.append(st)
        self.ledger.generations_run = self.gen + 1
        self.emit("generation_completed", st)
        if self._on_generation:
            self._on_generation(st)

    def _next_generation(self) -> None:
        members = self.pop.members()
        elites = select_elites(members, self.cfg.elite_count)
        pool = [c for c in members if c.dev is not None and c.status != "invalid"] or [self.baseline]
        avoid = set(self.pop.by_fp) | {c.fingerprint for c in members}
        new = list(elites)
        self.gen += 1
        while len(new) < self.cfg.population_size:
            p1 = tournament_select(pool, self.cfg.tournament_size, self.rng)
            p2 = tournament_select(pool, self.cfg.tournament_size, self.rng) if len(pool) > 1 else None
            cfg, op = make_offspring(self.engine, p1.config, p2.config if p2 else None, self.rng,
                                     self.cfg.crossover_probability, self.cfg.mutation_probability, avoid)
            parents = [p1.id] + ([p2.id] if p2 is not None and "crossover" in op else [])
            avoid.add(fingerprint(cfg))
            new.append(self.pop.add(cfg, self.gen, op, parents))
        self.pop.set_current(new)

    # ------------------------------------------------------------------ checkpoint
    def checkpoint(self) -> dict[str, Any]:
        return {
            "version": CHECKPOINT_VERSION, "experiment_id": self.experiment_id,
            "config": self.cfg.to_payload(), "generation": self.gen, "rng": _rng_state(self.rng),
            "population": self.pop.state(), "baseline_id": self.baseline.id if self.baseline else None,
            "fitness_params": self.fparams.model_dump() if self.fparams else None, "fitness_notes": self.fnotes,
            "stats": self.stats, "best_fitness": self.best_fitness, "no_improve": self.no_improve,
            "ledger": self.ledger.state(), "events": self.events, "notes": self.notes,
        }

    def _restore(self, st: dict[str, Any]) -> None:
        if st.get("version") != CHECKPOINT_VERSION:
            raise ValueError("incompatible checkpoint version")
        if fingerprint(st["config"]) != fingerprint(self.cfg.to_payload()):
            raise ValueError("checkpoint config does not match experiment config")
        self.gen = st["generation"]
        _set_rng_state(self.rng, st["rng"])
        self.pop = Population.from_state(st["population"])
        self.baseline = self.pop.archive[st["baseline_id"]]
        self.fparams = FitnessParams(**st["fitness_params"])
        self.fnotes = st["fitness_notes"]
        self.stats = st["stats"]
        self.best_fitness = st["best_fitness"]
        self.no_improve = st["no_improve"]
        self.ledger.load_state(st["ledger"])
        self.events = st["events"]
        self.notes = st.get("notes", [])

    def _save_checkpoint(self) -> None:
        if self.store is not None:
            self.store.save(self.experiment_id, self.checkpoint())
            self.emit("checkpoint_saved", {"generation": self.gen})

    # ------------------------------------------------------------------ main
    def run(self, resume_from: Optional[dict[str, Any]] = None) -> ExperimentResult:
        self.status = S.RUNNING
        stop_reason: Optional[str] = None
        error: Optional[str] = None
        try:
            if resume_from is not None:
                self._restore(resume_from)
                self.emit("experiment_resumed", {"generation": self.gen})
                need_eval = False
            else:
                self.emit("experiment_started", {"engine": self.cfg.engine, "provider": self.provider.name,
                                                 "model": self.cfg.model, "dev_records": len(self.dev),
                                                 "holdout_records": len(self.holdout)})
                errs = self.validate_inputs()
                if errs:
                    self.status = S.VALIDATION_FAILED
                    self.emit("validation_failed", {"errors": errs})
                    return self._result("validation_failed", "; ".join(errs))
                self._measure_baseline()
                self._init_population()
                need_eval = True
            while True:
                if self._should_stop():
                    self.status, stop_reason = S.STOPPED, "stop_requested"
                    break
                if need_eval:
                    self._run_generation()
                    self._save_checkpoint()
                need_eval = True
                if self.gen + 1 >= self.cfg.generations:
                    stop_reason = "max_generations"
                    break
                if self.no_improve >= self.cfg.early_stopping_patience:
                    stop_reason = "early_stopping"
                    self.emit("early_stopped", {"patience": self.cfg.early_stopping_patience})
                    break
                if self._should_stop():
                    self.status, stop_reason = S.STOPPED, "stop_requested"
                    break
                if self.ledger.is_exhausted():
                    raise BudgetExhausted(self.ledger.exhausted_reason or "budget")
                self._next_generation()
            if self.status == S.RUNNING:
                self.status = S.COMPLETED
        except BudgetExhausted as e:
            self.status, stop_reason = S.BUDGET_EXHAUSTED, f"budget_exhausted:{e.resource}"
            self.emit("budget_exhausted", {"resource": e.resource, "detail": str(e)})
            self._save_checkpoint()
        except BudgetError as e:
            self.status, error = S.FAILED, f"{type(e).__name__}: {e}"
        except Exception as e:  # noqa: BLE001 - surfaced as FAILED with message
            self.status, error = S.FAILED, f"{type(e).__name__}: {e}"
        if self.status == S.FAILED:
            self.emit("experiment_failed", {"error": error})
            return self._result(stop_reason, error)
        if self.status == S.STOPPED:
            self.emit("experiment_stopped", {"generation": self.gen})
        self._holdout()
        self.emit("experiment_completed" if self.status == S.COMPLETED else "experiment_finished",
                  {"status": self.status.value, "stop_reason": stop_reason})
        return self._result(stop_reason, error)

    def best_candidate(self) -> Optional[Candidate]:
        evaluated = [c for c in self.pop.archive.values() if c.dev is not None]
        if not evaluated:
            return None
        top = rank(evaluated)[0]
        return top if top.feasible else self.baseline

    def _holdout(self) -> None:
        """Step 12: evaluate baseline + best on unseen holdout data (only now, never during search)."""
        best = self.best_candidate()
        if best is None or not self.holdout:
            self.notes.append("holdout: skipped (no holdout records)" if not self.holdout else "holdout: skipped")
            return
        if self.status == S.BUDGET_EXHAUSTED:
            self.notes.append("holdout: skipped because the budget is exhausted")
            return
        try:
            for c in ([self.baseline, best] if best.id != self.baseline.id else [self.baseline]):
                c.holdout = self.evaluator.evaluate(c.config, self.holdout, "holdout", "validation")
            if best.id == self.baseline.id:
                best.holdout = self.baseline.holdout
            self.emit("holdout_evaluated", {"baseline_quality": self.baseline.holdout.quality,
                                            "best_quality": best.holdout.quality})
        except BudgetError as e:
            self.notes.append(f"holdout: skipped ({e})")

    @staticmethod
    def _compare(b: Optional[AggregateEval], c: Optional[AggregateEval]) -> Optional[dict[str, Any]]:
        if b is None or c is None:
            return None

        def red(x0, x1):
            return None if not x0 else round(100.0 * (1 - x1 / x0), 4)
        return {
            "baseline_quality": b.quality, "best_quality": c.quality,
            "quality_retention": (c.quality / b.quality) if b.quality > 0 else None,
            "baseline_mean_tokens": b.mean_tokens, "best_mean_tokens": c.mean_tokens,
            "token_reduction_pct": red(b.mean_tokens, c.mean_tokens),
            "baseline_mean_cost_usd": b.mean_cost_usd, "best_mean_cost_usd": c.mean_cost_usd,
            "cost_reduction_pct": red(b.mean_cost_usd, c.mean_cost_usd),
            "cost_source": c.cost_source, "token_source": c.token_source,
            "baseline_mean_latency_s": b.mean_latency_s, "best_mean_latency_s": c.mean_latency_s,
        }

    def _result(self, stop_reason: Optional[str], error: Optional[str]) -> ExperimentResult:
        best = self.best_candidate()
        comparison = {}
        if self.baseline is not None and best is not None:
            comparison = {"dev": self._compare(self.baseline.dev, best.dev),
                          "holdout": self._compare(self.baseline.holdout, best.holdout),
                          "best_is_baseline": best.id == self.baseline.id}
        cands = []
        for c in self.pop.archive.values():
            row = c.summary()
            row["config"] = c.config
            cands.append(row)
        if self.engine.experimental:
            self.notes.append(f"engine '{self.engine.name}' is EXPERIMENTAL")
        self.cache.save()
        return ExperimentResult(
            experiment_id=self.experiment_id, name=self.cfg.name, engine=self.cfg.engine, status=self.status,
            stop_reason=stop_reason, error=error, seed=self.cfg.seed, config=self.cfg.to_payload(),
            baseline=self.baseline, best=best,
            best_export=self.engine.export(best.config) if best else None,
            fitness_params=(self.fparams.model_dump() | {"q_min": self.fparams.q_min}) if self.fparams else None,
            fitness_notes=self.fnotes, comparison=comparison, generations=self.stats, candidates=cands,
            expenditure=self.ledger.summary(), cache=self.cache.stats(), notes=self.notes, events=self.events)
