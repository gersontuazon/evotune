# Development Roadmap

This roadmap distinguishes what is already implemented in `v0.1.0-rc` from near-term `v0.1.0` completion items and proposed post-MVP research/engineering extensions. Items outside `v0.1.0-rc` are **planned or experimental** and are not claimed as working until proven by tests.

---

## Phase 1: `v0.1.0` General Release Readiness (Current)

- [x] Core evolutionary engine, fitness function, budget ledger, evaluation cache, checkpoints, and holdout isolation
- [x] P0 engines (`EvoPrompt`, `EvoAgent`, `EvoModel` inference configs, `EvoFlow`) + experimental `EvoSwarm`
- [x] `mock`, `ollama` (live-tested), `llamacpp` (experimental), `openai_compat` (experimental), and optional `litellm` (mock-tested) providers
- [x] FastAPI REST API, SQLite + Alembic persistence, Python SDK, CLI, and Next.js web dashboard
- [x] Reproducible synthetic benchmarks (`mock`, `ollama` `qwen2.5:0.5b` and `1.5b`) and documentation suite
- [ ] Complete T09 security verification (`bandit`, `pip-audit`, `npm audit --audit-level=high`)
- [ ] Merge parallel P1 synthetic adapter interfaces (`evotune/integrations/manaed.py`, `evotune/integrations/manasim.py`, `examples/education/`, `examples/business_simulation/`)
- [ ] Verify Docker Compose stack (`docker-compose.yml`, `docker/*.Dockerfile`) on a Docker-enabled host
- [ ] Final full-suite test run on `main` and owner-approved publication to GitHub (`docs/PUBLISHING.md`)

---

## Phase 2: Post-MVP CPU-First Enhancements (Planned)

- **Expanded CPU benchmarking:** Measure 4-core / 8 GB RAM hardware, macOS, Windows, `llama.cpp` server, and larger synthetic holdout sets (50–200 records) to reduce holdout variance.
- **Bounded parallel evaluation (`max_workers > 1`):** Safe worker-pool execution with atomic budget reservation for multi-core local or remote workloads.
- **GEPA-style reflective mutation *(Proposed / Experimental)*:** Feed structured failure traces and scorer feedback into an optional mutator model to target specific error modes instead of blind edits.
- **Multi-objective Pareto archive *(Proposed / Experimental)*:** Track non-dominated solutions across quality, token usage, cost, and p95 latency rather than collapsing strictly to a single scalar objective.
- **Optional HPO adapters *(Deferred)*:** Optional `Nevergrad` (`CMA-ES`) or `Optuna` (TPE + pruning) backends behind optional extras for higher-dimensional mixed search spaces.
- **Live provider validation:** Controlled, budget-capped validation on `llama.cpp`, self-hosted OpenAI-compatible servers, and approved remote API test accounts.

---

## Phase 3: Research / GPU-Optional Tracks (Experimental, Out of CPU MVP Scope)

- **EvoSwarm live-model validation *(Experimental)*:** Evaluate multi-agent topology and consensus optimisation on real local/remote models with strict communication budgets.
- **Alternating prompt + inference co-optimisation *(Experimental)*:** Jointly evolve prompt text and decoding hyperparameters.
- **Adapter / LoRA weight-space ES *(Experimental, GPU-required)*:** Strictly separated optional GPU track; never bundled into CPU core and never using non-Apache-2.0 licensed code.
