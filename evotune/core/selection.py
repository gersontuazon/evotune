"""Selection: deterministic ranking, elitism and tournament selection."""
from __future__ import annotations

import random

from evotune.core.types import Candidate


def rank_key(c: Candidate):
    """Sort key (ascending = better): feasible first, higher fitness, higher quality, fewer tokens, id."""
    q = c.dev.quality if c.dev else -1.0
    t = c.dev.mean_tokens if c.dev else float("inf")
    f = c.fitness if (c.feasible and c.fitness is not None) else float("-inf")
    return (0 if c.feasible else 1, -f, -q, t, c.id)


def rank(cands: list[Candidate]) -> list[Candidate]:
    return sorted(cands, key=rank_key)


def select_elites(cands: list[Candidate], n: int) -> list[Candidate]:
    """Top-n feasible, evaluated candidates (unique by config fingerprint)."""
    if n <= 0:
        return []
    out: list[Candidate] = []
    seen: set[str] = set()
    for c in rank([c for c in cands if c.feasible and c.dev is not None]):
        if c.fingerprint in seen:
            continue
        seen.add(c.fingerprint)
        out.append(c)
        if len(out) >= n:
            break
    return out


def tournament_select(cands: list[Candidate], k: int, rng: random.Random) -> Candidate:
    if not cands:
        raise ValueError("empty selection pool")
    contenders = [cands[rng.randrange(len(cands))] for _ in range(max(1, k))]
    return min(contenders, key=rank_key)
