# CPU Performance Guide

This guide reports **only measured numbers** from [benchmarks/RESULTS.md](../benchmarks/RESULTS.md). Any hardware tier, operating system, provider, or metric not measured in `benchmarks/RESULTS.md` is explicitly labelled **not yet benchmarked**.

---

## 1. Measured Hardware Environment

All measurements below were collected on a single CPU-only Linux machine with no GPU:

- **CPU:** Intel(R) Xeon(R) Processor, 8 logical CPUs available
- **RAM:** 15.6 GiB
- **GPU:** None
- **Python:** 3.13.5
- **Local inference runtime:** Ollama `0.40.22` (CPU libraries only)

### Target Environments Not Yet Benchmarked

Per PRD §19 (NFR-001), the reference target includes 4-core CPUs, 8 GB RAM machines, macOS, and Windows. The following environments are **not yet benchmarked**:

- 4-core CPU / 8 GB RAM machines: **not yet benchmarked**
- macOS (Intel or Apple Silicon): **not yet benchmarked**
- Windows: **not yet benchmarked**
- `llama.cpp` server (`llamacpp` provider): **not yet benchmarked**
- `openai_compat` custom server: **not yet benchmarked**
- Remote paid APIs (`litellm` provider): **not yet benchmarked**
- Multi-worker parallelism (`max_workers > 1`): **not implemented / not yet benchmarked** (v0.1.0-rc runs sequentially with `max_workers = 1`)
- Ollama server process CPU time, server RAM usage, and electricity/energy cost: **not yet benchmarked** (CPU time in the tables below measures the Python EvoTune client process only)
- Large local models (> 1.5B parameters, e.g., 3B / 7B / 8B): **not yet benchmarked**

---

## 2. Measured Local CPU Inference Performance (Ollama)

Configuration: seed `42`, population `4`, max `3` generations, `temperature = 0`, `max_tokens = 64`, synthetic datasets (`benchmarks/RESULTS.md`). Methods ran serially against the same local Ollama server (so warm-up and server-side KV/model cache can affect wall time).

### Ollama `qwen2.5:1.5b` (2 benchmarks; summed wall time across all 4 methods: `237.04 s`)

| Benchmark | Method | Dev Q | Holdout Q | Holdout tok/record | Calls / cap | Client CPU s | Wall s |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `prompt_compression` | baseline | 1.000 | 1.000 | 235.3 | 21.0 / 153 | 0.196 | 9.865 |
| `prompt_compression` | compression | 1.000 | 1.000 | 202.3 | 21.0 / 153 | 0.243 | 19.776 |
| `prompt_compression` | random | 1.000 | 1.000 | 179.3 | 105.0 / 153 | 1.118 | 87.357 |
| `prompt_compression` | evolution | 1.000 | 1.000 | 120.3 | 105.0 / 153 | 1.036 | 52.035 |
| `customer_support` | baseline | 0.833 | 0.750 | 237.9 | 20.0 / 152 | 0.170 | 4.728 |
| `customer_support` | compression | 0.833 | 0.750 | 202.9 | 20.0 / 152 | 0.219 | 4.710 |
| `customer_support` | random | 0.917 | 0.750 | 198.9 | 104.0 / 152 | 1.022 | 27.093 |
| `customer_support` | evolution | 0.917 | 0.875 | 190.9 | 104.0 / 152 | 0.970 | 31.473 |

### Ollama `qwen2.5:0.5b` (3 benchmarks; summed wall time across all 4 methods: `373.96 s`)

