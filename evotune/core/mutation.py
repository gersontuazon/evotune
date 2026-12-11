"""Variation: offspring generation (crossover + mutation) and optional LLM-assisted rewrite."""
from __future__ import annotations

import copy
import random
from typing import Any, Optional

from evotune.core.types import fingerprint
from evotune.providers.base import GenerateRequest


def make_offspring(engine, p1: dict, p2: Optional[dict], rng: random.Random, p_cx: float,
                   p_mut: float, avoid: set[str], max_attempts: int = 8) -> tuple[dict, str]:
    """Create a child config.

    Crossover with probability p_cx (needs p2); mutation with probability p_mut, and always when
    the child would otherwise be a clone of an already-known config (avoids wasted evaluations).
    """
    cfg: dict[str, Any] = copy.deepcopy(p1)
    op = "clone"
    for _ in range(max_attempts):
        op_parts: list[str] = []
        cfg = copy.deepcopy(p1)
        if p2 is not None and rng.random() < p_cx:
            cfg = engine.crossover(copy.deepcopy(p1), copy.deepcopy(p2), rng)
            op_parts.append("crossover")
        if rng.random() < p_mut or fingerprint(cfg) in avoid:
            cfg, mop = engine.mutate(cfg, rng)
            op_parts.append(mop)
        op = "+".join(op_parts) or "clone"
        if fingerprint(cfg) not in avoid:
            return cfg, op
    return cfg, op


def llm_rewrite_text(text: str, ctx, instruction: str = "Rewrite the following instructions more "
                     "concisely. Keep every rule and every quoted value unchanged.") -> Optional[str]:
    """LLM-assisted mutation (OFF by default). Accounted under ledger category 'mutation'."""
    resp = ctx.generate(GenerateRequest(model=ctx.model, system=instruction, prompt=text,
                                        max_tokens=max(16, len(text.split()) + 16)), category="mutation")
    out = resp.text.strip()
    return out or None
