"""Reports, exports and the PRD §17 savings calculator."""
from __future__ import annotations

import csv
import io
import json
import os
from typing import Any, Optional

import yaml

METRIC_FIELDS = ["generation", "population", "evaluated", "feasible", "rejected", "invalid", "dedup_hits",
                 "cache_hits", "model_calls", "best_candidate_id", "best_fitness", "best_quality",
                 "best_mean_tokens", "best_mean_cost_usd", "mean_fitness", "cumulative_tokens",
                 "cumulative_cost_usd", "cumulative_model_calls"]


def savings_calculator(monthly_requests: float, baseline_cost_per_request: float,
                       optimised_cost_per_request: float, optimisation_cost: float,
                       monthly_maintenance: float = 0.0, deployment_months: int = 12,
                       measured: bool = False) -> dict[str, Any]:
    """PRD §17. Payback is None (with a reason) when monthly net savings are zero or negative."""
    gross = monthly_requests * (baseline_cost_per_request - optimised_cost_per_request)
    net = gross - monthly_maintenance
    first_year = 12 * net - optimisation_cost
    over_deployment = deployment_months * net - optimisation_cost
    payback: Optional[float] = None
    reason = None
    if net <= 0:
        reason = "no payback: monthly net savings are zero or negative"
    elif optimisation_cost <= 0:
        payback, reason = 0.0, "no optimisation expenditure to recover"
    else:
        payback = optimisation_cost / net
    return {"monthly_gross_savings": gross, "monthly_net_savings": net, "first_year_net_savings": first_year,
            "net_savings_over_deployment": over_deployment, "payback_months": payback, "payback_note": reason,
            "basis": "measured" if measured else "hypothetical projection"}


def _fmt(x, nd=4):
    if x is None:
        return "n/a"
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)


def render_markdown(result) -> str:
    r = result if isinstance(result, dict) else result.model_dump(mode="json")
    L = [f"# EvoTune report: {r['name']}", "",
         f"- Experiment: `{r['experiment_id']}`  engine: **{r['engine']}**  status: **{r['status']}**"
         f"  stop reason: {r.get('stop_reason') or 'n/a'}",
         f"- Provider/model: {r['config']['provider']} / {r['config']['model']}  seed: {r['seed']}"]
    if r.get("error"):
        L.append(f"- Error: {r['error']}")
    for n in r.get("notes", []):
        L.append(f"- Note: {n}")
    fp = r.get("fitness_params") or {}
    if fp:
        L += ["", "## Fitness", f"F = wT(1-Ti/T0) + wC(1-Ci/C0), subject to Q >= Qmin = {_fmt(fp.get('q_min'))}",
              f"- Q0={_fmt(fp['q0'])} T0={_fmt(fp['t0'], 2)} C0={_fmt(fp['c0'], 8)}"]
        L += [f"- {n}" for n in r.get("fitness_notes", [])]
    for split in ("dev", "holdout"):
        c = (r.get("comparison") or {}).get(split)
        L += ["", f"## Baseline vs best ({split})"]
        if not c:
            L.append("Not available.")
            continue
        L += ["| metric | baseline | best |", "|---|---|---|",
              f"| quality | {_fmt(c['baseline_quality'])} | {_fmt(c['best_quality'])} |",
              f"| mean tokens/request ({c['token_source']}) | {_fmt(c['baseline_mean_tokens'], 2)} | {_fmt(c['best_mean_tokens'], 2)} |",
              f"| mean cost/request USD ({c['cost_source']}) | {_fmt(c['baseline_mean_cost_usd'], 8)} | {_fmt(c['best_mean_cost_usd'], 8)} |",
              f"| mean latency s | {_fmt(c['baseline_mean_latency_s'])} | {_fmt(c['best_mean_latency_s'])} |",
              "", f"Token reduction: {_fmt(c['token_reduction_pct'], 2)}%  cost reduction: {_fmt(c['cost_reduction_pct'], 2)}%"
              f"  quality retention: {_fmt(c['quality_retention'])}"]
    L += ["", "## Generations", "| gen | best fitness | best quality | best tokens | feasible | rejected | invalid | dedup | cache hits |",
          "|---|---|---|---|---|---|---|---|---|"]
    for g in r.get("generations", []):
        L.append(f"| {g['generation']} | {_fmt(g['best_fitness'])} | {_fmt(g['best_quality'])} | {_fmt(g['best_mean_tokens'], 2)}"
                 f" | {g['feasible']} | {g['rejected']} | {g['invalid']} | {g['dedup_hits']} | {g['cache_hits']} |")
    e = r.get("expenditure") or {}
    if e:
        L += ["", "## Optimisation expenditure (disclosed with any savings claim)", "| category | tokens | model calls | cost USD | cache hits |",
              "|---|---|---|---|---|"]
        for cat, u in e["by_category"].items():
            L.append(f"| {cat} | {u['tokens']} | {u['model_calls']} | {_fmt(u['cost_usd'], 8)} | {u['cache_hits']} |")
        t = e["total"]
        L.append(f"| **total** | {t['tokens']} | {t['model_calls']} | {_fmt(t['cost_usd'], 8)} | {t['cache_hits']} |")
    if r.get("best_export") is not None:
        L += ["", "## Optimised configuration", "```yaml", yaml.safe_dump(r["best_export"], sort_keys=False).rstrip(), "```"]
    L += ["", "_Token counts labelled `estimated` come from a whitespace tokenizer; mock-provider results are synthetic._"]
    return "\n".join(L) + "\n"


def export_config(result, fmt: str = "json") -> str:
    r = result if isinstance(result, dict) else result.model_dump(mode="json")
    payload = {"experiment_id": r["experiment_id"], "engine": r["engine"], "status": r["status"],
               "provider": r["config"]["provider"], "model": r["config"]["model"],
               "configuration": r.get("best_export"), "comparison": r.get("comparison"), "evotune_version": r.get("version")}
    if fmt == "json":
        return json.dumps(payload, indent=2)
    if fmt == "yaml":
        return yaml.safe_dump(payload, sort_keys=False)
    raise ValueError("fmt must be json or yaml")


def metrics_csv(result) -> str:
    r = result if isinstance(result, dict) else result.model_dump(mode="json")
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=METRIC_FIELDS, extrasaction="ignore")
    w.writeheader()
    for g in r.get("generations", []):
        w.writerow(g)
    return buf.getvalue()


def write_outputs(result, out_dir: str) -> dict[str, str]:
    os.makedirs(out_dir, exist_ok=True)
    files = {"report.md": render_markdown(result), "export.json": export_config(result, "json"),
             "export.yaml": export_config(result, "yaml"), "metrics.csv": metrics_csv(result),
             "result.json": result.model_dump_json(indent=2) if hasattr(result, "model_dump_json") else json.dumps(result)}
    paths = {}
    for name, content in files.items():
        p = os.path.join(out_dir, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
        paths[name] = p
    return paths