| Benchmark | Method | Dev Q | Holdout Q | Holdout tok/record | Calls / cap | Client CPU s | Wall s |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `customer_support` | baseline | 0.583 | 0.625 | 237.9 | 20.0 / 152 | 0.161 | 1.671 |
| `customer_support` | evolution | 0.750 | 0.375 | 168.9 | 104.0 / 152 | 0.966 | 38.377 |
| `prompt_compression` | baseline | 0.667 | 0.778 | 235.3 | 21.0 / 153 | 0.182 | 2.855 |
| `prompt_compression` | evolution | 0.667 | 0.667 | 168.3 | 105.0 / 153 | 0.981 | 15.078 |
| `structured_extraction` | baseline | 0.750 | 0.500 | 242.1 | 20.0 / 152 | 0.174 | 11.097 |
| `structured_extraction` | evolution | 0.667 | 0.500 | 242.1 | 152.0 / 152 | 1.433 | 114.434 |

*Observation:* On CPU-only inference, EvoTune's Python orchestration overhead is small (`~1.0–1.4 s` client CPU time per evolution run) compared to wall time (`15.1–114.4 s`), meaning total runtime is dominated by model inference time—especially when output token counts are higher (`structured_extraction` generated `3,144` output tokens vs. `208–210` on classification tasks).

---

## 3. Measured EvoTune Client Overhead (Mock Provider)

Mock provider measurements isolate EvoTune's own Python CPU overhead (7 benchmarks, seeds `42, 43, 44`, population `8`, max `10` generations; summed wall time across all methods: `29.88 s`):

| Benchmark | Evolution Calls / cap | Evolution Client CPU s (mean [min–max]) | Evolution Wall s (mean [min–max]) | Holdout tok/record (baseline → evolution) |
| :--- | ---: | ---: | ---: | ---: |
| `agent_efficiency` | 729.0 [681.0–753.0] / 969 | 0.675 [0.629–0.734] | 0.676 [0.629–0.734] | 225.7 → 167.7 [161.7–170.7] |
| `customer_support` | 740.0 [716.0–752.0] / 968 | 0.710 [0.650–0.748] | 0.710 [0.650–0.748] | 169.9 → 64.9 |
| `educational_simulation` | 749.0 [741.0–753.0] / 969 | 0.457 [0.401–0.523] | 0.457 [0.401–0.523] | 157.4 → 51.1 [48.4–52.4] |
| `prompt_compression` | 725.0 [681.0–753.0] / 969 | 0.413 [0.375–0.437] | 0.647 [0.527–0.881] | 166.1 → 64.1 [61.1–70.1] |
| `structured_extraction` | 296.0 / 968 | 0.284 [0.204–0.327] | 0.284 [0.204–0.327] | 192.1 → 192.1 *(mock limitation)* |
| `swarm_efficiency` *(EXP)* | 2,062.0 [1,914.0–2,286.0] / 33,915 | 1.086 [0.966–1.149] | 1.086 [0.967–1.149] | 930.3 → 269.4 [263.4–278.4] |
| `workflow_efficiency` | 593.0 [357.0–753.0] / 2,907 | 0.357 [0.234–0.435] | 0.357 [0.234–0.435] | 457.3 → 151.1 |

---

## 4. CPU-First Controls Built Into EvoTune (NFR-002)

To stay usable on CPU-only machines without overloading RAM:

- **Sequential execution by default (`max_workers = 1`):** Avoids loading multiple local models or saturating CPU threads concurrently.
- **Evaluation cache (`EvalCache`) + fingerprint deduplication:** Prevents re-evaluating identical candidate/record/parameter combinations.
- **Small initial populations & early stopping:** Start with `population_size = 4–6` and `generations = 3–5` for local CPU models (as used in the Ollama benchmarks above), with `early_stopping_patience = 3`.
- **Bounded output tokens and context length:** Set `generation_params.max_tokens` tightly (e.g., `32–64` for classification tasks) to keep CPU decode time short.
- **Incremental checkpoints & hard runtime budgets:** Set `budget.max_runtime_seconds` and `budget.max_model_calls`; checkpoints saved after every generation allow pausing and resuming long CPU runs.
- **Small quantised models:** Use Q4_K_M quantised 0.5B–1.5B models (`qwen2.5:0.5b`, `qwen2.5:1.5b`) on CPU-only machines; larger models are not yet benchmarked on EvoTune.
