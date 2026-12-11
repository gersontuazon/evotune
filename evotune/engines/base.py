"""Common Engine protocol shared by all optimisation engines (PRD FR-006)."""
from __future__ import annotations

import copy
import random
from typing import Any, Optional, Protocol, runtime_checkable

from evotune.core.config import ExperimentConfig
from evotune.core.types import DatasetRecord, ExecutionTrace, fingerprint


@runtime_checkable
class Engine(Protocol):
    name: str
    experimental: bool

    def bind(self, exp: ExperimentConfig) -> None: ...
    def validate_baseline(self, baseline: dict[str, Any]) -> list[str]: ...
    def initial_population(self, baseline: dict[str, Any], size: int, rng: random.Random) -> list[tuple[dict, str]]: ...
    def mutate(self, cfg: dict[str, Any], rng: random.Random) -> tuple[dict, str]: ...
    def crossover(self, a: dict[str, Any], b: dict[str, Any], rng: random.Random) -> dict: ...
    def validate(self, cfg: dict[str, Any]) -> list[str]: ...
    def execute(self, cfg: dict[str, Any], record: DatasetRecord, provider, ctx) -> ExecutionTrace: ...


class BaseEngine:
    name = "base"
    experimental = False
    description = ""

    def __init__(self, exp: Optional[ExperimentConfig] = None):
        self.exp = exp or ExperimentConfig(engine="prompt")
        self.baseline: dict[str, Any] = {}

    def bind(self, exp: ExperimentConfig) -> None:
        self.exp = exp

    def validate_baseline(self, baseline: dict[str, Any]) -> list[str]:
        self.baseline = copy.deepcopy(baseline)
        return self.validate(baseline)

    def initial_population(self, baseline: dict[str, Any], size: int,
                           rng: random.Random) -> list[tuple[dict, str]]:
        """Baseline + (size-1) distinct variants, each produced by 1-3 chained mutations."""
        out: list[tuple[dict, str]] = [(copy.deepcopy(baseline), "baseline")]
        seen = {fingerprint(baseline)}
        attempts = 0
        while len(out) < size and attempts < size * 20:
            attempts += 1
            cfg, ops = copy.deepcopy(baseline), []
            for _ in range(rng.randint(1, 3)):
                cfg, op = self.mutate(cfg, rng)
                ops.append(op)
            fp = fingerprint(cfg)
            if fp in seen:
                continue
            seen.add(fp)
            out.append((cfg, "+".join(ops)))
        return out

    def crossover(self, a: dict[str, Any], b: dict[str, Any], rng: random.Random) -> dict:
        """Uniform key-wise crossover (engines override for structured configs)."""
        child = {}
        for k in sorted(set(a) | set(b)):
            if k in a and k in b:
                child[k] = copy.deepcopy(a[k] if rng.random() < 0.5 else b[k])
            else:
                child[k] = copy.deepcopy(a.get(k, b.get(k)))
        return child

    def export(self, cfg: dict[str, Any]) -> dict[str, Any]:
        """Exportable configuration (strips internal keys like ES step sizes)."""
        return {k: v for k, v in cfg.items() if not k.startswith("_")}
