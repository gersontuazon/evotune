# AGENTS.md — EvoTune (short; do not edit during a job)
Spec: PRD.md (read only the sections your task names). Architecture/contracts: ARCHITECTURE.md.
- Python 3.11+ (box: 3.13). Use the repo venv: `.venv/bin/python`, `.venv/bin/pytest`. Do NOT pip install new packages; if one is essential, note it in your report.
- Package: `evotune/`. Tests: `tests/unit`, `tests/integration`, `tests/e2e`.
- Edit ONLY the files/folders your task lists. Never edit PRD.md, AGENTS.md, CLAUDE.md, GEMINI.md.
- No secrets, no network calls in tests, no paid API calls. Mock provider must work with no keys.
- Never claim something works unless a test proves it. Label experimental features.
- Synthetic data only. Never touch ManaEd/ManaSim production systems.
- Commit your work on your branch with a clear message. Final report < 20 lines: files changed, tests run + result, open issues.
