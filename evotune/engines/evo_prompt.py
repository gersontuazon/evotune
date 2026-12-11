"""EvoPrompt (FR-001): deterministic discrete evolution of a system prompt.

Config: {"system_prompt": str, "must_keep": [str, ...]?}
Prompt is handled as a list of lines ("segments"). A line is *mandatory* (never removed or
altered) if it contains the tag "[MANDATORY]" (case-insensitive) or any `must_keep` string
(from baseline or experiment constraints). Validation rejects candidates missing any of them.
Operators: drop_line, compression, redundancy_elimination, restructuring, reordering,
example_reduction, semantic_rewrite; crossover = line-level uniform crossover.
LLM-assisted rewrite is optional and OFF by default (budget-accounted as 'mutation').
"""
from __future__ import annotations

import random
import re
from typing import Any

from evotune.core.evaluator import trace_from_responses
from evotune.core.types import DatasetRecord, ExecutionTrace
from evotune.engines.base import BaseEngine
from evotune.providers.base import GenerateRequest

MANDATORY_TAG = re.compile(r"\[mandatory\]", re.I)
FILLER = [
    (r"\bplease\b\s*", ""), (r"\bkindly\b\s*", ""), (r"\bvery\b\s*", ""), (r"\breally\b\s*", ""),
    (r"\bbasically\b\s*", ""), (r"\bactually\b\s*", ""), (r"\bjust\b\s*", ""),
    (r"\bin order to\b", "to"), (r"\bmake sure (?:that )?(?:you )?", ""), (r"\bit is (?:very )?important that you\b\s*", ""),
    (r"\bat all times\b\s*", ""), (r"\bas much as possible\b\s*", ""), (r"\bdue to the fact that\b", "because"),
    (r"\bin the event that\b", "if"), (r"\bat this point in time\b", "now"), (r"\bfor the purpose of\b", "for"),
]
REWRITES = [
    (r"\bYou are an? (?:very )?(?:helpful|friendly|polite|professional)(?:,? (?:helpful|friendly|polite|professional))* ", "You are a "),
    (r"\bassistant whose job is to\b", "assistant that will"), (r"\bin a manner that is\b", ""),
    (r"\bprovide (?:a|an) (?:response|answer) (?:to|for)\b", "answer"), (r"\bwith regard to\b", "about"),
    (r"\bthe customer's message\b", "the message"), (r"\bIn addition,?\s*", ""), (r"\bAdditionally,?\s*", ""),
    (r"\bAlways remember (?:that|to)\s*", ""), (r"\bNote that\s*", ""),
]
EXAMPLE_START = re.compile(r"^\s*(example\b|e\.g\.|input:)", re.I)


def _lines(p: str) -> list[str]:
    return [ln for ln in p.split("\n")]


def _join(lines: list[str]) -> str:
    out = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", out).strip("\n")


