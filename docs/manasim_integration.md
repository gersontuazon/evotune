# ManaSim Integration Guide

> **Implementation Status: PLANNED (P1 Adapter Interface Only).**
> The integration adapter (`evotune/integrations/manasim.py`) and synthetic example workspace (`examples/business_simulation/`) are **not yet present on this branch** (being developed in parallel as a P1 adapter workstream). No live ManaSim connection or production access exists.

---

## Scope & Safety Boundaries

- **Adapter interface only:** When merged, `evotune/integrations/manasim.py` is designed to provide a decoupled adapter mapping synthetic business-simulation scenarios (role prompts, bounded agent configurations, multi-step decision workflows, and experimental multi-agent setups) into EvoTune experiment payloads.
- **Synthetic data only:** All tests and examples (`examples/business_simulation/`) use synthetic scenarios, fictional company metrics, and deterministic evaluators. Confidential business data or production telemetry must never be committed or used in tests.
- **No production system access:** EvoTune must **never** connect to, mutate, or query ManaSim production infrastructure.
- **Human approval gate:** Optimised configurations exported from EvoTune require explicit operator review and validation in a staging environment before production use.

---

## Relevant Engines in v0.1.0-rc

Once adapted to EvoTune's schema, ManaSim-style workloads map to existing engines:
- **Role / scenario prompts:** `EvoPrompt` (`prompt`, P0)
- **Single-agent decision policies & tool budgets:** `EvoAgent` (`agent`, P0; bounded to deterministic tool allowlists)
- **Multi-step simulation pipelines:** `EvoFlow` (`flow`, P0; DAG validation & mandatory node protection)
- **Multi-agent simulation topologies:** `EvoSwarm` (`swarm`, P1 — **EXPERIMENTAL prototype**, mock-tested only)

---

## Planned Workflow (Once Adapter Is Merged)

1. Construct a synthetic scenario dataset (`dev` + `holdout` JSONL) and a baseline agent/flow/prompt configuration via the adapter schema.
2. Run EvoTune with explicit resource caps (`max_total_tokens`, `max_model_calls`, `max_runtime_seconds`) and a quality retention constraint (`minimum_quality_retention >= 0.95`).
3. Inspect holdout metrics (quality, tokens/record, model calls, steps) and project token/cost impact in the dashboard **Savings Calculator**.
4. Export the winning configuration (`JSON` or `YAML`) for human review before any downstream deployment.
