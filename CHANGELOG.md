# Changelog

All notable changes to EvoTune are documented in this file.
This project aims to follow [Semantic Versioning](https://semver.org/).

## [0.1.0-rc] - 2026-12-12

Initial release candidate of EvoTune (`__version__ = "0.1.0"`).

### Added
- **Core evolutionary optimisation engine (`evotune/core/`):**
  - Genetic Algorithm loop with tournament selection, elitism, candidate deduplication by fingerprint, deterministic seeded RNG, and early stopping.
  - Constrained mathematical fitness function balancing token and cost efficiency subject to quality retention and optional absolute quality floor.
  - Budget ledger (`BudgetLedger`) with pre-call reservation, reconciliation, category accounting (`baseline`, `generation`, `evaluation`, `mutation`, `validation`, `retry`, `judge`), and hard caps on cost, tokens, model calls, and runtime.
  - Deterministic evaluation cache (`EvalCache`) keyed by provider, model, model version, candidate config, record, generation parameters, evaluator version, scorer, and seed.
  - Strictly isolated holdout validation executed only after search completes, on baseline and selected best candidate only.
  - JSON checkpointing after every generation and experiment resume support.
  - Eight evaluation scorers: `exact_match`, `contains`, `keyword`, `classification`, `json_schema`, `rule`, `rubric`, and `llm_judge`.
- **Optimisation engines (`evotune/engines/`):**
  - `EvoPrompt` (`prompt`, P0): deterministic prompt compression, redundancy elimination, restructuring, reordering, example reduction, semantic rewrite, and line-level uniform crossover with mandatory constraint preservation (`[MANDATORY]` / `must_keep`).
  - `EvoAgent` (`agent`, P0): bounded single-agent configuration optimisation with enforced tool allowlist and deterministic side-effect-free tool stubs (`kb_lookup`, `order_status`, `calculator`).
  - `EvoModel` (`model`, P0): inference configuration optimisation (`model`, `temperature`, `top_p`, `max_tokens`, `context_length`, `quantization`, and length-based routing) using a self-adaptive Gaussian ES for continuous decoding parameters. **Not weight fine-tuning.**
  - `EvoFlow` (`flow`, P0): bounded workflow DAG optimisation with Kahn's topological sort, cycle detection, and mandatory node protection.
  - `EvoSwarm` (`swarm`, P1, **EXPERIMENTAL**): prototype multi-agent size/rounds/topology optimiser (mock-tested only).
- **Model providers (`evotune/providers/` & `evotune/runtime/registry.py`):**
  - Built-in deterministic zero-key `mock` provider (`mock-tiny`, `mock-small`, `mock-medium`, `mock-large`).
  - Local `ollama` provider tested live with `qwen2.5:0.5b` and `qwen2.5:1.5b`.
  - Experimental `llamacpp` and `openai_compat` HTTP adapters.
  - Optional paid remote `litellm` provider extra (`evotune[litellm]`), pinned to `1.113.2`, requiring explicit `allow_remote=true`, `max_cost_usd > 0`, and known pricing (tested with mocked SDK calls only; no live paid runs).
- **REST API, SQLite persistence, CLI, and Python SDK:**
  - FastAPI REST API (`evotune-api` / `python -m evotune.api`) with OpenAPI documentation at `/docs`, SQLite + SQLAlchemy + Alembic persistence, background scheduler, rate limiting, CORS restrictions, and `X-API-Key` authentication for non-local bindings.
  - CLI (`evotune run CONFIG.yaml`, `evotune engines`) and report/config exporters (`JSON`, `YAML`, `CSV`, `Markdown`).
  - Synchronous Python SDK (`evotune.EvoTune`) supporting both in-process execution and remote REST API mode, plus `examples/quickstart.py`.
- **Web dashboard (`dashboard/`):**
  - Next.js 15 / React 19 / Tailwind CSS / Recharts UI with Overview, New Experiment wizard, Experiments list, Live Experiment view, Datasets manager, Models/Providers status, Results & export view, Savings Calculator, Integrations overview, Settings, and Docs pages, plus dark mode and mobile layout.
- **P1 integrations.** Adapters and synthetic data only. Neither adapter connects to ManaEd or ManaSim production. The remote EvoTune `base_url` path is unverified. [ManaEd guide](docs/manaed_integration.md) · [ManaSim guide](docs/manasim_integration.md)
- **Benchmarks & tests:**
  - Reproducible benchmark suite (`benchmarks/run.py`, `scripts/run_benchmarks.sh`) across 7 synthetic tasks comparing baseline, deterministic compression, random search, and evolutionary search on `mock`, `ollama` (`qwen2.5:0.5b`), and `ollama-qwen2.5-1.5b` (`qwen2.5:1.5b`), documented in `benchmarks/RESULTS.md`.
  - Automated unit, integration, and Playwright E2E test suite (122 passed, 1 skipped after the T09 review, with 5 additional adapter tests after the T10 merge). The opt-in live Ollama test passed separately. Combined coverage was 94% of `evotune/`.
- **Documentation, packaging, and CI:**
  - Apache License 2.0 (`LICENSE`), `NOTICE`, `THIRD_PARTY_NOTICES.md`, `SECURITY.md`, `CONTRIBUTING.md`, `.env.example`, full `docs/` suite, and GitHub Actions workflows (`.github/workflows/ci.yml`, `.github/workflows/e2e.yml`).
  - Docker Compose configuration (`docker-compose.yml`, `docker/api.Dockerfile`, `docker/dashboard.Dockerfile`) — **untested** (Docker not installed on the build environment).

### Experimental Features and Limitations
- `EvoSwarm` is an experimental prototype tested only on the mock provider.
- Model weight/adapter evolution (`evotune.engines.evo_model.evolve_weights`) is an experimental stub raising `NotImplementedError`.
- CAMEL-AI and OASIS are experimental interface stubs.
- Docker Compose setup is written but untested on this host.

### Verified
- T09 security checks passed. [Test results](TEST_RESULTS.md)
