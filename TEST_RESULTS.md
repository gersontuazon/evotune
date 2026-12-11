# TEST_RESULTS (EvoTune v0.1.0-rc, box: 8 vCPU, 15 GB RAM, no GPU, Python 3.13, Node 24)
Updated 2026-12-12 NZDT by Grok Bot. Status reflects tests actually run on this box.

## Automated tests
- `pytest tests` (unit + integration + Playwright e2e) on merged main after T09 review: 122 passed, 1 skipped (live Ollama test is opt-in), 07:25 NZDT; +5 integration-adapter tests after T10 merge.
- Live Ollama: `EVOTUNE_OLLAMA_LIVE=1 pytest tests/integration/test_ollama_live.py` — 1 passed (qwen2.5:0.5b).
- Coverage (unit+integration+e2e): 94% of `evotune/` (PRD target 80%).
- SDK example `examples/quickstart.py` (PRD §15 snippet, mock provider): runs, writes optimized.yaml. Also covered by tests/integration/test_sdk.py.
- Clean install `pip install .` into a fresh venv + `evotune-api` launch: /health, /v1/providers, /v1/engines, /docs all 200.

## PRD §29 acceptance criteria
| Criterion | Status | Evidence |
|---|---|---|
| Installs on a CPU-based computer | PASS | fresh-venv `pip install .`; no GPU on box |
| Backend launches | PASS | `evotune-api`; e2e fixture |
| Dashboard launches | PASS | `npm run build && npm run start`; e2e |
| Deterministic mock experiment completes | PASS | CLI + determinism unit test |
| At least one local provider functions | PASS | Ollama 0.40.22 + qwen2.5 0.5b/1.5b, live test + benchmarks |
| Remote provider implemented and tested | PASS (mocked billing only) | LiteLLM provider, tests mock `litellm.completion`; no live paid calls (no budget approved) |
| EvoPrompt actual evolutionary optimisation | PASS | GA with selection/crossover/mutation; benchmarks vs random search |
| EvoAgent bounded config optimisation | PASS | unit tests, allowlist enforced |
| EvoModel inference config optimisation | PASS | unit tests; NOT weight fine-tuning |
| EvoFlow bounded workflow optimisation | PASS | DAG validation tests |
| Token usage recorded (actual or estimated) | PASS | labels measured/provider_reported/estimated |
| Execution costs recorded (actual or estimated) | PASS | mock = estimated (simulated), local = unavailable |
| Quality constraints enforced | PASS | fitness/feasibility tests |
| Budget limits enforced | PASS | budget ledger + API tests |
| Progress appears on dashboard | PASS | e2e journey (live view polling) |
| Experiments persist across restarts | PASS | integration + e2e restart test |
| Optimised configs exported | PASS | JSON/YAML/CSV/MD exports, e2e download |
| Holdout validation implemented | PASS | holdout only after search; isolation test |
| Baseline comparisons reproducible | PASS | same seed => identical result test; benchmark script |
| ≥1 benchmark shows measured efficiency gain | PASS | real Ollama qwen2.5:1.5b prompt_compression: holdout tokens/record 235.3 -> 120.3 (-48.9%) at holdout quality 1.000 -> 1.000 (seed 42, synthetic data) |
| Python SDK executable | PASS | quickstart + test |
| API documentation available | PASS | OpenAPI at /docs |
| Security checks pass | PASS | bandit 1.9.4: 0 medium/high (11 low, untriaged); pip-audit 2.10.1: no known vulns; npm audit: 0 vulns (next 15.5.29); see docs/security_assessment.md |
| Dependency licences documented | PASS | research/dependency_audit.md, THIRD_PARTY_NOTICES.md |
| Installation documentation complete | PASS (native); Docker untested | docs/installation.md, docs/quickstart.md |
| Automated tests pass | PASS (re-run after merges) | |

## Status labels
- EvoSwarm: experimental prototype (mock-tested only).
- Model weight evolution: not implemented (stub raises NotImplementedError), experimental.
- ManaEd / ManaSim (P1): adapter interfaces (evotune/integrations) + synthetic data only; no live integration or production access.
- Docker Compose: written, untested (Docker not installed on box).
