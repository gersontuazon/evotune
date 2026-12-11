"""EvoAgent (FR-002): bounded evolution of a single agent configuration.

Config keys: system_prompt, model, max_output_tokens, context_utilisation (0.1-1.0), tools [list],
tool_call_limit, memory_policy (none|last_k|all), memory_k, retry_limit, reasoning_budget,
temperature, max_steps.
Security: tools are drawn ONLY from (baseline tools ∩ experiment allowlist). Mutations can drop
or restore baseline tools but never grant new ones; validation rejects anything else.
Tools are deterministic stubs (engines/tools.py): no shell, no file I/O, no network.
"""
from __future__ import annotations

import copy
import random
from typing import Any

from evotune.core.evaluator import trace_from_responses
from evotune.core.types import DatasetRecord, ExecutionTrace
from evotune.engines.base import BaseEngine
from evotune.engines.evo_prompt import PromptEngine
from evotune.engines.tools import TOOLS, run_tool
from evotune.providers.base import GenerateRequest

DEFAULTS = {"max_output_tokens": 256, "context_utilisation": 1.0, "tools": [], "tool_call_limit": 1,
            "memory_policy": "none", "memory_k": 2, "retry_limit": 1, "reasoning_budget": 0,
            "temperature": 0.0, "max_steps": 3}
MEMORY = ("none", "last_k", "all")
TOKENS_LADDER = [8, 16, 32, 64, 128, 256, 512, 1024]