class PromptEngine(BaseEngine):
    name = "prompt"
    description = "EvoPrompt: deterministic prompt compression/restructuring under constraints"

    # ---------------------------------------------------------------- constraints
    def must_keep(self) -> list[str]:
        mk = list(self.exp.constraints.must_keep) + list(self.baseline.get("must_keep", []))
        mk += [ln.strip() for ln in _lines(self.baseline.get("system_prompt", "")) if MANDATORY_TAG.search(ln)]
        return [m for m in dict.fromkeys(mk) if m]

    def is_mandatory(self, line: str) -> bool:
        return bool(MANDATORY_TAG.search(line)) or any(m in line for m in self.must_keep())

    def validate(self, cfg: dict[str, Any]) -> list[str]:
        p = cfg.get("system_prompt")
        if not isinstance(p, str) or not p.strip():
            return ["system_prompt missing or empty"]
        if len(p) > 100_000:
            return ["system_prompt too long"]
        return [f"mandatory constraint removed: {m!r}" for m in self.must_keep() if m not in p]

    # ---------------------------------------------------------------- operators
    def _free(self, lines: list[str]) -> list[int]:
        return [i for i, ln in enumerate(lines) if ln.strip() and not self.is_mandatory(ln)]

    def op_drop_line(self, lines, rng):
        free = self._free(lines)
        if len(free) <= 0:
            return lines
        del lines[rng.choice(free)]
        return lines

    def op_compression(self, lines, rng):
        free = self._free(lines)
        rng.shuffle(free)
        for i in free:
            new = lines[i]
            for pat, rep in FILLER:
                new = re.sub(pat, rep, new, flags=re.I)
            new = re.sub(r"[ \t]{2,}", " ", new).strip()
            if new != lines[i].strip():
                lines[i] = new[:1].upper() + new[1:] if new else new
                return lines
        return lines

    def op_redundancy_elimination(self, lines, rng):
        seen: list[set[str]] = []
        out = []
        for ln in lines:
            words = set(re.findall(r"\w+", ln.lower()))
            dup = (words and not self.is_mandatory(ln)
                   and any(len(words & s) / max(1, len(words | s)) >= 0.8 for s in seen))
            if not dup:
                out.append(ln)
                if words:
                    seen.append(words)
        return out

    def op_restructuring(self, lines, rng):
        """Split a multi-sentence prose line into one bullet per sentence (or merge bullets)."""
        free = [i for i in self._free(lines) if len(re.findall(r"[.!?](\s|$)", lines[i])) >= 2]
        if not free:
            return lines
        i = rng.choice(free)
        parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", lines[i].strip()) if s.strip()]
        lines[i:i + 1] = [f"- {s}" for s in parts]
        return lines

    def op_reordering(self, lines, rng):
        free = self._free(lines)
        if len(free) < 2:
            return lines
        a, b = rng.sample(free, 2)
        lines[a], lines[b] = lines[b], lines[a]
        return lines

    def op_example_reduction(self, lines, rng):
        idx = [i for i, ln in enumerate(lines) if EXAMPLE_START.search(ln) and not self.is_mandatory(ln)]
        if not idx:
            return lines
        i = rng.choice(idx)
        j = i + 1  # an example block extends until a blank line or another example
        while j < len(lines) and lines[j].strip() and not EXAMPLE_START.search(lines[j]) \
                and not self.is_mandatory(lines[j]) and re.match(r"^\s*(output|answer|response):", lines[j], re.I):
            j += 1
        del lines[i:j]
        return lines

    def op_semantic_rewrite(self, lines, rng):
        free = self._free(lines)
        rng.shuffle(free)
        for i in free:
            new = lines[i]
            for pat, rep in REWRITES:
                new = re.sub(pat, rep, new, flags=re.I)
            new = re.sub(r"[ \t]{2,}", " ", new).strip()
            if new != lines[i].strip():
                lines[i] = new
                return lines
        return lines

    OPERATORS = ("drop_line", "compression", "redundancy_elimination", "restructuring", "reordering",
                 "example_reduction", "semantic_rewrite")
    WEIGHTS = (4, 3, 1, 1, 1, 1, 2)

    def mutate(self, cfg: dict[str, Any], rng: random.Random, op: str | None = None) -> tuple[dict, str]:
        new = dict(cfg)
        op = op or rng.choices(self.OPERATORS, weights=self.WEIGHTS)[0]
        lines = getattr(self, f"op_{op}")(_lines(cfg["system_prompt"]), rng)
        new["system_prompt"] = _join(lines)
        return new, op

    def crossover(self, a: dict, b: dict, rng: random.Random) -> dict:
        """Line-level uniform crossover: keep each of A's lines that B also has with p=1, take
        A-only / B-only lines with p=0.5; mandatory lines always kept; A's order preserved."""
        la, lb = _lines(a["system_prompt"]), _lines(b["system_prompt"])
        sb = set(lb)
        out = [ln for ln in la if ln in sb or self.is_mandatory(ln) or rng.random() < 0.5]
        sa = set(la)
        for ln in lb:
            if ln not in sa and (self.is_mandatory(ln) or rng.random() < 0.5):
                out.append(ln)
        child = dict(a)
        child["system_prompt"] = _join(out) or a["system_prompt"]
        return child

    # ---------------------------------------------------------------- execution
    def execute(self, cfg: dict[str, Any], record: DatasetRecord, provider, ctx) -> ExecutionTrace:
        gp = ctx.gen_params
        req = GenerateRequest(model=cfg.get("model", ctx.model), system=cfg["system_prompt"], prompt=record.input,
                              temperature=gp.get("temperature", 0.0), top_p=gp.get("top_p", 1.0),
                              max_tokens=gp.get("max_tokens", 256))
        resp = ctx.generate(req)
        return trace_from_responses([resp], resp.text, steps=1)
