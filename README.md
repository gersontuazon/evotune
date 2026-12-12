<img src="docs/banner.jpg" alt="EvoTune: Evolve your prompts. Spend fewer tokens." width="100%">

# EvoTune

**CPU-first evolutionary optimisation for AI prompts, agents, inference configurations, and workflows — reducing token and operational costs while enforcing measurable quality and budget constraints.**

> **Release status:** `v0.1.0-rc1`, an early pre-release, published at [github.com/gersontuazon/evotune](https://github.com/gersontuazon/evotune).  
> **Licence:** Apache License 2.0 ([LICENSE](LICENSE), [NOTICE](NOTICE), [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

---

## What EvoTune Is — and What It Is Not

### What EvoTune Is
- A **CPU-first, local-capable optimisation toolkit** (CLI, Python SDK, FastAPI REST API, SQLite persistence, and Next.js web dashboard) that works out of the box with a deterministic zero-key `mock` provider and supports local models via Ollama (plus experimental `llama.cpp` / OpenAI-compatible HTTP adapters and an optional `litellm` remote extra).
- Four P0 optimisation engines (`EvoPrompt`, `EvoAgent`, `EvoModel` for inference configuration, `EvoFlow` for DAG workflows) plus an **experimental** P1 multi-agent prototype (`EvoSwarm`).
- Constrained search: enforces a minimum quality retention floor (default 95% of baseline), mandatory prompt/node/tool constraints, hard token/call/runtime/USD budget caps, evaluation caching, and strictly isolated holdout validation.

### What EvoTune Is Not
- **Not neural network weight fine-tuning:** `EvoModel` optimises *inference parameters and routing* (`model`, `temperature`, `top_p`, `max_tokens`, `context_length`, quantisation). Model weight/adapter evolution (`evotune.engines.evo_model.evolve_weights`) is an **experimental stub** that raises `NotImplementedError`.
- **Not a GPU-cluster Evolution Strategies trainer:** EvoTune does not reproduce full-parameter LLM weight ES (e.g., Qiu et al., 2026).
- **Not an autonomous production deployer:** Exported configurations require explicit human review and approval before production use.
- **ManaEd and ManaSim:** Adapters and synthetic data only. Neither adapter connects to ManaEd or ManaSim production. The remote EvoTune `base_url` path is unverified.

---

## Dashboard Screenshots

Captured from the running EvoTune v0.1.0-rc dashboard using synthetic data and the deterministic `mock` provider:

| Overview | Live Experiment Progress |
| :---: | :---: |
| ![EvoTune Overview](docs/screenshots/overview.png) | ![Live Experiment](docs/screenshots/live_experiment.png) |

| Results & Holdout Comparison | Business Savings Calculator |
| :---: | :---: |
| ![Results Comparison](docs/screenshots/results.png) | ![Savings Calculator](docs/screenshots/savings_calculator.png) |

See [docs/user_guide.md](docs/user_guide.md) for the full visual walkthrough (including dark mode, mobile layout, dataset management, and the experiment wizard).

---

## Quick Start (Native Python + Node.js — Tested)

Requires Python 3.11+ (tested on 3.13) and Node.js 20+ (tested on 24, for the dashboard). No GPU, no API keys, and no model downloads are required to start.

```bash
# 1. Create a virtual environment and install EvoTune
python3 -m venv .venv
.venv/bin/pip install .

# 2. Run a deterministic mock EvoPrompt experiment via CLI
.venv/bin/evotune run examples/customer_support/config.yaml --out /tmp/evotune_demo

# 3. Or run the Python SDK quickstart (writes optimized.yaml)
.venv/bin/python examples/quickstart.py

# 4. Launch both the FastAPI backend (:8000) and Next.js dashboard (:3000)
./scripts/start_dev.sh
```

Local endpoints once running:
- **Dashboard:** `http://127.0.0.1:3000`
- **REST API:** `http://127.0.0.1:8000`
- **OpenAPI / Swagger UI:** `http://127.0.0.1:8000/docs`

> **Docker Compose (`docker-compose.yml`):** Included for convenience, but **untested** (Docker is not installed on the build/test host). See [docs/installation.md](docs/installation.md) for both native and untested Docker instructions.

---

## Measured Efficiency Highlight

Full reproducible tables (including negative/mixed results on smaller models and mock limitations) are published in [benchmarks/RESULTS.md](benchmarks/RESULTS.md).

- **Real local CPU model (`ollama`, `qwen2.5:1.5b`, seed `42`, synthetic data, 8 vCPU / 15.6 GiB RAM, no GPU):**
  - `prompt_compression`: holdout tokens/record reduced from **`235.3 → 120.3` (`-48.9%`)** at holdout quality **`1.000 → 1.000` (`100.0%` retained)**.
  - `customer_support`: holdout tokens/record reduced from **`237.9 → 190.9` (`-19.8%`)** at holdout quality **`0.750 → 0.875` (`116.7%` retained)**.

- **Negative result on `qwen2.5:0.5b`:** Evolution saved about 29% of holdout tokens per record on `prompt_compression` and `customer_support`, but holdout quality fell on both. [Benchmark results](benchmarks/RESULTS.md)

---

## MVP Acceptance Criteria Status (PRD §29)

Copied verbatim from [TEST_RESULTS.md](TEST_RESULTS.md) (updated 2026-12-12 NZDT on 8 vCPU, 15 GB RAM, no GPU, Python 3.13, Node 24):

| Criterion | Status | Evidence |
|---|---|---|
| Installs on a CPU-based computer | PASS | fresh-venv `pip install .`; no GPU on box |
| Backend launches | PASS | `evotune-api`; e2e fixture |
| Dashboard launches | PASS | `npm run build && npm run start`; e2e |
| Deterministic mock experiment completes | PASS | CLI + determinism unit test |
| At least one local provider functions | PASS | Ollama 0.40.22 + qwen2.5 0.5b/1.5b, live test + benchmarks |
| Remote provider implemented and tested | PASS (mocked billing only) | LiteLLM provider, tests mock `litellm.completion`; no live paid calls (no budget approved) |
| EvoPrompt actual evolutionary optimisation | PASS | GA with selection/crossover/mutation; benchmarks vs random search |
| EvoAgent bounded config optimisation | PASS | unit tests, allowlist enforced |
| EvoModel inference config optimisation | PASS | unit tests; NOT weight fine-tuning |
| EvoFlow bounded workflow optimisation | PASS | DAG validation tests |
| Token usage recorded (actual or estimated) | PASS | labels measured/provider_reported/estimated |
| Execution costs recorded (actual or estimated) | PASS | mock = estimated (simulated), local = unavailable |
| Quality constraints enforced | PASS | fitness/feasibility tests |
| Budget limits enforced | PASS | budget ledger + API tests |
| Progress appears on dashboard | PASS | e2e journey (live view polling) |
| Experiments persist across restarts | PASS | integration + e2e restart test |
| Optimised configs exported | PASS | JSON/YAML/CSV/MD exports, e2e download |
| Holdout validation implemented | PASS | holdout only after search; isolation test |
| Baseline comparisons reproducible | PASS | same seed => identical result test; benchmark script |
| ≥1 benchmark shows measured efficiency gain | PASS | real Ollama qwen2.5:1.5b prompt_compression: holdout tokens/record 235.3 -> 120.3 (-48.9%) at holdout quality 1.000 -> 1.000 (seed 42, synthetic data) |
| Python SDK executable | PASS | quickstart + test |
| API documentation available | PASS | OpenAPI at /docs |
| Security checks pass | PASS | bandit 1.9.4: 0 medium/high (11 low, untriaged); pip-audit 2.10.1: no known vulns; npm audit: 0 vulns (next 15.5.29); see docs/security_assessment.md |
| Dependency licences documented | PASS | research/dependency_audit.md, THIRD_PARTY_NOTICES.md |
| Installation documentation complete | PASS (native); Docker untested | docs/installation.md, docs/quickstart.md |
| Automated tests pass | PASS (re-run after merges) | |

### Component Status Labels
- **EvoSwarm:** Experimental prototype (mock-tested only).
- **Model weight evolution:** Experimental stub — not implemented (`evolve_weights` raises `NotImplementedError`).
- **CAMEL-AI / OASIS (experimental):** Interface stubs.
- **llama.cpp / OpenAI-compatible providers:** Experimental HTTP adapters (unit-tested with mock transports; not yet live-benchmarked).
- **Docker Compose:** Written, **untested** (Docker not installed on the build box).

---

## Documentation Index

- **Getting Started:** [Installation Guide](docs/installation.md) · [Quick Start](docs/quickstart.md) · [User Guide](docs/user_guide.md) · [Troubleshooting](docs/troubleshooting.md)
- **Technical Reference:** [Architecture Overview](docs/architecture.md) · [Authoritative Contracts](ARCHITECTURE.md) · [REST API Reference](docs/api_reference.md) · [Python SDK Reference](docs/sdk_reference.md) · [Developer Guide](docs/developer_guide.md)
- **Providers & Science:** [Model Providers](docs/providers.md) · [Evolutionary Algorithms](docs/algorithms.md) · [Benchmark Methodology](docs/benchmark_methodology.md) · [Benchmark Results](benchmarks/RESULTS.md) · [CPU Performance](docs/cpu_performance.md)
- **Integrations (Adapters Only):** [ManaEd Integration](docs/manaed_integration.md) · [ManaSim Integration](docs/manasim_integration.md)
- **Governance & Release:** [Licence Guide](docs/licence.md) · [Known Limitations](docs/known_limitations.md) · [Release Notes](docs/release_notes.md) · [Roadmap](docs/roadmap.md) · [Changelog](CHANGELOG.md) · [Security Policy](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Publishing Guide](docs/PUBLISHING.md)
