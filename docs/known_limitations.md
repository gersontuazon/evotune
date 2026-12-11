# Known Limitations

This document transparently lists current limitations, untested components, and experimental boundaries in EvoTune `v0.1.0-rc`.

---

## 1. Execution & Concurrency

- **Sequential evaluation only (`max_workers = 1`):** `ExperimentConfig.constraints.max_workers` is accepted in the schema, but `EvolutionRunner` executes candidates sequentially in `v0.1.0-rc`.
- **Single-node SQLite persistence:** Designed for single-host local deployments. High-concurrency multi-instance API deployments are not supported in `v0.1.0-rc`.
- **CPU-only SDK device flag:** `EvoTune(..., device=...)` currently only supports `device="cpu"`.

---

## 2. Engines & Algorithms

- **Model weight evolution is not implemented (EXPERIMENTAL):** `EvoModel` optimises *inference configurations* (decoding hyperparameters, context length, quantisation, routing) over frozen models. `evotune.engines.evo_model.evolve_weights` is a stub raising `NotImplementedError`.
- **EvoSwarm is an experimental prototype:** Tested only on the deterministic `mock` provider. No real-model multi-agent benchmarks have been executed yet.
- **Prompt evolution is deterministic by default:** LLM-assisted prompt rewriting (`llm_mutation.enabled`) is `false` by default and has not been benchmarked against deterministic operators on live models.
- **No GEPA-style reflective mutation or Pareto archive yet:** Multi-objective search currently uses a scalar weighted sum (`w_T`, `w_C`) with a hard quality feasibility floor.

---

## 3. Providers & Benchmarking

- **Mock provider limitations:** `MockProvider` is rule-based and synthetic; token counts are whitespace estimates, costs are simulated, and its JSON mode emits only `{"answer": "<label>"}` (so it scores `0.000` on `structured_extraction`).
- **Small synthetic holdout datasets:** Current benchmark holdout splits contain 8–12 records, so one binary-scored record shifts holdout quality by ~8–12.5 percentage points. On `qwen2.5:0.5b`, evolution missed the 95% holdout retention target on `prompt_compression` (`85.7%`) and `customer_support` (`60.0%`), whereas `qwen2.5:1.5b` met it on both (`100.0%` and `116.7%`).
- **Local model non-determinism:** On Ollama `structured_extraction`, the same baseline configuration scored `0.750` dev quality standalone vs. `0.667` during evolution even with `temperature=0` and `seed=42`.
- **Unbenchmarked providers and environments:** `llamacpp` (experimental), `openai_compat` (experimental), live paid `litellm` runs (mocked tests only; no paid budget approved), 4-core / 8 GB RAM hardware, macOS, Windows, and Ollama server RAM/CPU/energy usage are **not yet benchmarked**.
- **Budget enforcement caveat:** Pre-call reservation in `BudgetLedger` is conservative, but upstream provider billing discrepancies, tokenisation mismatches, or in-flight HTTP calls mean absolute zero-overrun guarantees cannot be promised on external paid APIs.

---

## 4. Packaging, Integrations & Verification

- **Docker Compose is untested:** `docker-compose.yml`, `docker/api.Dockerfile`, and `docker/dashboard.Dockerfile` were written without Docker installed on the build box and have not been built or run.
- **ManaEd and ManaSim integrations are planned adapters only:** `evotune/integrations/manaed.py`, `evotune/integrations/manasim.py`, `examples/education/`, and `examples/business_simulation/` are not present on this branch yet and have no live production integration.
- **Pending release checks:** Security scans (`bandit`, `pip-audit`, `npm audit`) are tracked as `PENDING T09` in `TEST_RESULTS.md`, and the full automated test suite requires a final re-run after all workstream branches are merged into `main`.
- **Repository not yet published:** No GitHub remote exists yet (`docs/PUBLISHING.md`).
