# EvoTune Dashboard `data-testid` Reference

Stable `data-testid` attributes intended for automated E2E tests (Playwright / Cypress).

## Global Shell & Navigation
| `data-testid` | Element |
|---|---|
| `nav-overview` | Sidebar link to `/` |
| `nav-new-experiment` | Sidebar link to `/experiments/new` |
| `nav-experiments` | Sidebar link to `/experiments` |
| `nav-datasets` | Sidebar link to `/datasets` |
| `nav-models` | Sidebar link to `/models` |
| `nav-results` | Sidebar link to `/results` |
| `nav-integrations` | Sidebar link to `/integrations` |
| `nav-settings` | Sidebar link to `/settings` |
| `nav-documentation` | Sidebar link to `/docs` |
| `nav-savings-calculator` | Sidebar link to `/savings` |
| `theme-toggle` | Light/dark mode toggle button |
| `api-offline-banner` | Friendly banner shown when backend `/health` is unreachable |

## New Experiment Wizard (`/experiments/new`)

### Global Wizard Controls
| `data-testid` | Element |
|---|---|
| `wizard-advanced-toggle` | Switch toggling Advanced configuration controls |
| `wizard-step-1` … `wizard-step-9` | Step indicator buttons for Steps 1–9 |
| `wizard-panel-step-1` … `wizard-panel-step-9` | Active step card container |
| `wizard-step-error` | Inline validation alert for the current step |
| `wizard-back` | Back button |
| `wizard-next` | Next button (Steps 1–8) |
| `wizard-start` | Start Experiment button (Step 9: `POST /v1/experiments` then `POST /start`) |
| `wizard-submit-error` | API error banner on Step 9 |

### Step 1 — Engine
| `data-testid` | Element |
|---|---|
| `wizard-experiment-name` | Experiment name text input |
| `wizard-engine-prompt` | Select `prompt` engine button |
| `wizard-engine-agent` | Select `agent` engine button |
| `wizard-engine-model` | Select `model` engine button |
| `wizard-engine-flow` | Select `flow` engine button |
| `wizard-engine-swarm` | Select `swarm` engine button |

### Step 2 — Provider & Model
| `data-testid` | Element |
|---|---|
| `wizard-provider-select` | Provider dropdown (populated from `/v1/providers`) |
| `wizard-model-select` | Model dropdown (when provider lists models) |
| `wizard-model-input` | Model text input fallback (when provider returns no model list) |
| `wizard-allow-remote` | Allow remote API requests switch (shown for non-local providers) |
| `wizard-temperature` | Advanced: generation temperature input |
| `wizard-top-p` | Advanced: generation top-p input |
| `wizard-gen-max-tokens` | Advanced: generation max output tokens input |

### Step 3 — Baseline Configuration
| `data-testid` | Element |
|---|---|
| `wizard-baseline-textarea` | System prompt (for `prompt`) or JSON/YAML config textarea |
| `wizard-baseline-file` | File upload input for baseline config |

### Step 4 — Evaluation Dataset
| `data-testid` | Element |
|---|---|
| `wizard-dataset-select` | Existing dataset dropdown (from `/v1/datasets`) |
| `wizard-dataset-upload-name` | Optional name input for new dataset upload |
| `wizard-dataset-file` | File input for JSONL/JSON/YAML dataset upload |
| `wizard-dataset-upload-btn` | Upload & select button (`POST /v1/datasets` multipart) |
| `wizard-scorer-select` | Advanced: quality scorer dropdown |
| `wizard-holdout-fraction` | Advanced: holdout split fraction input |
| `wizard-holdout-dataset-select` | Advanced: explicit holdout dataset dropdown |

### Step 5 — Optimisation Objectives
| `data-testid` | Element |
|---|---|
| `wizard-objectives-slider` | Linked range slider balancing token vs cost weights |
| `wizard-weight-token` | Token efficiency weight numeric input |
| `wizard-weight-cost` | Cost efficiency weight numeric input |
| `wizard-population-size` | Advanced: population size input |
| `wizard-generations` | Advanced: generations count input |
| `wizard-elite-count` | Advanced: elite count input |
| `wizard-seed` | Advanced: deterministic random seed input |
| `wizard-mutation-prob` | Advanced: mutation probability input |
| `wizard-crossover-prob` | Advanced: crossover probability input |
| `wizard-tournament-size` | Advanced: tournament size input |
| `wizard-early-stopping` | Advanced: early stopping patience input |
| `wizard-llm-mutation` | Advanced: LLM-assisted mutation switch |

### Step 6 — Quality & Safety Constraints
| `data-testid` | Element |
|---|---|
| `wizard-min-quality-retention` | Minimum quality retention numeric input |
| `wizard-must-keep` | Mandatory lines textarea (newline-separated) |
| `wizard-min-quality-absolute` | Advanced: minimum absolute quality input |
| `wizard-tool-allowlist` | Advanced: tool allowlist textarea |
| `wizard-allowed-models` | Advanced: allowed models textarea |
| `wizard-mandatory-nodes` | Advanced: mandatory flow nodes textarea |

### Step 7 — Execution Budget
| `data-testid` | Element |
|---|---|
| `wizard-budget-max-cost` | Max cost USD input (default `0`) |
| `wizard-budget-max-tokens` | Max total tokens input |
| `wizard-budget-max-runtime` | Max runtime seconds input |
| `wizard-budget-max-calls` | Advanced: max model calls input |

### Step 8 — Review
| `data-testid` | Element |
|---|---|
| `wizard-review-summary` | Structured configuration summary `<dl>` |
| `wizard-toggle-raw-json` | Toggle raw API JSON payload preview |

## Live Experiment View (`/experiments/[id]`)
| `data-testid` | Element |
|---|---|
| `live-status-badge` | Experiment status badge |
| `live-stop-btn` | Stop button (`POST /v1/experiments/{id}/stop`) |
| `live-resume-btn` | Resume button (`POST /v1/experiments/{id}/resume`) |
| `live-results-link` | Link to `/experiments/[id]/results` |
| `live-population-table` | Candidate population table |
| `live-events-log` | Streaming experiment event log container |

## Results Page (`/experiments/[id]/results`)
| `data-testid` | Element |
|---|---|
| `export-json-btn` | Download JSON export (`GET /export?format=json`) |
| `export-yaml-btn` | Download YAML export (`GET /export?format=yaml`) |
| `export-csv-btn` | Download CSV metrics |
| `export-md-btn` | Download Markdown report (`GET /report?format=md`) |
| `results-config-diff` | Original vs optimised configuration diff container |

## Savings Calculator (`/savings`)
| `data-testid` | Element |
|---|---|
| `savings-experiment-select` | Experiment selector to prefill measured per-request costs |
| `savings-monthly-requests` | Monthly request volume input |
| `savings-baseline-cost` | Baseline cost per request input |
| `savings-optimised-cost` | Optimised cost per request input |
| `savings-opt-expenditure` | One-time optimisation expenditure input |
| `savings-maintenance` | Recurring monthly maintenance input |
| `savings-duration` | Expected deployment duration (months) input |
| `savings-payback-value` | Calculated payback period (or `"No payback"`) |
