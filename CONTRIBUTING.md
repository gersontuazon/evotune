# Contributing to EvoTune

Thank you for your interest in contributing to EvoTune. EvoTune is distributed under the Apache License 2.0.

## Principles

1. **CPU-first and accessible:** Core features must run on standard CPU-only machines without requiring a GPU or paid API keys.
2. **Evidence over claims:** Never claim a feature, benchmark, or deployment method works unless an automated test or reproducible measurement proves it. Label unverified or experimental features clearly.
3. **Synthetic data only:** All committed datasets, examples, fixtures, and benchmarks must use synthetic data. Never commit secrets, API keys, personal data, or production system data.
4. **Minimal dependencies:** Keep core Python dependencies lean and Apache-2.0 compatible. Review licence and security posture before adding packages (see [research/dependency_audit.md](research/dependency_audit.md)).
5. **Security by default:** Treat prompts, datasets, and model outputs as untrusted data. Never allow candidate configurations to run shell commands, touch host files, expand tool permissions, or leak secrets.

## Local Development Setup

### Prerequisites
- Python 3.11+ (tested on Python 3.13)
- Node.js 20+ and npm (tested on Node.js 24)
- Git

### Install

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
npm --prefix dashboard ci
```

Optional extras (not required for core development or tests):

```bash
# Optional remote provider wrapper (see docs/providers.md for 2026 supply-chain notes)
.venv/bin/pip install -e ".[litellm]"

# Optional numeric optimiser library
.venv/bin/pip install -e ".[nevergrad]"
```

## Verification Checks

Run all checks locally before opening a pull request:

```bash
# Python unit and integration tests with coverage
.venv/bin/pytest tests/unit tests/integration --cov=evotune --cov-report=term-missing

# Optional: full suite including Playwright E2E tests (requires Chromium installed for Playwright)
.venv/bin/pytest tests

# Optional: live local Ollama integration test (requires running Ollama + qwen2.5:0.5b)
EVOTUNE_OLLAMA_LIVE=1 .venv/bin/pytest tests/integration/test_ollama_live.py

# Dashboard lint and production build
npm --prefix dashboard run lint
npm --prefix dashboard run build

# Security checks
.venv/bin/bandit -r evotune
.venv/bin/pip-audit
npm --prefix dashboard audit --audit-level=high
```

## Code & Documentation Guidelines

- **Tests:** All tests must run offline with no paid API calls and no secrets. Use the built-in deterministic `mock` provider or HTTP transport mocks.
- **Database changes:** Use Alembic migrations under `evotune/storage/migrations/` rather than ad-hoc schema changes.
- **API contracts:** Keep `ARCHITECTURE.md` and `docs/api_reference.md` aligned with routes under `evotune/api/routes/`.
- **Experimental features:** Mark experimental engines or stubs with `experimental = True` and clear documentation labels (for example, `EvoSwarm` and the `evolve_weights` stub).
- **Commit messages:** Use clear, scoped imperative commit messages describing what changed and why.

## Licence Agreement

By submitting a contribution, you agree that your contribution will be licensed under the Apache License 2.0 (see [LICENSE](LICENSE)).