class AgentEngine(BaseEngine):
    name = "agent"
    description = "EvoAgent: bounded single-agent configuration optimisation (tool allowlist enforced)"

    def __init__(self, exp=None):
        super().__init__(exp)
        self._prompt = PromptEngine(exp)

    def bind(self, exp):
        super().bind(exp)
        self._prompt.bind(exp)

    def validate_baseline(self, baseline):
        self.baseline = copy.deepcopy(baseline)
        self._prompt.baseline = {"system_prompt": baseline.get("system_prompt", ""),
                                 "must_keep": baseline.get("must_keep", [])}
        errs = []
        al = self.exp.constraints.tool_allowlist
        for t in baseline.get("tools", []):
            if t not in TOOLS:
                errs.append(f"unknown tool {t!r}")
            elif al and t not in al:
                errs.append(f"baseline tool {t!r} not on allowlist")
        return errs + self.validate(baseline)

    def allowed_tools(self) -> list[str]:
        base = [t for t in self.baseline.get("tools", []) if t in TOOLS]
        al = self.exp.constraints.tool_allowlist
        return [t for t in base if (not al or t in al)]

    def allowed_models(self) -> list[str]:
        return list(self.exp.constraints.allowed_models) or [self.baseline.get("model", self.exp.model)]

    def _c(self, cfg, k):
        return cfg.get(k, DEFAULTS.get(k))

    def validate(self, cfg: dict[str, Any]) -> list[str]:
        v = list(self._prompt.validate(cfg))
        allowed = self.allowed_tools()
        for t in cfg.get("tools", []):
            if t not in allowed:
                v.append(f"unauthorised tool: {t!r}")
        if "model" in cfg and cfg["model"] not in self.allowed_models():
            v.append(f"model not allowed: {cfg.get('model')!r}")
        if not 1 <= int(self._c(cfg, "max_output_tokens")) <= 32768:
            v.append("max_output_tokens out of range")
        if not 0.05 <= float(self._c(cfg, "context_utilisation")) <= 1.0:
            v.append("context_utilisation out of range")
        if self._c(cfg, "memory_policy") not in MEMORY:
            v.append("invalid memory_policy")
        if not 0 <= int(self._c(cfg, "tool_call_limit")) <= 10:
            v.append("tool_call_limit out of range")
        if not 0 <= int(self._c(cfg, "retry_limit")) <= 5:
            v.append("retry_limit out of range")
        if not 0.0 <= float(self._c(cfg, "temperature")) <= 2.0:
            v.append("temperature out of range")
        return v

    OPS = ("prompt", "drop_tool", "restore_tool", "model", "max_output_tokens", "context_utilisation",
           "tool_call_limit", "memory", "retry_limit", "reasoning_budget", "temperature")

    def mutate(self, cfg: dict[str, Any], rng: random.Random) -> tuple[dict, str]:
        c = copy.deepcopy(cfg)
        op = rng.choice(self.OPS)
        if op == "prompt":
            c, sub = self._prompt.mutate(c, rng)
            op = f"prompt.{sub}"
        elif op == "drop_tool" and c.get("tools"):
            target = rng.choice(c["tools"])  # pick once: drop exactly one tool
            c["tools"] = [t for t in c["tools"] if t != target]
        elif op == "restore_tool":
            missing = [t for t in self.allowed_tools() if t not in c.get("tools", [])]
            if missing:
                c["tools"] = sorted(set(c.get("tools", [])) | {rng.choice(missing)})
        elif op == "model":
            c["model"] = rng.choice(self.allowed_models())
        elif op == "max_output_tokens":
            cur = int(self._c(c, "max_output_tokens"))
            i = min(range(len(TOKENS_LADDER)), key=lambda j: abs(TOKENS_LADDER[j] - cur))
            c["max_output_tokens"] = TOKENS_LADDER[max(0, min(len(TOKENS_LADDER) - 1, i + rng.choice((-1, -1, 1))))]
        elif op == "context_utilisation":
            c["context_utilisation"] = round(min(1.0, max(0.1, float(self._c(c, "context_utilisation")) + rng.choice((-0.1, 0.1)))), 2)
        elif op == "tool_call_limit":
            c["tool_call_limit"] = max(0, min(5, int(self._c(c, "tool_call_limit")) + rng.choice((-1, 1))))
        elif op == "memory":
            c["memory_policy"] = rng.choice(MEMORY)
            c["memory_k"] = max(1, min(5, int(self._c(c, "memory_k")) + rng.choice((-1, 1))))
        elif op == "retry_limit":
            c["retry_limit"] = max(0, min(3, int(self._c(c, "retry_limit")) + rng.choice((-1, 1))))
        elif op == "reasoning_budget":
            c["reasoning_budget"] = int(self._c(c, "reasoning_budget")) // 2 if rng.random() < 0.7 else 0
        elif op == "temperature":
            c["temperature"] = round(min(1.5, max(0.0, float(self._c(c, "temperature")) + rng.choice((-0.1, 0.1)))), 2)
        return c, op

    def execute(self, cfg: dict[str, Any], record: DatasetRecord, provider, ctx) -> ExecutionTrace:
        tools = [t for t in cfg.get("tools", []) if t in self.allowed_tools()]
        system = cfg["system_prompt"]
        if tools:
            system += "\nAvailable tools:\n" + "\n".join(f"- {t}: {TOOLS[t][1]}" for t in tools)
        rb = int(self._c(cfg, "reasoning_budget"))
        if rb > 0:
            system += f"\nThink step by step before answering, using up to {rb} reasoning tokens."
        hist = list(record.metadata.get("history", []))
        pol = self._c(cfg, "memory_policy")
        mem = [] if pol == "none" else (hist[-int(self._c(cfg, 'memory_k')):] if pol == "last_k" else hist)
        prompt = ("Conversation history:\n" + "\n".join(mem) + "\n\n" if mem else "") + record.input
        steps, tool_calls, tool_out = 1, 0, []
        need = record.metadata.get("tool")
        limit = min(int(self._c(cfg, "tool_call_limit")), int(self._c(cfg, "max_steps")) - 1)
        if need and need in tools and limit > 0:
            tool_out.append(run_tool(need, record.input, tools))
            tool_calls += 1
            steps += 1
        ctx.max_retries = int(self._c(cfg, "retry_limit"))
        req = GenerateRequest(model=cfg.get("model", ctx.model), system=system, prompt=prompt,
                              temperature=float(self._c(cfg, "temperature")),
                              max_tokens=int(self._c(cfg, "max_output_tokens")),
                              context_length=int(4096 * float(self._c(cfg, "context_utilisation"))))
        resp = ctx.generate(req)
        out = resp.text + ("\n" + "\n".join(tool_out) if tool_out else "")
        return trace_from_responses([resp], out, steps=steps, tool_calls=tool_calls)
