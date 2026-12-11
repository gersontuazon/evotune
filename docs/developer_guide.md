# Developer Guide

This guide covers local development, testing, repository structure, and extension points in EvoTune.

---

## Repository Layout

```text
evotune/
├── evotune/
│   ├── __init__.py          # __version__, EVALUATOR_VERSION, lazy EvoTune export
│   ├── cli.py               # `evotune` CLI (in-process runs, no DB)
│   ├── report.py            # Markdown report, JSON/YAML export, CSV metrics, savings calculator
│   ├── core/                # Config, types, fitness, budget ledger, evaluator, GA loop, states
│   ├── engines/             # BaseEngine + prompt, agent, model, flow, swarm (experimental), tools
│   ├── providers/           # Provider ABC + mock, ollama, llamacpp, openai_compat, litellm, pricing
│   ├── runtime/             # EvalCache, CheckpointStore, lazy provider registry, DB scheduler
│   ├── storage/             # SQLAlchemy models, Alembic migrations, progress persistence
│   ├── api/                 # FastAPI app (`evotune-api`), routes, schemas, security middleware
│   └── sdk/                 # Synchronous `EvoTune` & `Experiment` client
├── dashboard/               # Next.js 15 + React 19 + Tailwind + Recharts web UI
├── benchmarks/              # Reproducible benchmark runner, synthetic datasets, RESULTS.md
├── examples/                # quickstart.py and synthetic customer_support configs/datasets
├── research/                # Literature review, algorithm selection, dependency audit
├── scripts/                 # start_dev.sh, run_benchmarks.sh, capture_screenshots.py
├── tests/                   # unit/, integration/, e2e/
└── docs/                    # User, developer, API, SDK, provider, and publishing docs
```

See [ARCHITECTURE.md](../ARCHITECTURE.md) for full internal contracts and database table schemas.

---

## Development Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
npm --prefix dashboard ci
```

To run backend + dashboard together in development mode:

```bash
./scripts/start_dev.sh
```

---

## Running Tests

All unit, integration, and E2E tests run offline using the deterministic `mock` provider or mocked HTTP transports — no API keys or paid calls are needed.

```bash
# Unit tests only
.venv/bin/pytest tests/unit

# Integration tests (API, SQLite persistence, SDK, mocked providers)
.venv/bin/pytest tests/integration

# Unit + integration with coverage report (PRD §28.1 target: >= 80%; current: 94%)
.venv/bin/pytest tests/unit tests/integration --cov=evotune --cov-report=term-missing

# Full test suite including Playwright E2E (requires Playwright Chromium installed)
.venv/bin/pytest tests

# Opt-in live Ollama integration test (requires local Ollama serving qwen2.5:0.5b)
EVOTUNE_OLLAMA_LIVE=1 .venv/bin/pytest tests/integration/test_ollama_live.py
```

Dashboard checks:

```bash
npm --prefix dashboard run lint
npm --prefix dashboard run build
```

Security checks:

```bash
.venv/bin/bandit -r evotune
.venv/bin/pip-audit
npm --prefix dashboard audit --audit-level=high
```

---

## Database & Migrations

EvoTune uses SQLite with SQLAlchemy 2 and Alembic (`evotune/storage/`):

- Default database URL: `EVOTUNE_DB_URL=sqlite:///./data/evotune.db`.
- On API startup (`evotune/api/main.py`), `Database.migrate()` automatically runs Alembic `upgrade("head")` using `evotune/storage/migrations/`.
- Foreign keys are enabled on every SQLite connection (`PRAGMA foreign_keys=ON`).
- To modify the schema, add a new Alembic revision under `evotune/storage/migrations/versions/` and add a persistence/migration test under `tests/integration/`.

---

## Extending EvoTune

### Adding a New Optimisation Engine

1. Subclass `BaseEngine` in `evotune/engines/` and implement:
   - `name`, `description`, `experimental` (`True` until proven by tests)
   - `validate_baseline(baseline)` and `validate(cfg)`
   - `mutate(cfg, rng)` and `crossover(a, b, rng)`
   - `execute(cfg, record, provider, ctx)` — **always** call `ctx.generate(...)`, never call `provider.generate(...)` directly so caching and budget reservations remain enforced.
   - `export(cfg)` — strip any internal keys (such as `_es`).
2. Register the engine in `evotune/engines/__init__.py`.
3. Add deterministic unit tests in `tests/unit/` proving validation, mutation, crossover, constraint enforcement, and repeatability with fixed seeds.

### Adding a New Model Provider

1. Subclass `Provider` in `evotune/providers/base.py` (or `_HTTPProvider` / `OpenAICompatProvider` in `evotune/providers/openai_compat.py`).
2. Implement `capabilities()`, `list_models()`, `generate()`, `estimate_max_cost()`, and `check_available()`.
3. Read credentials exclusively from environment variables; never place secrets in `GenerateResponse.raw`, logs, or errors.
4. Register the provider lazily in `evotune/runtime/registry.py` (`_LAZY`) so optional third-party SDKs remain optional.
5. Add unit tests using mocked `httpx.MockTransport` (no live network calls in default tests).

### Adding a New Scorer

Add a callable returning `ScoreResult` in `evotune/core/evaluator.py` and register its name in `SCORERS`. Note that `EVALUATOR_VERSION` in `evotune/__init__.py` is part of the evaluation cache key; bump it if existing scorer semantics change.

---

## Coding & Security Rules

- Never use `yaml.load()` without `SafeLoader` (or `yaml.safe_load()`).
- Never execute shell commands, access host files, or perform network calls inside engine tool stubs (`evotune/engines/tools.py`).
- Keep `EVOTUNE_HOST` bound to `127.0.0.1` by default and require `EVOTUNE_API_KEY` for non-local hosts.
- Pass every external payload through `redact()` (`evotune/api/schemas/security.py`) before persisting errors or returning diagnostics.
