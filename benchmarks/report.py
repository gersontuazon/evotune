"""Summarise saved benchmark measurements."""

import json

METRICS = {
    "dev_quality": ("dev", "quality"),
    "holdout_quality": ("holdout", "quality"),
    "holdout_tokens_per_record": ("holdout", "mean_tokens_per_record"),
    "holdout_model_calls": ("holdout", "model_calls"),
    "holdout_tool_calls": ("holdout", "tool_calls"),
    "holdout_steps": ("holdout", "steps"),
    "input_tokens": ("total", "input_tokens"),
    "output_tokens": ("total", "output_tokens"),
    "model_calls": ("total", "model_calls"),
    "cost_usd": ("total", "cost_usd"),
    "search_tokens": ("optimisation", "total_tokens"),
    "search_calls": ("optimisation", "model_calls"),
    "search_candidates": ("search_candidate_evaluations",),
    "cpu_seconds": ("cpu_time_s",),
    "wall_seconds": ("wall_time_s",),
    "process_peak_rss_bytes": ("process_peak_rss_bytes",),
    "tracemalloc_peak_bytes": ("tracemalloc_peak_bytes",),
}


def _cell(summary, metric, digits):
    return _format_stats(summary[metric], digits)


def _format_stats(stats, digits):
    mean, low, high = (stats[key] for key in ("mean", "min", "max"))
    if low == high:
        return f"{mean:,.{digits}f}"
    return f"{mean:,.{digits}f} [{low:,.{digits}f}–{high:,.{digits}f}]"


def _mean(result, method, metric):
    return result["summary"][method][metric]["mean"]


def _comparison(result, reference):
    evo_quality = _mean(result, "evolution", "holdout_quality")
    ref_quality = _mean(result, reference, "holdout_quality")
    evo_tokens = _mean(result, "evolution", "holdout_tokens_per_record")
    ref_tokens = _mean(result, reference, "holdout_tokens_per_record")
    if ref_tokens:
        return f"{100 * (1 - evo_tokens / ref_tokens):+.1f}% tokens saved, {100 * (evo_quality - ref_quality):+.1f} pp quality"
    return f"{evo_tokens - ref_tokens:+.1f} tokens per record, {100 * (evo_quality - ref_quality):+.1f} pp quality"


def _qwen_comparison(results):
    runs = {
        (result["benchmark"], result["model"]): result
        for _, result in results if result["provider"] == "ollama"
    }
    models = ("qwen2.5:0.5b", "qwen2.5:1.5b")
    rows = []
    for name in ("prompt_compression", "customer_support"):
        small, large = (runs.get((name, model)) for model in models)
        if not small or not large or small["dataset"]["holdout"] != large["dataset"]["holdout"]:
            continue
        for method in ("compression", "random", "evolution"):
            cells = []
            for result in (small, large):
                baseline = _mean(result, "baseline", "holdout_quality")
                quality = _mean(result, method, "holdout_quality")
                baseline_tokens = _mean(result, "baseline", "holdout_tokens_per_record")
                tokens = _mean(result, method, "holdout_tokens_per_record")
                retention = quality / baseline if baseline else None
                quality_cell = "undefined"
                if retention is not None:
                    target = "met" if retention >= 0.95 else "missed"
                    quality_cell = f"{retention:.1%} ({target})"
                cells.append(f"{quality_cell}, {1 - tokens / baseline_tokens:+.1%}")
            rows.append("| " + " | ".join([name, method, *cells]) + " |")
    if not rows:
        return []
    return [
        "",
        "### Qwen2.5 holdout comparison",
        "",
        "Each cell reports quality retained and tokens per record saved relative to that model's "
        "baseline, with retention assessed against the 95% target. These small holdout sets "
        "contain 8–12 records, so one binary-scored record changes quality by about 8–12 percentage points "
        "(12.5 points at 8 records).",
        "",
        "| Benchmark | Method | Qwen2.5 0.5B | Qwen2.5 1.5B |",
        "|---|---|---|---|",
        *rows,
    ]


