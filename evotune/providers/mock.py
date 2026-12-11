"""Deterministic mock provider: no keys, no network, reproducible.

Behaviour (rules are read from the *system prompt*):
- Rule lines like `If the message mentions "refund" or "charge", answer "billing".` are parsed;
  the first rule whose keyword occurs in the input determines the answer.
- `Otherwise answer "general".` sets the fallback; without it the mock answers "unknown".
- If the prompt mentions JSON, the output is `{"answer": "<label>"}`.
- If the prompt asks to be concise/brief, no pleasantry padding is added; otherwise a fixed
  verbose courtesy sentence is appended (more output tokens).
=> Removing a task-critical rule lowers quality; removing filler only lowers tokens.

Other knobs: temperature>0 occasionally (seeded hash) degrades the answer; max_tokens truncates;
context_length truncates the prompt from the start; models differ in rule capacity and price.
Tokens: whitespace tokenizer, labelled "estimated". Cost: 0 (labelled measured: local, free)
unless `simulated_pricing=True`, then per-1k prices labelled "estimated".
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Optional

from evotune.providers.base import (
    GenerateRequest, GenerateResponse, ModelInfo, Provider, ProviderCapabilities,
    ProviderError, ProviderTimeout, ProviderUnavailable,
)

# model id -> (max rules followed, simulated in/out price per 1k tokens, latency per token)
MOCK_MODELS: dict[str, tuple[int, float, float, float]] = {
    "mock-tiny": (2, 0.00005, 0.0001, 0.0005),
    "mock-small": (8, 0.0001, 0.0002, 0.001),
    "mock-medium": (32, 0.0005, 0.001, 0.002),
    "mock-large": (128, 0.002, 0.004, 0.004),
}
QUANTS = {"q4": 0.6, "q8": 0.8, "f16": 1.0}
PADDING = ("Thank you for contacting us, we truly appreciate your patience and we are always "
           "happy to help you with anything else you might need today.")

_RULE_RE = re.compile(r"\b(?:if|when)\b(?P<cond>.*?)\b(?:answer|label|respond with|reply with|classify as|output)\b\s*[\"'](?P<label>[^\"']+)[\"']", re.I)
_DEFAULT_RE = re.compile(r"\botherwise\b.*?[\"'](?P<label>[^\"']+)[\"']", re.I)
_QUOTED_RE = re.compile(r"[\"']([^\"']+)[\"']")


def _h(*parts: object) -> float:
    d = hashlib.sha256("\x1f".join(map(str, parts)).encode()).digest()
    return int.from_bytes(d[:8], "big") / 2**64


def parse_rules(system: str) -> tuple[list[tuple[list[str], str]], Optional[str]]:
    rules: list[tuple[list[str], str]] = []
    default = None
    for line in system.splitlines():
        m = _RULE_RE.search(line)
        if m:
            kws = [k.lower() for k in _QUOTED_RE.findall(m.group("cond"))]
            if kws:
                rules.append((kws, m.group("label")))
                continue
        d = _DEFAULT_RE.search(line)
        if d:
            default = d.group("label")
    return rules, default


class MockProvider(Provider):
    name = "mock"
    is_paid = False

    def __init__(self, simulated_pricing: bool = False, failure_rate: float = 0.0,
                 timeout_rate: float = 0.0, fail_first_n: int = 0, unavailable: bool = False,
                 seed: int = 0, **_: object):
        self.simulated_pricing = simulated_pricing
        self.failure_rate = failure_rate
        self.timeout_rate = timeout_rate
        self.fail_first_n = fail_first_n
        self.unavailable = unavailable
        self.seed = seed
        self.calls = 0

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(structured_output=True, token_reporting="estimated",
                                    cost_reporting="estimated" if self.simulated_pricing else "measured",
                                    local=True)

    def list_models(self) -> list[ModelInfo]:
        out = []
        for mid, (_cap, pin, pout, _lat) in MOCK_MODELS.items():
            out.append(ModelInfo(
                id=mid, context_length=4096,
                input_price_per_1k=pin if self.simulated_pricing else 0.0,
                output_price_per_1k=pout if self.simulated_pricing else 0.0,
                price_source="estimated" if self.simulated_pricing else "measured",
                quantizations=list(QUANTS), local=True))
        return out

    def model_version(self, model: str) -> str:
        return f"{model}@mock-v1"

    def generate(self, req: GenerateRequest) -> GenerateResponse:
        self.calls += 1
        if self.unavailable:
            raise ProviderUnavailable("mock provider configured as unavailable")
        if req.model not in MOCK_MODELS:
            raise ProviderUnavailable(f"unknown mock model {req.model!r}")
        if self.calls <= self.fail_first_n:
            raise ProviderError(f"injected failure (call {self.calls})")
        r = _h("fail", self.seed, self.calls, req.system, req.prompt)
        if r < self.timeout_rate:
            raise ProviderTimeout("injected timeout")
        if r < self.timeout_rate + self.failure_rate:
            raise ProviderError("injected failure")

        cap, pin, pout, lat = MOCK_MODELS[req.model]
        system = req.system
        if req.context_length:
            budget = max(0, req.context_length - self.count_tokens(req.prompt))
            if self.count_tokens(system) > budget:  # truncate oldest context first
                kept = []
                for line in reversed(system.splitlines()):
                    if sum(self.count_tokens(k) for k in kept) + self.count_tokens(line) > budget:
                        break
                    kept.insert(0, line)
                system = "\n".join(kept)
        rules, default = parse_rules(system)
        rules = rules[:cap]
        text_in = req.prompt.lower()
        label = None
        for kws, lab in rules:
            if any(re.search(r"\b" + re.escape(k), text_in) for k in kws):
                label = lab
                break
        if label is None:
            label = default or "unknown"
        # temperature noise: seeded, deterministic
        noise_p = min(0.9, 0.25 * req.temperature * (1.0 + (1.0 - req.top_p)))
        if req.temperature > 0 and _h("temp", req.seed, req.system, req.prompt, req.temperature, req.top_p) < noise_p:
            label = "unsure"
        low = system.lower()
        concise = re.search(r"\b(concise|brief|only the|only output|only answer|json only)\b", low)
        if "json" in low or req.response_format == "json":
            obj = {"answer": label}
            if not concise:
                obj["note"] = PADDING
            text = json.dumps(obj)
        else:
            text = label if concise else f"{label} {PADDING}"
        out_words = text.split()
        finish = "stop"
        if len(out_words) > req.max_tokens:
            out_words = out_words[: req.max_tokens]
            finish = "length"
        text = " ".join(out_words)
        in_tok = self.count_tokens(system) + self.count_tokens(req.prompt)
        out_tok = len(out_words)
        qmul = QUANTS.get(req.quantization or "f16", 1.0)
        if self.simulated_pricing:
            cost = (in_tok * pin + out_tok * pout) / 1000 * qmul
            cost_source = "estimated"
        else:
            cost, cost_source = 0.0, "measured"
        latency = round((in_tok + 3 * out_tok) * lat * qmul, 6)
        return GenerateResponse(text=text, model=req.model, input_tokens=in_tok, output_tokens=out_tok,
                                token_source="estimated", cost_usd=cost, cost_source=cost_source,
                                latency_s=latency, finish_reason=finish)
