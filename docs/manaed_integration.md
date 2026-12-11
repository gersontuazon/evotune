# ManaEd Integration Guide

> **Implementation Status: PLANNED (P1 Adapter Interface Only).**
> The integration adapter (`evotune/integrations/manaed.py`) and synthetic example workspace (`examples/education/`) are **not yet present on this branch** (being developed in parallel as a P1 adapter workstream). No live ManaEd connection or production access exists.

---

## Scope & Safety Boundaries

- **Adapter interface only:** When merged, `evotune/integrations/manaed.py` is designed to provide a decoupled Python adapter mapping synthetic educational simulation tasks (such as tutoring prompts, assessment rubrics, and learning-outcome checklists) into EvoTune experiment configurations and evaluation datasets.
- **Synthetic data only:** All development, testing, and examples (`examples/education/`) use synthetic learner personas and synthetic educational prompts. Real student records, PII, or live classroom data must never be used in EvoTune tests or benchmarks.
- **No production system access:** EvoTune must **never** connect to, read from, or write to ManaEd production databases, APIs, or student-facing services.
- **Human approval gate:** Any prompt or agent configuration optimised in EvoTune and exported as YAML/JSON must undergo explicit human educational and safety review before being imported into a downstream ManaEd staging or production system.

---

## Current Available Equivalent (Synthetic Benchmark)

While the dedicated `evotune/integrations/manaed.py` adapter is planned, EvoTune already includes a synthetic `educational_simulation` benchmark dataset (`benchmarks/datasets/educational_simulation/`) and config (`benchmarks/configs/educational_simulation.json`) that evaluates learning-outcome keyword coverage under `EvoPrompt`.

Measured mock-provider baseline vs. evolution results for `educational_simulation` are recorded in [benchmarks/RESULTS.md](../benchmarks/RESULTS.md) (local Ollama measurement for `educational_simulation`: **not yet benchmarked**).

---

## Planned Workflow (Once Adapter Is Merged)

1. Export a synthetic educational evaluation dataset and baseline tutoring/grading prompt configuration from the adapter format.
2. Run EvoTune locally (`mock` or local `ollama` model) with mandatory pedagogical/safety instructions tagged `[MANDATORY]` or listed in `constraints.must_keep` and a quality retention floor (`minimum_quality_retention >= 0.95`).
3. Verify dev and holdout learning-outcome coverage in the EvoTune report.
4. Export the validated configuration (`YAML` or `JSON`) for manual educator/engineering review outside EvoTune.
