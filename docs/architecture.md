# System Architecture

For the authoritative module map, Python interfaces, REST API payload schemas, and database table definitions, see [ARCHITECTURE.md](../ARCHITECTURE.md) in the repository root. Where any document disagrees with source code in `evotune/`, the code is the source of truth.

---

## High-Level Architecture

```mermaid
flowchart TB
    subgraph Clients["Clients"]
        UI["Next.js Dashboard\n(dashboard/, :3000)"]
        SDK["Python SDK\n(evotune/sdk/)"]
        CLI["CLI\n(evotune/cli.py)"]
    end

    subgraph Service["FastAPI Backend (evotune/api/, :8000)"]
        MW["Security Middleware\n(X-API-Key, CORS, Rate Limit, Redaction)"]
        Routes["Routes\n/health, /v1/engines, /v1/providers,\n/v1/datasets, /v1/experiments"]
        Sched["Background Scheduler\n(evotune/runtime/scheduler.py)"]
    end

    subgraph Core["Evolutionary Core (evotune/core/)"]
        Runner["EvolutionRunner\n(GA loop, holdout split, checkpoints)"]
        Engines["Optimisation Engines\nPrompt | Agent | Model | Flow | Swarm (exp)"]
        Eval["Evaluator & ExecContext\n(Scorers, BudgetLedger, EvalCache)"]
    end

    subgraph Providers["Provider Registry (evotune/runtime/registry.py)"]
        Mock["MockProvider\n(built-in, zero-key)"]
        Local["Local HTTP Providers\nOllama | llama.cpp (exp) | OpenAI-compat (exp)"]
        Remote["LiteLLMProvider\n(optional extra, opt-in paid)"]
    end

    DB[("SQLite + SQLAlchemy + Alembic\n(data/evotune.db)")]

    UI --> MW
    SDK -->|"HTTP or in-process ASGI"| MW
    MW --> Routes
    Routes <--> DB
    Routes --> Sched
    Sched <--> DB
    Sched --> Runner
    CLI -->|"In-process (no DB)"| Runner
    Runner --> Engines
    Engines -->|"ctx.generate() only"| Eval
    Eval --> Mock
    Eval --> Local
    Eval --> Remote
```

---

## Architectural Boundaries

1. **Strict provider mediation:** Engines never call providers directly. Every model call travels through `ExecContext.generate` (`evotune/core/evaluator.py`), which enforces cache lookup (`EvalCache`), pre-call budget reservation (`BudgetLedger`), provider execution, usage reconciliation, and retry accounting.
2. **Holdout isolation:** Development records drive selection, mutation, and fitness ranking. Holdout records are never exposed to the search loop and are evaluated only after evolution terminates, strictly for the baseline and the selected winning candidate (budget category `validation`).
3. **Deterministic evaluation caching (NFR-003):** `make_cache_key` (`evotune/runtime/cache.py`) hashes provider, model, model version, candidate config, dataset record content, generation parameters, evaluator version, engine, scorer spec, and seed. Failed calls are never cached, and cache hits are tracked separately from actual model calls.
4. **Sequential CPU-first execution:** `EvolutionRunner` runs sequentially by default (`max_workers = 1` in v0.1.0-rc) and checkpoints state after each generation so stopped or failed runs can be resumed cleanly.
5. **Security & secret isolation:** Secrets are supplied only via environment variables. Non-local host bindings fail fast without `EVOTUNE_API_KEY`. Uploaded datasets and configs are validated strictly (`extra="forbid"`, YAML alias rejection, credential redaction). Agent/flow tools run deterministic side-effect-free stubs with no shell, file, or network access.

---

## Experiment Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> queued : POST /start
    draft --> validation_failed
    validation_failed --> draft : edit config
    queued --> running : scheduler picks up
    queued --> stopped : POST /stop
    queued --> validation_failed
    queued --> failed
    running --> stopping : POST /stop
    running --> completed
    running --> stopped
    running --> budget_exhausted
    running --> validation_failed
    running --> failed
    stopping --> stopped
    stopping --> completed
    stopping --> budget_exhausted
    stopping --> failed
    stopped --> queued : POST /resume
    budget_exhausted --> queued : POST /resume (raised budget)
    failed --> queued : POST /resume (from checkpoint)
    completed --> [*]
```

---

## Persistence Entities

SQLite tables (managed via SQLAlchemy 2 + Alembic in `evotune/storage/`):
`experiments`, `datasets`, `dataset_records`, `generations`, `candidates`, `evaluations`, `metrics`, `budget_ledger`, `checkpoints`, `providers`, `artifacts`, and `event_logs`. All experiment child tables use foreign keys with `ON DELETE CASCADE`.
