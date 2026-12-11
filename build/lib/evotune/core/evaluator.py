"""Evaluation: execution context (budget-accounted model calls) + deterministic scorers.

Scorers: exact_match, contains (keyword), classification, json_schema (minimal subset, no deps),
rule (regex / length rules), rubric (user hook registered by name), llm_judge (optional; its
calls are accounted in the ledger under category "judge").
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from evotune import EVALUATOR_VERSION
from evotune.core.budget import BudgetError, BudgetLedger
from evotune.core.types import AggregateEval, DatasetRecord, EvalResult, ExecutionTrace
from evotune.providers.base import (
    GenerateRequest, GenerateResponse, Provider, ProviderError, ProviderUnavailable,
)
from evotune.runtime.cache import EvalCache, make_cache_key


# --------------------------------------------------------------------------- execution context
@dataclass
class ExecContext:
    """Passed to Engine.execute. All model calls MUST go through generate()."""
    provider: Provider
    ledger: BudgetLedger
    category: str = "evaluation"
    model: str = "mock-small"
    gen_params: dict[str, Any] = field(default_factory=dict)
    seed: Optional[int] = None
    max_retries: int = 1
    tool_allowlist: list[str] = field(default_factory=list)
    calls: int = 0

    def generate(self, req: GenerateRequest, category: Optional[str] = None) -> GenerateResponse:
        cat = category or self.category
        if req.seed is None:
            req.seed = self.seed
        attempt = 0
        while True:
            est_tokens = (self.provider.count_tokens(req.system) + self.provider.count_tokens(req.prompt)
                          + req.max_tokens)
            est_cost = self.provider.estimate_max_cost(req)
            res = self.ledger.reserve(cat if attempt == 0 else "retry", est_cost, est_tokens,
                                      self.provider.is_paid)
            try:
                resp = self.provider.generate(req)
            except ProviderUnavailable:
                self.ledger.release(res, count_call=False)
                raise
            except ProviderError:
                self.ledger.release(res, count_call=True)
                attempt += 1
                if attempt > self.max_retries:
                    raise
                continue
            except BaseException:
                self.ledger.release(res)
                raise
            self.ledger.reconcile(res, resp.cost_usd, resp.input_tokens + resp.output_tokens)
            self.calls += 1
            return resp


# --------------------------------------------------------------------------- scorers
@dataclass
class ScoreResult:
    score: float
    valid: bool = True
    violations: list[str] = field(default_factory=list)


Scorer = Callable[..., ScoreResult]
_RUBRICS: dict[str, Callable[[str, DatasetRecord], float]] = {}


def register_rubric(name: str, fn: Callable[[str, DatasetRecord], float]) -> None:
    """Register a user-defined rubric hook returning a score in [0, 1]."""
    _RUBRICS[name] = fn


def _norm(s: Any) -> str:
    return re.sub(r"\s+", " ", str(s)).strip().strip(".!?,;:\"'").lower()


def _try_json(text: str) -> Any:
    t = text.strip()
    m = re.search(r"[\{\[]", t)
    if not m:
        raise ValueError("no JSON found")
    return json.loads(t[m.start():])


def score_exact_match(output: str, record: DatasetRecord, params: dict, ctx=None) -> ScoreResult:
    return ScoreResult(1.0 if _norm(output) == _norm(record.expected) else 0.0)


def score_contains(output: str, record: DatasetRecord, params: dict, ctx=None) -> ScoreResult:
    exp = record.expected
    kws = exp if isinstance(exp, list) else [exp]
    kws = [k for k in kws if k is not None and str(k) != ""]
    if not kws:
        return ScoreResult(1.0)
    low = output.lower()
    return ScoreResult(sum(1 for k in kws if str(k).lower() in low) / len(kws))


def extract_label(output: str, field_name: str = "answer") -> str:
    try:
        obj = _try_json(output)
        if isinstance(obj, dict) and field_name in obj:
            return _norm(obj[field_name])
    except (ValueError, json.JSONDecodeError):
        pass
    toks = output.strip().split()
    return _norm(toks[0]) if toks else ""


def score_classification(output: str, record: DatasetRecord, params: dict, ctx=None) -> ScoreResult:
    label = extract_label(output, params.get("field", "answer"))
    return ScoreResult(1.0 if label == _norm(record.expected) else 0.0)


_JSON_TYPES = {"object": dict, "array": list, "string": str, "number": (int, float),
               "integer": int, "boolean": bool, "null": type(None)}


def validate_json_schema(value: Any, schema: dict, path: str = "$") -> list[str]:
    """Minimal JSON Schema subset: type, required, properties, enum, items, additionalProperties."""
    errs: list[str] = []
    t = schema.get("type")
    if t:
        types = t if isinstance(t, list) else [t]
        ok = any(isinstance(value, _JSON_TYPES[x]) and not (x in ("number", "integer") and isinstance(value, bool))
                 for x in types if x in _JSON_TYPES)
        if not ok:
            return [f"{path}: expected {t}"]
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path}: not in enum")
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                errs.append(f"{path}.{k}: required")
        props = schema.get("properties", {})
        for k, v in value.items():
            if k in props:
                errs += validate_json_schema(v, props[k], f"{path}.{k}")
            elif schema.get("additionalProperties") is False:
                errs.append(f"{path}.{k}: additional property")
    if isinstance(value, list) and "items" in schema:
        for i, v in enumerate(value):
            errs += validate_json_schema(v, schema["items"], f"{path}[{i}]")
    return errs


def score_json_schema(output: str, record: DatasetRecord, params: dict, ctx=None) -> ScoreResult:
    try:
        obj = _try_json(output)
    except (ValueError, json.JSONDecodeError):
        return ScoreResult(0.0, False, ["invalid_structured_output: not JSON"])
    errs = validate_json_schema(obj, params.get("schema", {}))
    if errs:
        return ScoreResult(0.0, False, ["invalid_structured_output: " + "; ".join(errs[:3])])
    if params.get("check_answer") and record.expected is not None:
        return ScoreResult(1.0 if _norm(obj.get(params.get("field", "answer"), "")) == _norm(record.expected) else 0.0)
    return ScoreResult(1.0)


def score_rule(output: str, record: DatasetRecord, params: dict, ctx=None) -> ScoreResult:
    checks: list[bool] = []
    viol: list[str] = []
    for rx in params.get("must_match", []):
        ok = re.search(rx, output, re.I) is not None
        checks.append(ok)
    for rx in params.get("must_not_match", []):
        ok = re.search(rx, output, re.I) is None
        checks.append(ok)
        if not ok and params.get("must_not_is_safety", False):
            viol.append(f"safety_rule_failed: {rx}")
    if "max_words" in params:
        checks.append(len(output.split()) <= int(params["max_words"]))
    if params.get("expected_label", False):
        checks.append(extract_label(output) == _norm(record.expected))
    score = sum(checks) / len(checks) if checks else 1.0
    return ScoreResult(score, not viol, viol)


def score_rubric(output: str, record: DatasetRecord, params: dict, ctx=None) -> ScoreResult:
    fn = _RUBRICS.get(params.get("name", ""))
    if fn is None:
        raise KeyError(f"rubric {params.get('name')!r} not registered")
    return ScoreResult(max(0.0, min(1.0, float(fn(output, record)))))


def score_llm_judge(output: str, record: DatasetRecord, params: dict, ctx: Optional[ExecContext] = None) -> ScoreResult:
    """OPTIONAL LLM-as-judge. Accounted under ledger category 'judge'. Parses first number in [0,1]."""
    if ctx is None:
        raise ValueError("llm_judge requires an execution context")
    req = GenerateRequest(
        model=params.get("model", ctx.model),
        system=params.get("system", "You are a strict grader. Reply with only a score between 0 and 1."),
        prompt=f"Task input:\n{record.input}\nExpected:\n{record.expected}\nAnswer:\n{output}\nScore:",
        max_tokens=int(params.get("max_tokens", 8)), temperature=0.0)
    resp = ctx.generate(req, category="judge")
    m = re.search(r"\d*\.?\d+", resp.text)
    return ScoreResult(max(0.0, min(1.0, float(m.group()))) if m else 0.0)


SCORERS: dict[str, Scorer] = {
    "exact_match": score_exact_match, "contains": score_contains, "keyword": score_contains,
    "classification": score_classification, "json_schema": score_json_schema,
    "rule": score_rule, "rubric": score_rubric, "llm_judge": score_llm_judge,
}


# --------------------------------------------------------------------------- evaluator
class Evaluator:
    def __init__(self, engine, provider: Provider, ledger: BudgetLedger, cache: Optional[EvalCache],
                 scorer: str = "exact_match", scorer_params: Optional[dict] = None,
                 model: str = "mock-small", gen_params: Optional[dict] = None, seed: Optional[int] = None,
                 tool_allowlist: Optional[list[str]] = None, max_retries: int = 1):
        if scorer not in SCORERS:
            raise ValueError(f"unknown scorer {scorer!r}; available: {sorted(SCORERS)}")
        self.engine = engine
        self.provider = provider
        self.ledger = ledger
        self.cache = cache
        self.scorer_name = scorer
        self.scorer = SCORERS[scorer]
        self.scorer_params = scorer_params or {}
        self.model = model
        self.gen_params = gen_params or {}
        self.seed = seed
        self.tool_allowlist = tool_allowlist or []
        self.max_retries = max_retries

    def cache_key(self, cfg: dict, record: DatasetRecord) -> str:
        model = cfg.get("model", self.model)
        return make_cache_key(
            provider=self.provider.name, model=model, model_version=self.provider.model_version(model),
            candidate_config=cfg, record=record, generation_params=self.gen_params,
            evaluator_version=f"{EVALUATOR_VERSION}:{getattr(self.engine, 'name', '?')}",
            scorer={"name": self.scorer_name, "params": self.scorer_params}, seed=self.seed)

    def evaluate_record(self, cfg: dict, record: DatasetRecord, category: str) -> EvalResult:
        key = self.cache_key(cfg, record) if self.cache is not None else None
        if key is not None:
            hit = self.cache.get(key)
            if hit is not None:
                self.ledger.record_cache_hit(category)
                return hit
        ctx = ExecContext(provider=self.provider, ledger=self.ledger, category=category,
                          model=self.model, gen_params=dict(self.gen_params), seed=self.seed,
                          max_retries=self.max_retries, tool_allowlist=list(self.tool_allowlist))
        t0 = time.process_time()
        try:
            trace: ExecutionTrace = self.engine.execute(cfg, record, self.provider, ctx)
        except BudgetError:
            raise
        except ProviderError as e:
            return EvalResult(record_id=record.id, quality=0.0, valid=False, error=f"{type(e).__name__}: {e}",
                              violations=["provider_error"], cpu_time_s=time.process_time() - t0)
        sr = self.scorer(trace.output, record, self.scorer_params, ctx=ctx)
        res = EvalResult(
            record_id=record.id, quality=sr.score, output=trace.output[:2000],
            input_tokens=trace.input_tokens, output_tokens=trace.output_tokens, token_source=trace.token_source,
            cost_usd=trace.cost_usd, cost_source=trace.cost_source, latency_s=trace.latency_s,
            cpu_time_s=time.process_time() - t0, model_calls=trace.model_calls, tool_calls=trace.tool_calls,
            steps=trace.steps, valid=sr.valid and not trace.violations,
            violations=list(trace.violations) + sr.violations)
        if key is not None:
            self.cache.put(key, res)
        return res

    def evaluate(self, cfg: dict, records: list[DatasetRecord], split: str = "dev",
                 category: str = "evaluation") -> AggregateEval:
        return AggregateEval.from_results([self.evaluate_record(cfg, r, category) for r in records], split)


def trace_from_responses(resps: list[GenerateResponse], output: str, **kw) -> ExecutionTrace:
    """Helper for engines: sum usage over several model calls."""
    from evotune.core.types import weakest_source
    return ExecutionTrace(
        output=output,
        input_tokens=sum(r.input_tokens for r in resps),
        output_tokens=sum(r.output_tokens for r in resps),
        token_source=weakest_source([r.token_source for r in resps], "estimated"),
        cost_usd=sum(r.cost_usd for r in resps),
        cost_source=weakest_source([r.cost_source for r in resps], "unavailable"),
        latency_s=kw.pop("latency_s", sum(r.latency_s for r in resps)),
        model_calls=len(resps), **kw)