def write_report(root):
    paths = sorted((root / "results").glob("*/*.json"))
    results = [(path.relative_to(root), json.loads(path.read_text())) for path in paths]
    lines = [
        "# EvoTune benchmark results",
        "",
        "All datasets are synthetic. Mock-provider scores measure deterministic, rule-based simulated behaviour. "
        "Local Ollama scores measure real model outputs on the listed synthetic examples. "
        "Prompt evolution optimises prompts and configurations independently of weight fine-tuning.",
        "",
        "## Protocol",
        "",
        "- Each benchmark uses distinct dev and holdout JSONL files. Deterministic scorers measure "
        "label accuracy, learning-outcome keyword coverage, schema-valid exact field matches, or "
        "required response keywords and tool evidence. The selected configuration is evaluated once "
        "on holdout after every method's dev work is complete.",
        "- Every method uses the same hard model-call ceiling for a benchmark and seed. The "
        "ceiling covers the population × generation upper bound on complete dev evaluations "
        "plus one holdout evaluation, multiplied by the engine's upper bound on calls per record. "
        "The fixed baseline and compression each evaluate one configuration and leave unused "
        "budget. Random and GA use the same number of fresh challenger dev evaluations per seed. "
        "Actual calls can differ when candidates execute different numbers of nodes or agents.",
        "- Compression applies EvoPrompt's filler compression, redundancy elimination, example "
        "reduction and semantic rewrite once each per LLM prompt, with fixed RNG seed 0. "
        "It preserves mandatory lines and leaves the engine structure in place. "
        "Random draws distinct valid configurations using 1–3 mutations of the baseline "
        "and ranks them only after sampling. GA uses the stock EvoTune selection, crossover, "
        "mutation, feasibility and stopping logic. Both searches rank with EvoTune fitness "
        "and the default 95% dev quality retention floor.",
        "- By default, mock uses seeds 42, 43, 44 and Ollama uses seed 42. The mock GA uses the "
        "default population of 8 and 10-generation limit. "
        "Ollama uses population 4, 3 generations, temperature 0 and at most 64 generated "
        "tokens per call. The GA runs first in each seed to determine the random search count. "
        "Methods run serially against the same server, so model warm-up and server-side cache can affect wall time.",
        "",
        "## Measurement",
        "",
        "- Input/output tokens and calls in the table include all dev and holdout work. Search "
        "tokens/calls count challenger dev evaluations and exclude the baseline, fixed compression "
        "evaluation and holdout. Selected dev and holdout results are separate in the JSON files.",
        "- Mock tokens are whitespace estimates and mock USD costs use simulated list prices. "
        "Ollama tokens are server-reported where available. Local Ollama incurs no API charge "
        "and its adapter reports cost as unavailable. Energy and hardware cost are unmeasured.",
        "- Wall time uses a monotonic timer, CPU time is client process CPU time, and "
        "tracemalloc tracks Python allocation peaks per method. JSON also contains the cumulative "
        "client process peak RSS from getrusage. CPU time and memory exclude the separate Ollama "
        "process. The local provider returns actual inference responses, whereas mock returns "
        "rule-driven outputs without inference delays.",
        "- Cells show mean [min–max] across seeds when values vary. Identical values are shown once. "
        "The JSON contains means, minima and maxima for all metrics, plus per-run hardware, "
        "configuration, model identity and resource usage.",
        "",
        "## Results",
        "",
        "| Provider | Benchmark | Method | Dev Q | Holdout Q | Holdout tok/record | Input tok | Output tok | Calls / cap | Cost USD | Search tok | Search calls | CPU s | Wall s |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    fields = (
        ("dev_quality", 3), ("holdout_quality", 3), ("holdout_tokens_per_record", 1),
        ("input_tokens", 1), ("output_tokens", 1), ("model_calls", 1),
        ("cost_usd", 5), ("search_tokens", 1), ("search_calls", 1), ("cpu_seconds", 3), ("wall_seconds", 3),
    )
    for path, result in results:
        name = result["benchmark"] + (" (EXPERIMENTAL)" if result["experimental"] else "")
        for method, summary in result["summary"].items():
            rows = [row for row in result["runs"] if row["method"] == method]
            cells = [_cell(summary, key, digits) for key, digits in fields]
            cells[5] += f" / {rows[0]['max_model_calls']:,}"
            source = rows[0]["total"]["cost_source"]
            cells[6] = "unavailable" if source == "unavailable" else f"{cells[6]} ({source})"
            lines.append("| " + " | ".join([path.parent.name, f"[{name}]({path})", method, *cells]) + " |")

    lines += [
        "",
        "## Evolution on holdout",
        "",
        "Positive percentages indicate fewer tokens per record for evolution. "
        "Quality differences are percentage points. Savings accompanied by quality losses are tradeoffs.",
        "",
        "| Provider | Benchmark | vs baseline | vs compression | vs random |",
        "|---|---|---|---|---|",
    ]
    for path, result in results:
        cells = [path.parent.name, result["benchmark"]]
        cells += [_comparison(result, method) for method in ("baseline", "compression", "random")]
        lines.append("| " + " | ".join(cells) + " |")
    lines += _qwen_comparison(results)
    lines += [
        "",
        "## Engine efficiency on holdout",
        "",
        "These are counts per holdout split. For the swarm, each executed step is an agent turn.",
        "",
        "| Benchmark | Method | Model calls | Tool calls | Steps |",
        "|---|---|---:|---:|---:|",
    ]
    for _, result in results:
        if result["config"]["engine"] == "prompt":
            continue
        for method, summary in result["summary"].items():
            cells = [_cell(summary, key, 1) for key in ("holdout_model_calls", "holdout_tool_calls", "holdout_steps")]
            lines.append("| " + " | ".join([result["benchmark"], method, *cells]) + " |")
    extraction = [(path, result) for path, result in results if result["benchmark"] == "structured_extraction"]
    if extraction:
        lines += [
            "",
            "## Structured extraction validity on holdout",
            "",
            "| Provider | Method | Schema-valid responses / records |",
            "|---|---|---:|",
        ]
        for path, result in extraction:
            n = result["dataset"]["holdout"]["records"]
            for method in result["summary"]:
                counts = [row["holdout"]["valid_records"] for row in result["runs"] if row["method"] == method]
                stats = {"mean": sum(counts) / len(counts), "min": min(counts), "max": max(counts)}
                valid = _format_stats(stats, 1)
                lines.append(f"| {path.parent.name} | {method} | {valid} / {n} |")
    lines += ["", "## Run context", ""]
    for folder in sorted({path.parent.name for path, _ in results}):
        runs = [result for path, result in results if path.parent.name == folder]
        wall = sum(row["wall_time_s"] for result in runs for row in result["runs"])
        first = runs[0]
        hardware = first["hardware"]
        ram_bytes = hardware["ram_bytes"]
        ram = f"{ram_bytes / 1024**3:.1f} GiB RAM" if ram_bytes else "RAM unavailable"
        server = f", Ollama {first['server_version']}" if first.get("server_version") else ""
        lines.append(
            f"- {folder} ran {len(runs)} benchmarks in {wall:.2f} s summed method wall time. "
            f"Model `{first['model']}`, version `{first['model_version']}`{server}. "
            f"{hardware['cpu_model']}, {hardware['logical_cpus_available']} logical CPUs available, "
            f"{ram}, Python {hardware['python']}."
        )
    if any(result["provider"] == "mock" and result["benchmark"] == "structured_extraction" for _, result in results):
        lines += [
            "",
            "The stock mock emits a JSON object with a single answer field and cannot copy the "
            "arbitrary reference field required by the extraction schema. Its zero extraction "
            "scores reflect this provider limitation.",
        ]
    for _, result in results:
        if result["provider"] != "ollama":
            continue
        for seed in result["seeds"]:
            methods = {row["method"]: row for row in result["runs"] if row["seed"] == seed}
            baseline, evolution = methods["baseline"], methods["evolution"]
            baseline_dev, evolution_dev = baseline["dev"]["quality"], evolution["dev"]["quality"]
            if baseline["selected_config"] == evolution["selected_config"] and baseline_dev != evolution_dev:
                lines += [
                    "",
                    f"Ollama gave the same {result['benchmark']} configuration dev scores of "
                    f"{baseline_dev:.3f} in the standalone baseline and {evolution_dev:.3f} during "
                    f"evolution, with temperature 0 and seed {seed} for both evaluations.",
                ]
    lines += ["", "Reproduce from the repository root with `scripts/run_benchmarks.sh` "
              "or `scripts/run_benchmarks.sh --ollama` to add local Ollama measurements. "
              "For individual Ollama runs, pass `--model`, `--seeds` and `--benchmark` to "
              "`.venv/bin/python -m benchmarks.run --provider ollama`.", ""]
    (root / "RESULTS.md").write_text("\n".join(lines))
