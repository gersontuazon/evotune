# ManaSim Integration Guide

> **P1 adapter with synthetic data only.** The adapter has no production connection. The remote EvoTune `base_url` path is unverified.

---

## Scope & Safety Boundaries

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

## Run the synthetic example

From the repository root, run the example with the repository virtual environment.

```bash
.venv/bin/python -m examples.business_simulation.run_manasim_example
```

`ManaSimAdapter` is available from `evotune.integrations`. Its `submit(baseline, dataset)` method builds an EvoFlow workflow from agent roles and rounds. Each agent receives its own previous-round output and outputs from senders in `required_interactions`. The final decision node combines the last round’s outputs, and the classification evaluator checks the decision against the expected label.

The example loads `baseline.yaml`, sets `provider="mock"` and `holdout_dataset` to the bundled `holdout.jsonl`, then calls `submit(baseline, dataset)` with `dev.jsonl`. It calls `run()` and prints the configuration returned by `validated_config()` as JSON. Validation requires results for both dev and holdout and a configuration that preserves message forwarding and meets the quality floor. The context manager calls `close()` on exit.

## Experimental backend interfaces

`CamelBackend` in `evotune.integrations.camel` and `OasisBackend` in `evotune.integrations.oasis` define the `run(configuration, scenario)` protocol. `CamelAdapter.run()` and `OasisAdapter.run()` raise `NotImplementedError`.
