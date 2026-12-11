# ManaEd Integration Guide

> **P1 adapter with synthetic data only.** The adapter has no production connection. The remote EvoTune `base_url` path is unverified.

---

## Scope & Safety Boundaries

- **Synthetic data only:** All development, testing, and examples (`examples/education/`) use synthetic learner personas and synthetic educational prompts. Real student records, PII, or live classroom data must never be used in EvoTune tests or benchmarks.
- **No production system access:** EvoTune must **never** connect to, read from, or write to ManaEd production databases, APIs, or student-facing services.
- **Human approval gate:** Any prompt or agent configuration optimised in EvoTune and exported as YAML/JSON must undergo explicit human educational and safety review before being imported into a downstream ManaEd staging or production system.

---

## Synthetic Benchmark

EvoTune also includes a synthetic `educational_simulation` benchmark dataset (`benchmarks/datasets/educational_simulation/`) and config (`benchmarks/configs/educational_simulation.json`) that evaluates learning-outcome keyword coverage under `EvoPrompt`.

Measured mock-provider baseline vs. evolution results for `educational_simulation` are recorded in [benchmarks/RESULTS.md](../benchmarks/RESULTS.md) (local Ollama measurement for `educational_simulation`: **not yet benchmarked**).

---

## Run the synthetic example

From the repository root, run the example with the repository virtual environment.

```bash
.venv/bin/python -m examples.education.run_manaed_example
```

`ManaEdAdapter` is available from `evotune.integrations`. Its `submit(baseline, dataset)` method builds an EvoFlow workflow with simulation generation, assessment, and feedback nodes. Its rule evaluator checks final feedback for phrases from `learning_outcomes` and `rubric_keywords`.

The example loads `baseline.yaml`, sets `provider="mock"` and `holdout_dataset` to the bundled `holdout.jsonl`, then calls `submit(baseline, dataset)` with `dev.jsonl`. It calls `run()` and prints the configuration returned by `validated_config()` as JSON. Validation requires results for both dev and holdout and a configuration that preserves message forwarding and meets the quality floor. The context manager calls `close()` on exit.
