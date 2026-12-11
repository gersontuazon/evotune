"""CLI: `python -m evotune.cli run CONFIG.yaml [--out DIR]` — runs in-process (no DB)."""
from __future__ import annotations

import argparse
import os
import sys
from typing import Optional

import yaml

from evotune.core.config import ExperimentConfig
from evotune.core.dataset import load_records


def load_experiment(path: str) -> tuple[ExperimentConfig, list, Optional[list]]:
    base = os.path.dirname(os.path.abspath(path))
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    def rel(p):
        return p if os.path.isabs(p) else os.path.join(base, p)
    bf = raw.pop("baseline_file", None)
    if bf:
        with open(rel(bf), encoding="utf-8") as f:
            raw["baseline"] = yaml.safe_load(f)
    for k in ("dataset_path", "holdout_dataset_path"):
        if raw.get(k):
            raw[k] = rel(raw[k])
    cfg = ExperimentConfig(**raw)
    if not cfg.dataset_path:
        raise ValueError("config needs dataset_path for CLI runs")
    dev = load_records(cfg.dataset_path)
    hold = load_records(cfg.holdout_dataset_path) if cfg.holdout_dataset_path else None
    return cfg, dev, hold


def run(config_path: str, out_dir: Optional[str] = None, quiet: bool = False):
    from evotune.core.evolution import EvolutionRunner
    from evotune.report import write_outputs
    cfg, dev, hold = load_experiment(config_path)

    def on_gen(st):
        if not quiet:
            print(f"gen {st['generation']}: best fitness={st['best_fitness']} quality={st['best_quality']} "
                  f"tokens={st['best_mean_tokens']}", file=sys.stderr)
    result = EvolutionRunner(cfg, dev, hold, on_generation=on_gen).run()
    out_dir = out_dir or os.path.join("evotune_runs", result.experiment_id)
    paths = write_outputs(result, out_dir)
    return result, paths


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="evotune")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run an experiment from a YAML config")
    r.add_argument("config")
    r.add_argument("--out", default=None)
    r.add_argument("--quiet", action="store_true")
    sub.add_parser("engines", help="list engines")
    args = ap.parse_args(argv)
    if args.cmd == "engines":
        from evotune.engines import available_engines
        for e in available_engines():
            print(f"{e['name']:8s} {'[EXPERIMENTAL] ' if e['experimental'] else ''}{e['description']}")
        return 0
    try:
        result, paths = run(args.config, args.out, args.quiet)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    c = (result.comparison or {}).get("dev") or {}
    h = (result.comparison or {}).get("holdout") or {}
    print(f"status={result.status.value} stop={result.stop_reason}")
    if c:
        print(f"dev: quality {c['baseline_quality']:.3f} -> {c['best_quality']:.3f}; "
              f"tokens {c['baseline_mean_tokens']:.1f} -> {c['best_mean_tokens']:.1f} ({c['token_reduction_pct']}%)")
    if h:
        print(f"holdout: quality {h['baseline_quality']:.3f} -> {h['best_quality']:.3f}; "
              f"tokens {h['baseline_mean_tokens']:.1f} -> {h['best_mean_tokens']:.1f}")
    print(f"report: {paths['report.md']}")
    return 0 if result.status.value in ("completed", "stopped") else 1


if __name__ == "__main__":
    sys.exit(main())
