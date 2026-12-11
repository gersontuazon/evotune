"""EvoModel (FR-003): INFERENCE CONFIGURATION optimisation — this is NOT weight fine-tuning.

Optimises: model choice (from allowed list), temperature, top_p, max_tokens, context_length,
quantisation, and simple length-based model routing.
Continuous parameters (temperature, top_p) use a self-adaptive Gaussian evolution strategy
(per-parameter step sizes stored in cfg["_es"], log-normal step-size self-adaptation, seeded RNG).
Discrete parameters use discrete mutation. Model weight evolution is an EXPERIMENTAL stub.
"""
from __future__ import annotations

import copy
import math
import random
from typing import Any

from evotune.core.evaluator import trace_from_responses
from evotune.core.types import DatasetRecord, ExecutionTrace
from evotune.engines.base import BaseEngine
from evotune.providers.base import GenerateRequest

MAX_TOKENS = [8, 16, 32, 64, 128, 256, 512, 1024]
CONTEXT = [256, 512, 1024, 2048, 4096, 8192]
QUANT = ["q4", "q8", "f16"]
BOUNDS = {"temperature": (0.0, 1.5), "top_p": (0.1, 1.0)}
TAU = 1.0 / math.sqrt(2.0)


def evolve_weights(*_args, **_kwargs):
    """EXPERIMENTAL (PRD FR-003 / P2): model weight evolution is not implemented."""
    raise NotImplementedError("EXPERIMENTAL: model weight/adapter evolution is not implemented; "
                              "EvoModel only optimises inference configuration")


class ModelEngine(BaseEngine):
    name = "model"
    description = "EvoModel: inference-configuration optimisation (not weight fine-tuning)"

    def allowed_models(self) -> list[str]:
        return list(self.exp.constraints.allowed_models) or [self.baseline.get("model", self.exp.model)]

    def validate(self, cfg: dict[str, Any]) -> list[str]:
        v = []
        if not isinstance(cfg.get("system_prompt", ""), str):
            v.append("system_prompt must be a string")
        models = [cfg.get("model", self.exp.model)]
        r = cfg.get("routing") or {}
        if r.get("enabled"):
            models += [r.get("short_model"), r.get("long_model")]
        for m in models:
            if m not in self.allowed_models():
                v.append(f"model not allowed: {m!r}")
        for k, (lo, hi) in BOUNDS.items():
            if k in cfg and not lo <= float(cfg[k]) <= hi:
                v.append(f"{k} out of bounds [{lo}, {hi}]")
        if "max_tokens" in cfg and not 1 <= int(cfg["max_tokens"]) <= 32768:
            v.append("max_tokens out of range")
        if "context_length" in cfg and not 64 <= int(cfg["context_length"]) <= 131072:
            v.append("context_length out of range")
        if cfg.get("quantization") not in (None, *QUANT):
            v.append("unsupported quantization")
        return v

    def _es_step(self, c: dict, rng: random.Random) -> None:
        es = c.setdefault("_es", {k: 0.2 for k in BOUNDS})
        g = rng.gauss(0, 1)
        for k, (lo, hi) in BOUNDS.items():
            sigma = max(0.01, min(0.5, es.get(k, 0.2) * math.exp(TAU * g + 0.5 * rng.gauss(0, 1))))
            es[k] = round(sigma, 6)
            cur = float(c.get(k, self.exp.generation_params.model_dump().get(k, (lo + hi) / 2)))
            c[k] = round(min(hi, max(lo, cur + sigma * rng.gauss(0, 1))), 4)

    OPS = ("es_continuous", "es_continuous", "model", "max_tokens", "context_length", "quantization", "routing")

    def mutate(self, cfg: dict[str, Any], rng: random.Random) -> tuple[dict, str]:
        c = copy.deepcopy(cfg)
        op = rng.choice(self.OPS)
        if op == "es_continuous":
            self._es_step(c, rng)
        elif op == "model":
            c["model"] = rng.choice(self.allowed_models())
        elif op == "max_tokens":
            cur = int(c.get("max_tokens", 256))
            i = min(range(len(MAX_TOKENS)), key=lambda j: abs(MAX_TOKENS[j] - cur))
            c["max_tokens"] = MAX_TOKENS[max(0, min(len(MAX_TOKENS) - 1, i + rng.choice((-1, -1, 1))))]
        elif op == "context_length":
            cur = int(c.get("context_length", 4096))
            i = min(range(len(CONTEXT)), key=lambda j: abs(CONTEXT[j] - cur))
            c["context_length"] = CONTEXT[max(0, min(len(CONTEXT) - 1, i + rng.choice((-1, 1))))]
        elif op == "quantization":
            c["quantization"] = rng.choice(QUANT)
        elif op == "routing":
            ms = self.allowed_models()
            c["routing"] = {"enabled": not (c.get("routing") or {}).get("enabled", False),
                            "short_model": rng.choice(ms), "long_model": rng.choice(ms),
                            "threshold_words": rng.choice([8, 16, 32])}
        return c, op

    def route(self, cfg: dict, record: DatasetRecord) -> str:
        r = cfg.get("routing") or {}
        if r.get("enabled"):
            return r["short_model"] if len(record.input.split()) <= int(r.get("threshold_words", 16)) else r["long_model"]
        return cfg.get("model", self.exp.model)

    def execute(self, cfg: dict[str, Any], record: DatasetRecord, provider, ctx) -> ExecutionTrace:
        gp = ctx.gen_params
        req = GenerateRequest(model=self.route(cfg, record), system=cfg.get("system_prompt", ""), prompt=record.input,
                              temperature=float(cfg.get("temperature", gp.get("temperature", 0.0))),
                              top_p=float(cfg.get("top_p", gp.get("top_p", 1.0))),
                              max_tokens=int(cfg.get("max_tokens", gp.get("max_tokens", 256))),
                              context_length=cfg.get("context_length"), quantization=cfg.get("quantization"))
        resp = ctx.generate(req)
        return trace_from_responses([resp], resp.text, steps=1, metadata={"routed_model": req.model})
