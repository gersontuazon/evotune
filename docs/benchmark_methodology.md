# Benchmark Methodology

EvoTune evaluates optimisation methods using reproducible, synthetic benchmark suites under equal call budgets and isolated holdout validation. Full measured tables and per-run JSON logs live in [benchmarks/RESULTS.md](../benchmarks/RESULTS.md) and `benchmarks/results/`.

---

## 1. Synthetic Benchmark Suite

All benchmark datasets under `benchmarks/datasets/` are **100% synthetic** and split into distinct `dev.jsonl` and `holdout.jsonl` files:

| Benchmark | Engine | Evaluation Objective | Scorer |
| :--- | :--- | :--- | :--- |
| `prompt_compression` | `prompt` | Reduce prompt tokens while preserving task accuracy | Classification / label match |
| `customer_support` | `prompt` | Reduce tokens while preserving support triage accuracy | Classification |
| `structured_extraction` | `prompt` | Preserve JSON schema validity and extracted fields | `json_schema` / exact fields |
| `educational_simulation` | `prompt` | Preserve synthetic learning-outcome keyword coverage | Keyword / rubric coverage |
| `agent_efficiency` | `agent` | Reduce unnecessary tokens, tool calls, and steps | Required keywords + tool evidence |
| `workflow_efficiency` | `flow` | Reduce workflow execution steps and model calls | Task accuracy under DAG constraints |
| `swarm_efficiency` *(EXPERIMENTAL)* | `swarm` | Reduce multi-agent communication overhead | Consensus / label accuracy |

---

## 2. Compared Methods & Budget Parity

Each benchmark compares four methods using the same dataset split, scorer, seed(s), and hard model-call cap:

1. **Baseline:** Unoptimised reference configuration evaluated once on dev and once on holdout.
2. **Deterministic Compression:** Applies EvoPrompt's filler compression, redundancy elimination, example reduction, and semantic rewrite once each per prompt (fixed RNG seed `0`), preserving mandatory constraints and engine structure.
3. **Random Search:** Samples distinct valid configurations using 1–3 baseline mutations using the **same number of challenger dev evaluations** as GA for each seed, then ranks with EvoTune fitness and the 95% dev quality retention floor.
4. **Evolutionary Optimisation (GA):** Runs stock EvoTune selection, crossover, mutation, feasibility filtering, and early stopping with the 95% dev quality retention floor.

**Holdout isolation rule:** The holdout split is never read during search. After each method finishes its dev work, its single selected configuration is evaluated once on the holdout split.

---

## 3. Run Configurations

- **Mock provider (`mock-small`):** Seeds `42, 43, 44`; population `8`; max `10` generations. Tokens are whitespace estimates (`estimated`); USD costs use simulated list prices (`estimated`).
- **Local Ollama (`qwen2.5:0.5b` and `qwen2.5:1.5b`):** Seed `42`; population `4`; max `3` generations; `temperature=0`; max `64` generated tokens per call. Tokens are server-reported (`provider_reported`); API cost is `unavailable` (no API fee; electricity/hardware cost unmeasured).

---

## 4. Recorded Metrics

Every JSON result file in `benchmarks/results/` records:
- Dev and holdout quality (`Dev Q`, `Holdout Q`) and holdout tokens per record
- Total input tokens, output tokens, and model calls vs. hard cap
- Search-only tokens and model calls (excluding baseline, compression, and holdout)
- Monetary expenditure and source label (`estimated` / `unavailable` / `provider_reported`)
- Client process CPU time (`CPU s`), monotonic wall time (`Wall s`), `tracemalloc` peak, and cumulative client peak RSS (`getrusage`) — note: excludes the separate Ollama server process
- Engine-specific efficiency counts (model calls, tool calls, executed steps) and schema-valid response counts for `structured_extraction`
- Random seed(s), model ID and version/digest, EvoTune version, and hardware configuration

---

## 5. Honest Reporting of Limitations & Negative Results

Per PRD §28, EvoTune reports negative and mixed results transparently in [benchmarks/RESULTS.md](../benchmarks/RESULTS.md):

- **Mock `structured_extraction` (`0.000`):** The stock `MockProvider` emits `{"answer": "<label>"}` for JSON requests and cannot extract arbitrary input fields; its zero score reflects a mock-provider limitation, not an optimiser failure.
- **Small holdout variance on `qwen2.5:0.5b`:** On the 8–12 record synthetic holdout sets, a single binary-scored record shifts holdout quality by ~8–12.5 percentage points. On `qwen2.5:0.5b`, evolution reduced tokens (`+28.5%` on `prompt_compression`, `+29.0%` on `customer_support`) but missed the 95% holdout retention target (`85.7%` and `60.0%` retained respectively).
- **Stronger model (`qwen2.5:1.5b`):** On the larger `qwen2.5:1.5b` model (seed 42), evolution met the 95% holdout retention target on both tested benchmarks:
  - `prompt_compression`: holdout tokens/record `235.3 → 120.3` (`-48.9%`) at holdout quality `1.000 → 1.000` (`100.0%` retained).
  - `customer_support`: holdout tokens/record `237.9 → 190.9` (`-19.8%`) at holdout quality `0.750 → 0.875` (`116.7%` retained).
- **Non-determinism caveat on Ollama `structured_extraction`:** Even at `temperature=0` and `seed=42`, Ollama produced dev quality `0.750` in the standalone baseline and `0.667` during evolution.

---

## 6. Reproducing Benchmarks

Run all 7 mock benchmarks from the repository root:

```bash
./scripts/run_benchmarks.sh
```

Run mock + local Ollama benchmarks (requires a local Ollama server with `qwen2.5:0.5b` loaded):

```bash
./scripts/run_benchmarks.sh --ollama
```

Run a specific Ollama model and benchmark directly:

```bash
.venv/bin/python -m benchmarks.run --provider ollama --model qwen2.5:1.5b --seeds 42 --benchmark prompt_compression
```
