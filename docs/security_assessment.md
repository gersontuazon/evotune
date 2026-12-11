# EvoTune security assessment (T09)

Date: 2026-12-12. Branch `ws/review`. Scope: `evotune/` (Python API, core, providers) and `dashboard/` (Next.js).
Synthetic data only; no network or paid calls were made.

## 1. Threat model
**Assets:** provider API keys (environment only), uploaded datasets (may be sensitive), experiment results and
optimised configs, the budget (real money on paid providers), the host filesystem, holdout-data integrity.

**Entry points:** REST API (`/v1/datasets` uploads, `/v1/experiments` configs), CLI/SDK, dashboard, provider
endpoints (`base_url`, `host`), YAML/JSON/CSV dataset parsing, candidate prompts/configs produced by mutation,
model outputs (untrusted), tool calls from agent candidates.

| Threat | Mitigation (verified in code/tests) |
|---|---|
| Unauthenticated remote access | Default bind `127.0.0.1`; non-loopback `EVOTUNE_HOST` refuses to start without `EVOTUNE_API_KEY`; constant-time key compare |
| Cross-origin abuse | CORS allow-list (default `http://localhost:3000`); `*` rejected at startup; methods/headers restricted |
| Oversized / malformed uploads | Streaming body limit (default 5 MB, 413), extension allow-list (.jsonl/.csv/.json/.yaml/.yml), strict multipart/CSV parsing |
| YAML code execution / alias bombs | `yaml.SafeLoader` subclass that also rejects aliases |
| Abuse / flooding | Per-client rate limit on POST `/v1/datasets`, `/v1/experiments` |
| Secret leakage | Credentials only from env; `contains_credentials` rejects credential-like keys/URLs in configs; `redact()` on errors, API payloads, checkpoints, candidates, events; generic log messages; exports checked for env secret values (test) |
| Candidate escapes sandbox | Tool allow-list enforced in validation and mutation (tested over 60 mutations); tools are in-process pure functions (no shell/file access); prompts cannot add tools or change limits |
| Data exfiltration to remote models | `allow_remote=true` required for paid, non-local or remote-endpoint providers (`check_provider_access`) |
| Overspend | Budget ledger: reserve (est. max) -> verify limits -> execute -> reconcile -> release; zero-dollar budget blocks paid; unknown pricing rejected; no request after exhaustion (tested with fake paid provider) |
| Overfitting to holdout | Holdout evaluated only after search (step 12); test proves holdout inputs reach the model only after all dev calls |
| Misleading cost claims | Mock/simulated costs always `estimated`; unpriced local providers `unavailable`; dashboard shows Estimated/Hypothetical badges |

## 2. Scan results
| Tool | Version | Result |
|---|---|---|
| bandit `-r evotune -ll` | 1.9.4 | 0 medium, 0 high (11 low). One B506 `yaml.load` finding triaged as false positive: loader subclasses `SafeLoader`; `# nosec B506` with justification |
| pip-audit (runtime deps + installed env) | 2.10.1 | No known vulnerabilities |
| npm audit (dashboard) | npm bundled with Node on box | 0 vulnerabilities after fixes below |
| pytest unit | - | 86 passed |
| pytest integration | - | 24 passed, 1 skipped (live Ollama, needs a local server) |
| pytest e2e (after dashboard rebuild) | - | 12 passed |
| Coverage (unit + integration, `evotune`) | pytest-cov | 94% (3618 stmts, 207 missed) |
| `npm run lint` / `npm run build` | next 15.5.29 | pass |

## 3. Findings fixed
1. `drop_tool` mutation could remove several tools (target re-drawn per element). Now picked once; test added.
2. `select_elites(cands, 0)` returned one elite. Now returns `[]` for n <= 0; test added.
3. Mock provider labelled costs `measured`. Now always `estimated` (capabilities, model price_source, responses);
   dashboard savings page shows "Estimated" instead of "Measured" for estimated sources and no longer says
   "from measured ... results". Real local providers default to `unavailable`. Test added.
4. bandit B506 documented with justification (false positive).
5. next 15.3.2 critical advisories: upgraded `next` and `eslint-config-next` to 15.5.29 (React 19.1 kept). Remaining
   `postcss` advisory (pinned copy bundled in next) cleared with `overrides: {next: {postcss: "$postcss"}}`;
   `npm audit fix` also updated `sharp`. Re-check the override when upgrading next.
6. Added tests: paid-request protocol with fake paid provider (reserve before execute, zero-dollar/unknown-pricing/
   allow_remote blocks send no request, no paid request after exhaustion, mutation/validation categories ledgered),
   holdout isolation, export secret hygiene.

## 4. Reviewed, no change needed
- Fitness (PRD 9): zero/invalid/NaN denominators disable the term and renormalise weights; candidate cost
  unavailable falls back to token term; `Qmin = max(0.95*Q0, absolute)`; no-objective is flagged.
- Budget (PRD 20): retries use category `retry`; failed requests release the reservation.

## 5. Findings open / residual risks
- **Provider billing discrepancies:** ledger reconciles with provider-reported or estimated cost; the invoice may differ.
- **In-flight requests:** concurrent/in-flight paid requests and failed or timed-out paid requests (released without
  cost, though a provider might still bill) mean the budget cap is conservative but not an absolute guarantee.
- No authentication on loopback binds (by design); any local process can call the API.
- Rate limiting covers only POST create endpoints and is in-memory, per process, keyed by client IP.
- Redaction matches known env secret values (len >= 8) and credential-like key names; it cannot detect secrets of
  unknown format embedded in free text.
- Tools are an in-process allow-list, not an OS sandbox; adding powerful tools later requires a real sandbox.
- Running `pytest tests/unit tests/integration` in a single invocation fails with a `conftest` module name clash
  (pre-existing); run the directories separately (coverage above uses `--cov-append`).
- bandit low-severity findings (11) not triaged individually.
- Optional `litellm` extra not installed or scanned here (pinned to 1.113.2 per pyproject).
