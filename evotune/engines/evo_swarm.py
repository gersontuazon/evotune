"""EvoSwarm (FR-004, P1) — EXPERIMENTAL PROTOTYPE.

Config: {"agents": [{"role", "instructions", "model"?}] (2-7), "rounds": 1-5,
         "topology": chain|star|broadcast, "termination": fixed|consensus}
Answer = majority vote over the last round's first tokens (ties -> first agent).
Evaluates whether fewer agents / rounds / messages achieve comparable outcomes.
"""
from __future__ import annotations

import copy
import random
from collections import Counter
from typing import Any

from evotune.core.evaluator import extract_label, trace_from_responses
from evotune.core.types import DatasetRecord, ExecutionTrace
from evotune.engines.base import BaseEngine
from evotune.engines.evo_prompt import PromptEngine
from evotune.providers.base import GenerateRequest

TOPOLOGIES = ("chain", "star", "broadcast")
MIN_AGENTS, MAX_AGENTS, MAX_ROUNDS = 2, 7, 5


class SwarmEngine(BaseEngine):
    name = "swarm"
    experimental = True
    description = "EvoSwarm (EXPERIMENTAL prototype): multi-agent size/rounds/topology optimisation"

    def __init__(self, exp=None):
        super().__init__(exp)
        self._prompt = PromptEngine(exp)

    def bind(self, exp):
        super().bind(exp)
        self._prompt.bind(exp)

    def allowed_models(self) -> list[str]:
        base = [a.get("model") for a in self.baseline.get("agents", []) if a.get("model")]
        return list(self.exp.constraints.allowed_models) or sorted(set(base) | {self.exp.model})

    def validate(self, cfg: dict[str, Any]) -> list[str]:
        v = []
        agents = cfg.get("agents") or []
        if not MIN_AGENTS <= len(agents) <= MAX_AGENTS:
            v.append(f"agent count must be {MIN_AGENTS}-{MAX_AGENTS}")
        if not 1 <= int(cfg.get("rounds", 1)) <= MAX_ROUNDS:
            v.append(f"rounds must be 1-{MAX_ROUNDS}")
        if cfg.get("topology", "broadcast") not in TOPOLOGIES:
            v.append("invalid topology")
        for a in agents:
            if not isinstance(a.get("instructions"), str) or not a["instructions"].strip():
                v.append(f"agent {a.get('role')}: empty instructions")
            elif any(m not in a["instructions"] for m in self.exp.constraints.must_keep):
                v.append(f"agent {a.get('role')}: mandatory constraint removed")
            if a.get("model") and a["model"] not in self.allowed_models():
                v.append(f"agent {a.get('role')}: model not allowed")
        return v

    OPS = ("remove_agent", "duplicate_agent", "rounds", "topology", "termination", "compress_instructions", "model")

    def mutate(self, cfg: dict[str, Any], rng: random.Random) -> tuple[dict, str]:
        c = copy.deepcopy(cfg)
        ag = c["agents"]
        op = rng.choice(self.OPS)
        if op == "remove_agent" and len(ag) > MIN_AGENTS:
            del ag[rng.randrange(1, len(ag))]
        elif op == "duplicate_agent" and len(ag) < MAX_AGENTS:
            a = copy.deepcopy(rng.choice(ag))
            a["role"] = f"{a['role']}_{len(ag)}"
            ag.append(a)
        elif op == "rounds":
            c["rounds"] = max(1, min(MAX_ROUNDS, int(c.get("rounds", 1)) + rng.choice((-1, -1, 1))))
        elif op == "topology":
            c["topology"] = rng.choice(TOPOLOGIES)
        elif op == "termination":
            c["termination"] = "consensus" if c.get("termination", "fixed") == "fixed" else "fixed"
        elif op == "compress_instructions":
            a = rng.choice(ag)
            a["instructions"] = self._prompt.mutate({"system_prompt": a["instructions"]}, rng, op="compression")[0]["system_prompt"]
        elif op == "model":
            rng.choice(ag)["model"] = rng.choice(self.allowed_models())
        return c, op

    def crossover(self, a: dict, b: dict, rng: random.Random) -> dict:
        child = copy.deepcopy(a)
        for k in ("rounds", "topology", "termination"):
            if k in b and rng.random() < 0.5:
                child[k] = b[k]
        return child

    def execute(self, cfg: dict[str, Any], record: DatasetRecord, provider, ctx) -> ExecutionTrace:
        agents = cfg["agents"]
        topo = cfg.get("topology", "broadcast")
        resps, last = [], ["" for _ in agents]
        rounds_run = 0
        for _ in range(int(cfg.get("rounds", 1))):
            rounds_run += 1
            cur: list[str] = []
            for i, a in enumerate(agents):
                if topo == "chain":
                    msgs = [cur[i - 1]] if i > 0 else ([last[-1]] if last[-1] else [])
                elif topo == "star":
                    msgs = [cur[0]] if i > 0 else [m for m in last[1:] if m]
                else:
                    msgs = [m for m in cur + last[len(cur):] if m]
                prompt = record.input + ("\n\nMessages:\n" + "\n".join(msgs) if msgs else "")
                r = ctx.generate(GenerateRequest(model=a.get("model") or ctx.model, system=a["instructions"],
                                                 prompt=prompt, max_tokens=ctx.gen_params.get("max_tokens", 256)))
                resps.append(r)
                cur.append(r.text)
            last = cur
            if cfg.get("termination") == "consensus" and len({extract_label(t) for t in cur}) == 1:
                break
        votes = Counter(extract_label(t) for t in last)
        top = max(votes.values())
        answer = next(extract_label(t) for t in last if votes[extract_label(t)] == top)
        return trace_from_responses(resps, answer, steps=rounds_run * len(agents),
                                    metadata={"rounds_run": rounds_run, "agents": len(agents), "experimental": True})
