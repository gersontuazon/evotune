# TASKS (backlog; owner = coding agent)
| ID | Task | Agent | Branch | Depends | Status |
|----|------|-------|--------|---------|--------|
| T00 | Save PRD, scaffold coordination files, venv | Grok Bot | main | - | done |
| T01 | Research & dependency audit (research/dependency_audit.md, algorithm_selection.md, THIRD_PARTY_NOTICES.md) | Antigravity | ws/research | - | done (merged) |
| T02 | ARCHITECTURE.md + core engine (evolution, population, mutation, selection, fitness, budget, evaluator) + mock provider + 4 P0 engines + swarm prototype + runtime cache/checkpoint + unit tests | Claude Code | ws/core | T00 | done (merged; 62 tests, 96% cov) |
| T03 | Storage (SQLAlchemy+Alembic), FastAPI API (PRD §14), background runner, SDK (§15), integration tests | Codex | ws/api | T02 | done (merged) |
| T04 | Providers: Ollama, LiteLLM (mocked billing), llama.cpp server; tests | Codex | ws/providers | T02 | done (merged) |
| T05 | Next.js dashboard (PRD §16-17) against API | Antigravity | ws/dashboard | T02 contract | done (merged) |
| T06 | Benchmarks + datasets + runner, measured results | Codex | ws/bench | T03,T04 | done (merged) |
| T07 | Playwright e2e + screenshots | Codex | ws/e2e | T03,T05 | done (merged) |
| T08 | Docs set (§31), docker-compose, CI | Antigravity | ws/docs | T03,T05 | done (merged) |
| T09 | Security/QA review + fixes | Claude Code (fallback Codex) | ws/review | all | done (merged) |
| T06b | qwen2.5:1.5b benchmark | Codex | ws/bench2 | T06 | done (merged) |
| T10 | ManaEd/ManaSim/CAMEL/OASIS adapters (P1) | Codex | ws/integrations | T03 | done (merged) |
| T11 | Docs sync after review | Codex | ws/docsfix | T08,T10 | done (merged) |
