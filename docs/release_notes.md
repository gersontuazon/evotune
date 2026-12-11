# Release Notes — EvoTune v0.1.0-rc

- **Version:** `0.1.0` (Release Candidate `v0.1.0-rc`)
- **Date:** 2026-12-12
- **Licence:** Apache License 2.0

---

## Highlights

EvoTune `v0.1.0-rc` delivers a working CPU-first evolutionary optimisation platform with:

1. **Core Evolutionary Engine:** Seeded deterministic Genetic Algorithm with elitism, tournament selection, candidate deduplication, NFR-003 evaluation caching, budget ledger with pre-call reservation, generation checkpointing, early stopping, and strictly isolated holdout validation.
2. **Optimisation Engines:**
   - `EvoPrompt` (P0) — constrained prompt compression and restructuring
   - `EvoAgent` (P0) — bounded single-agent configuration optimisation with allowlisted deterministic tool stubs
   - `EvoModel` (P0) — inference configuration optimisation (self-adaptive Gaussian ES for `temperature`/`top_p` + discrete decoding/routing controls; **not** weight fine-tuning)
   - `EvoFlow` (P0) — bounded workflow DAG optimisation with cycle detection and mandatory node protection
   - `EvoSwarm` (P1, **EXPERIMENTAL**) — prototype multi-agent configuration optimiser (mock-tested only)
3. **Model Providers:** Built-in deterministic `mock` provider; live-tested local `ollama` provider; experimental `llamacpp` and `openai_compat` HTTP adapters; optional pinned `litellm` remote extra (`evotune[litellm]`, `litellm==1.113.2`, mocked tests only).
4. **Interfaces & Persistence:** CLI (`evotune`), synchronous Python SDK (`EvoTune`), FastAPI REST API (`evotune-api`) with OpenAPI `/docs`, SQLite + SQLAlchemy + Alembic persistence across restarts, and a Next.js 15 / React 19 web dashboard with live progress, result comparison, export (JSON/YAML/CSV/Markdown), and Business Savings Calculator.

---

## Verification Summary (from `TEST_RESULTS.md`)

Measured on an 8 vCPU, 15.6 GiB RAM, CPU-only Linux host (Python 3.13, Node 24):

- **Automated tests:** `pytest tests` (unit + integration + Playwright E2E): **116 passed, 1 skipped** (opt-in live Ollama test).
- **Live local Ollama test:** `EVOTUNE_OLLAMA_LIVE=1 pytest tests/integration/test_ollama_live.py`: **1 passed** (`qwen2.5:0.5b`).
- **Code coverage (unit + integration):** **94%** of `evotune/` (exceeding the 80% PRD §28.1 target).
- **Clean install check:** Fresh-venv `pip install .` + `evotune-api` launch returned HTTP `200` on `/health`, `/v1/providers`, `/v1/engines`, and `/docs`.
- **Measured real-model benchmark gain:** Ollama `qwen2.5:1.5b` on synthetic `prompt_compression` (seed `42`): holdout tokens/record reduced **`235.3 → 120.3` (`-48.9%`)** at holdout quality **`1.000 → 1.000`** (`benchmarks/RESULTS.md`).

---

## Open Items Before Final `v0.1.0` Tag

- Complete `T09` security audit (`bandit`, `pip-audit`, `npm audit --audit-level=high`).
- Merge parallel P1 integration adapters (`evotune/integrations/manaed.py`, `manasim.py`) if ready, and re-run the full automated test suite on `main`.
- Verify `docker-compose.yml` and Dockerfiles on a host with Docker installed (currently **untested**).
- Obtain explicit owner approval before creating and pushing to a GitHub remote ([PUBLISHING.md](PUBLISHING.md)).
