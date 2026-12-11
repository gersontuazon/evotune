"""Run synthetic benchmarks with the EvoTune engines and local providers."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import platform
import random
import re
import resource
import sys
import time
import tracemalloc
from datetime import datetime, timezone
from pathlib import Path

# Also allow `python benchmarks/run.py` from an unpackaged checkout.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks.report import METRICS, write_report
from evotune import __version__
from evotune.core.config import ExperimentConfig
from evotune.core.dataset import load_records
from evotune.core.evaluator import SCORERS, ScoreResult, validate_json_schema
from evotune.core.evolution import EvolutionRunner
from evotune.core.fitness import FitnessParams, compute_fitness
from evotune.core.selection import rank
from evotune.core.types import Candidate, fingerprint, weakest_source
from evotune.engines.evo_prompt import PromptEngine
from evotune.engines.evo_swarm import MAX_AGENTS, MAX_ROUNDS
from evotune.runtime.registry import get_provider

ROOT = Path(__file__).resolve().parent
BENCHMARKS = tuple(sorted(path.stem for path in (ROOT / "configs").glob("*.json")))
OLLAMA_BENCHMARKS = ("prompt_compression", "customer_support", "structured_extraction")
OLLAMA_URL = "http://127.0.0.1:11434"
OLLAMA_MODEL = "qwen2.5:0.5b"
MOCK_MODEL = "mock-small"
MOCK_SEEDS = (42, 43, 44)
METHODS = ("baseline", "compression", "random", "evolution")
COMPRESSION_OPERATORS = ("compression", "redundancy_elimination", "example_reduction", "semantic_rewrite")


def field_match(output, record, params, ctx=None):
    """Require a valid JSON object, then score the fraction of fields matched exactly."""
    try:
        parsed = json.loads(output)
    except ValueError:
        return ScoreResult(0.0, False, ["invalid_structured_output: not a JSON document"])
    violations = validate_json_schema(parsed, params["schema"])
    if violations:
        return ScoreResult(0.0, False, violations)
    expected = record.expected
    return ScoreResult(sum(parsed.get(key) == value for key, value in expected.items()) / len(expected))


def compress_baseline(config):
    """Apply each shortening operator once per prompt, with a fixed operator RNG."""
    result = copy.deepcopy(config.baseline)
    rng = random.Random(0)

    def compress(prompt):
        engine = PromptEngine(config)
        candidate = {"system_prompt": prompt, "must_keep": result.get("must_keep", [])}
        if errors := engine.validate_baseline(candidate):
            raise ValueError(f"Compression baseline failed validation: {errors}")
        for op in COMPRESSION_OPERATORS:
            candidate, _ = engine.mutate(candidate, rng, op=op)
        return candidate["system_prompt"]

    if config.engine == "flow":
        for node in result["nodes"]:
            if node["type"] == "llm":
                node["prompt"] = compress(node["prompt"])
    elif config.engine == "swarm":
        for agent in result["agents"]:
            agent["instructions"] = compress(agent["instructions"])
    else:
        result["system_prompt"] = compress(result["system_prompt"])
    return result


def random_candidates(runner, count):
    """Draw distinct valid mutations of the baseline without using their scores."""
    baseline = runner.cfg.baseline
    seen = {fingerprint(baseline)}
    evaluated = []
    for _ in range(count * 100):
        candidate = copy.deepcopy(baseline)
        ops = []
        for _ in range(runner.rng.randint(1, 3)):
            candidate, op = runner.engine.mutate(candidate, runner.rng)
            ops.append(op)
        key = fingerprint(candidate)
        if key in seen or runner.engine.validate(candidate):
            continue
        seen.add(key)
        evaluated.append((candidate, "+".join(ops)))
        if len(evaluated) == count:
            return evaluated
    if count:
        raise RuntimeError(f"Random search drew only {len(evaluated)} of {count} distinct valid candidates")
    return evaluated


def evaluate(runner, candidate, dataset, split, category):
    if errors := runner.engine.validate(candidate):
        raise ValueError(f"{category} candidate failed validation: {errors}")
    return checked(runner.evaluator.evaluate(candidate, dataset, split, category))


def checked(aggregate):
    if aggregate.errors:
        errors = sorted({record.error for record in aggregate.records if record.error})
        raise RuntimeError(f"Provider errors on {aggregate.split}: {errors}")
    return aggregate


def fitness_params(config, baseline):
    return FitnessParams(
        q0=baseline.quality, t0=baseline.mean_tokens, c0=baseline.mean_cost_usd,
        cost_available=baseline.cost_source != "unavailable",
        w_tokens=config.objectives.token_efficiency, w_cost=config.objectives.cost_efficiency,
        min_quality_retention=config.constraints.minimum_quality_retention,
        min_quality_absolute=config.constraints.minimum_quality_absolute,
    )


def scored_candidate(candidate_id, config, operator, score, params):
    cost = None if score.cost_source == "unavailable" else score.mean_cost_usd
    fitness = compute_fitness(params, score.quality, score.mean_tokens, cost, score.valid, score.violations)
    return Candidate(id=candidate_id, config=config, operator=operator, dev=score,
                     feasible=fitness.feasible, fitness=fitness.fitness)


def usage(aggregates):
    return {
        "input_tokens": sum(agg.input_tokens for agg in aggregates),
        "output_tokens": sum(agg.output_tokens for agg in aggregates),
        "total_tokens": sum(agg.total_tokens for agg in aggregates),
        "model_calls": sum(agg.model_calls for agg in aggregates),
        "tool_calls": sum(agg.tool_calls for agg in aggregates),
        "steps": sum(agg.steps for agg in aggregates),
        "cost_usd": sum(agg.total_cost_usd for agg in aggregates),
        "cost_source": weakest_source([agg.cost_source for agg in aggregates], "measured"),
        "token_source": weakest_source([agg.token_source for agg in aggregates], "measured"),
    }


def split_metrics(aggregate):
    return usage([aggregate]) | {
        "quality": aggregate.quality,
        "mean_tokens_per_record": aggregate.mean_tokens,
        "records": aggregate.n_records,
        "valid_records": sum(record.valid for record in aggregate.records),
        "violations": aggregate.violations,
    }


def run_method(config, dev, holdout, provider, method, search_count=0):
    tracemalloc.start()
    wall_start, cpu_start = time.perf_counter(), time.process_time()
    try:
        result = evaluate_method(config, dev, holdout, provider, method, search_count)
        result["cpu_time_s"] = time.process_time() - cpu_start
        result["wall_time_s"] = time.perf_counter() - wall_start
        result["tracemalloc_peak_bytes"] = tracemalloc.get_traced_memory()[1]
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        result["process_peak_rss_bytes"] = rss if platform.system() == "Darwin" else rss * 1024
        return result
    finally:
        tracemalloc.stop()


def evaluate_method(config, dev, holdout, provider, method, search_count):
    # Score one final configuration per method on holdout, with the same ledger as search.
    runner = EvolutionRunner(config, dev, [], provider=provider, max_retries=0)
    search = []
    search_candidates = []
    stop_reason = None
    generations = None
    if method == "evolution":
        result = runner.run()
        if result.status.value != "completed":
            raise RuntimeError(f"Evolution {result.status.value}: {result.error or result.stop_reason}")
        baseline_dev = checked(result.baseline.dev)
        selected, dev_score = result.best.config, result.best.dev
        search_candidates = [
            candidate for candidate in runner.pop.archive.values()
            if candidate.dev is not None and not candidate.is_baseline and "(dedup)" not in candidate.operator
        ]
        search = [checked(candidate.dev) for candidate in search_candidates]
        stop_reason = result.stop_reason
        generations = len(result.generations)
    else:
        if errors := runner.validate_inputs():
            raise ValueError(errors)
        selected = compress_baseline(config) if method == "compression" else config.baseline
        baseline_dev = dev_score = evaluate(runner, selected, dev, "dev", "baseline")
        if method == "random":
            params = fitness_params(config, baseline_dev)
            initial = scored_candidate("c00001", selected, "baseline", baseline_dev, params)
            for index, (candidate, op) in enumerate(random_candidates(runner, search_count), 2):
                score = evaluate(runner, candidate, dev, "dev", "evaluation")
                search_candidates.append(scored_candidate(f"c{index:05}", candidate, op, score, params))
                search.append(score)
            best = rank([initial, *search_candidates])[0]
            if not best.feasible:
                best = initial
            selected, dev_score = best.config, best.dev

    holdout_score = evaluate(runner, selected, holdout, "holdout", "validation")
    total = usage([baseline_dev, *search, holdout_score])
    if (total["model_calls"], total["total_tokens"]) != (runner.ledger.calls_used, runner.ledger.tokens_used):
        raise RuntimeError("Measured usage differs from the EvoTune budget ledger")
    return {
        "method": method,
        "seed": config.seed,
        "provider": config.provider,
        "model": config.model,
        "max_model_calls": config.budget.max_model_calls,
        "search_candidate_evaluations": len(search),
        "search_stop_reason": stop_reason,
        "generations_completed": generations,
        "selected_config": runner.engine.export(selected),
        "dev": split_metrics(dev_score),
        "holdout": split_metrics(holdout_score),
        "total": total,
        "optimisation": usage(search),
        "search_candidates": [
            {"fingerprint": candidate.fingerprint, "operator": candidate.operator,
             "quality": candidate.dev.quality, "tokens": candidate.dev.total_tokens,
             "model_calls": candidate.dev.model_calls, "feasible": candidate.feasible}
            for candidate in search_candidates
        ],
    }


def provider_setup(name, model=OLLAMA_MODEL):
    if name == "mock":
        options = {"simulated_pricing": True}
        provider = get_provider(name, **options)
        return provider, MOCK_MODEL, options, {"model_version": provider.model_version(MOCK_MODEL)}
    if name != "ollama":
        raise ValueError(f"Unsupported benchmark provider {name!r}")

    import httpx

    options = {"base_url": OLLAMA_URL}
    provider = get_provider(name, **options)
    with httpx.Client(base_url=OLLAMA_URL, trust_env=False, timeout=10.0) as client:
        tags = client.get("/api/tags").raise_for_status().json()["models"]
        versions = [tag for tag in tags if tag.get("model", tag.get("name")) == model]
        if not versions:
            raise RuntimeError(f"The local Ollama server does not have {model}")
        show_response = client.post("/api/show", json={"model": model})
        show = show_response.json() if show_response.is_success else {}
        version_response = client.get("/api/version")
        server_version = version_response.json().get("version") if version_response.is_success else None
    digest = show.get("digest") or versions[0].get("digest")
    return provider, model, options, {
        "model_version": digest or provider.model_version(model),
        "digest_source": "/api/show" if show.get("digest") else "/api/tags" if digest else None,
        "details": show.get("details") or versions[0].get("details"),
        "server_version": server_version,
    }


def hardware():
    def proc_fields(path):
        file = Path(path)
        return dict(tuple(part.strip() for part in line.split(":", 1))
                    for line in file.read_text().splitlines() if ":" in line) if file.is_file() else {}

    cpu = proc_fields("/proc/cpuinfo")
    ram = proc_fields("/proc/meminfo").get("MemTotal", "").split()
    return {
        "cpu_model": cpu.get("model name") or platform.processor() or None,
        "cores_per_socket": int(cpu["cpu cores"]) if "cpu cores" in cpu else None,
        "logical_cpus_visible": os.cpu_count(),
        "logical_cpus_available": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count(),
        "ram_bytes": int(ram[0]) * 1024 if ram else None,
        "platform": platform.platform(),
        "python": platform.python_version(),
    }


def per_record_call_bound(config):
    # Bound stock GA and random mutations, including when too few feasible elites survive.
    if config.engine == "swarm":
        return MAX_AGENTS * MAX_ROUNDS
    if config.engine == "flow":
        return sum(node["type"] == "llm" for node in config.baseline["nodes"])
    return 1


def run_benchmark(name, provider_name, *, seeds=None, record_limit=None, tiny=False, setup=None):
    SCORERS["benchmark_field_match"] = field_match
    config_path = ROOT / "configs" / f"{name}.json"
    payload = json.loads(config_path.read_text())
    dataset_dir = ROOT / "datasets" / name
    paths = {split: dataset_dir / f"{split}.jsonl" for split in ("dev", "holdout")}
    dev, holdout = (load_records(str(paths[split]))[:record_limit] for split in paths)
    provider, model, options, identity = setup or provider_setup(provider_name)
    if seeds is None:
        seeds = MOCK_SEEDS if provider_name == "mock" else (42,)
    profile = {"population_size": 3, "generations": 2, "elite_count": 1} if tiny else {}
    if provider_name == "ollama":
        profile = {"population_size": 4, "generations": 3}
    config = ExperimentConfig(**payload, **profile, provider=provider_name, model=model,
                              provider_options=options,
                              generation_params={"temperature": 0, "max_tokens": 64})
    max_calls = per_record_call_bound(config) * (config.population_size * config.generations * len(dev) + len(holdout))
    config.budget.max_model_calls = max_calls
    config.budget.max_runtime_seconds = 180 if provider_name == "ollama" else None

    rows = []
    for seed in seeds:
        config.seed = seed
        # Match random to the number of fresh GA dev evaluations, excluding baseline and dedup hits.
        evolution = run_method(config, dev, holdout, provider, "evolution")
        for method in METHODS:
            row = evolution if method == "evolution" else run_method(
                config, dev, holdout, provider, method, evolution["search_candidate_evaluations"])
            rows.append(row | identity)

    summary = {}
    for method in METHODS:
        runs = [row for row in rows if row["method"] == method]
        summary[method] = {}
        for metric, path in METRICS.items():
            values = [row[path[0]][path[1]] if len(path) == 2 else row[path[0]] for row in runs]
            summary[method][metric] = {"mean": sum(values) / len(values), "min": min(values), "max": max(values)}

    experiment_config = config.to_payload()
    experiment_config.pop("seed")
    return {
        "benchmark": name,
        "synthetic": True,
        "experimental": config.engine == "swarm",
        "provider": provider_name,
        "model": model,
        **identity,
        "hardware": hardware(),
        "evotune_version": __version__,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "seeds": list(seeds),
        "config": experiment_config,
        "dataset": {split: {"records": len(records), "sha256": hashlib.sha256(paths[split].read_bytes()).hexdigest()}
                    for split, records in (("dev", dev), ("holdout", holdout))},
        "summary": summary,
        "runs": rows,
    }


def parse_seeds(value):
    try:
        return tuple(int(seed) for seed in value.split(","))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected a comma-separated list of integers") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("mock", "ollama"), default="mock")
    parser.add_argument("--benchmark", choices=BENCHMARKS, action="append")
    parser.add_argument("--model", help=f"Ollama model (default: {OLLAMA_MODEL})")
    parser.add_argument("--seeds", type=parse_seeds, help="Comma-separated integers")
    args = parser.parse_args()
    if args.model is not None and args.provider != "ollama":
        parser.error("--model requires --provider ollama")
    names = args.benchmark or (BENCHMARKS if args.provider == "mock" else OLLAMA_BENCHMARKS)
    if args.provider == "ollama" and any(name not in OLLAMA_BENCHMARKS for name in names):
        parser.error("the Ollama profile supports the three prompt benchmarks listed in OLLAMA_BENCHMARKS")

    setup = provider_setup(args.provider, args.model or OLLAMA_MODEL)
    result_folder = args.provider
    if args.provider == "ollama":
        model_slug = re.sub(r"[^A-Za-z0-9._-]+", "-", setup[1])
        result_folder = f"ollama-{model_slug}"
    directory = ROOT / "results" / result_folder
    directory.mkdir(parents=True, exist_ok=True)
    for name in names:
        print(f"Running {result_folder}/{name}", flush=True)
        result = run_benchmark(name, args.provider, seeds=args.seeds, setup=setup)
        path = directory / f"{name}.json"
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
        temporary.replace(path)
        write_report(ROOT)
        wall = sum(row["wall_time_s"] for row in result["runs"])
        print(f"Wrote {path.relative_to(ROOT)} ({wall:.2f} s across methods)", flush=True)


if __name__ == "__main__":
    main()
