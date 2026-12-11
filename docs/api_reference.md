# REST API Reference

EvoTune exposes a JSON REST API powered by FastAPI (`evotune/api/main.py` and `evotune/api/routes/`).

- **Default base URL:** `http://127.0.0.1:8000`
- **Interactive OpenAPI / Swagger UI:** `http://127.0.0.1:8000/docs`
- **OpenAPI JSON schema:** `http://127.0.0.1:8000/openapi.json`
- **IDs & timestamps:** UUID4 strings and ISO-8601 UTC timestamps.

---

## Authentication, CORS & Rate Limiting

- **Authentication:** If `EVOTUNE_API_KEY` is set (mandatory when `EVOTUNE_HOST` is non-local), every request must include:
  ```http
  X-API-Key: <your-api-key>
  ```
  Missing or invalid keys return HTTP `401`.
- **CORS:** Restricted to explicit comma-separated origins in `EVOTUNE_CORS_ORIGINS` (default `http://localhost:3000`; wildcard `*` is rejected at startup). Allowed methods: `GET`, `POST`, `DELETE`. Allowed headers: `Content-Type`, `X-API-Key`.
- **Rate limiting:** Sliding-window limit (`EVOTUNE_RATE_LIMIT_PER_MINUTE`, default `60`/minute per client) on `POST /v1/datasets` and `POST /v1/experiments`. Exceeding the limit returns HTTP `429` with `Retry-After: 60`.
- **Upload limit:** Streaming body size capped by `EVOTUNE_MAX_UPLOAD_MB` (default `5` MB). Oversized uploads return HTTP `413`.

---

## Error Format

All non-2xx responses use a consistent JSON envelope:

```json
{
  "error": {
    "code": "not_found | conflict | validation_error | unauthorized | rate_limited | payload_too_large | http_error | internal",
    "message": "Human-readable error message",
    "details": null
  }
}
```

| HTTP Status | Meaning |
| :--- | :--- |
| `401` | Missing or invalid `X-API-Key` |
| `404` | Experiment or dataset not found |
| `409` | Invalid experiment state transition, non-resumable experiment, or output not yet available |
| `413` | Uploaded dataset exceeds `EVOTUNE_MAX_UPLOAD_MB` |
| `422` | Schema validation error, unknown keys (`extra="forbid"`), disallowed credentials, or invalid baseline/provider |
| `429` | Rate limit exceeded on `POST /v1/datasets` or `POST /v1/experiments` |
| `500` | Unhandled internal error (stack traces and secrets are never exposed) |

---

## Endpoints

### Catalog & Health (`evotune/api/routes/catalog.py`)

| Method | Path | Success | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | `200` | Runs `SELECT 1` against SQLite and returns `{"status": "ok", "version": "0.1.0", "db": "ok"}`. |
| `GET` | `/v1/engines` | `200` | Lists available optimisation engines with `name`, `description`, `experimental`, and `priority` (`P0` or `P1`). |
| `GET` | `/v1/providers` | `200` | Lists registered providers (`mock`, `ollama`, `llamacpp`, `openai_compat`, `litellm`) with availability probes, `is_paid`, `local`, capabilities, and discovered/priced models (redacted). |

### Datasets (`evotune/api/routes/datasets.py`)

| Method | Path | Success | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/v1/datasets` | `201` | Upload a dataset as `application/json` (`{"name", "records": [{"id"?, "input", "expected", "metadata"?}], "split"?, "holdout_fraction"?, "seed"?}`) or `multipart/form-data` (`file`, `name`, optional `split` (`dev`\|`holdout`), optional `holdout_fraction`, optional `seed`). Supported file extensions: `.jsonl`, `.csv`, `.json`, `.yaml`, `.yml`. YAML aliases are rejected. |
| `GET` | `/v1/datasets` | `200` | List stored datasets ordered newest-first. Query params: `limit` (`1..1000`, default `50`), `offset` (`>=0`, default `0`). Returns `{"items": [Dataset], "total": int}`. |

> Note: Specify either `split` or `holdout_fraction`, not both. Datasets containing values matching configured environment credentials are rejected with HTTP `422`.

### Experiments (`evotune/api/routes/experiments.py`)

| Method | Path | Success | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/v1/experiments` | `201` | Create a new `draft` experiment from an `ExperimentConfig` payload (must use `dataset_id`; CLI-only `dataset_path` / `holdout_dataset_path` are excluded). Validates provider access, scorer, baseline config, and dataset compatibility. |
| `GET` | `/v1/experiments` | `200` | List experiment summaries. Query params: `status`, `engine`, `limit` (`1..1000`, default `50`), `offset` (`>=0`, default `0`). Returns `{"items": [ExperimentSummary], "total": int}`. |
| `GET` | `/v1/experiments/{experiment_id}` | `200` | Return full experiment details including `config`, `status`, `stop_reason`, `error`, `current_generation`, `comparison`, and `notes`. |
| `POST` | `/v1/experiments/{experiment_id}/start` | `202` | Transition a `draft` experiment to `queued` and wake the background scheduler. Non-`draft` experiments return `409`. |
| `POST` | `/v1/experiments/{experiment_id}/stop` | `202` | Stop a `queued` experiment immediately (`stopped`) or request graceful halt of a `running` experiment (`stopping`). Other states return `409`. |
| `POST` | `/v1/experiments/{experiment_id}/resume` | `202` | Resume a `stopped`, `budget_exhausted`, or checkpointed `failed` experiment into `queued`. Optional JSON body: `{"budget": {...}}`. When `budget_exhausted`, the exhausted resource limit must be strictly increased before resuming. |
| `DELETE` | `/v1/experiments/{experiment_id}` | `204` | Delete an experiment and its cascaded records. Active experiments (`queued`, `running`, `stopping`) return `409` and must be stopped first. |
| `GET` | `/v1/experiments/{experiment_id}/metrics` | `200` | Return baseline metrics, fitness parameters, per-generation statistics, dev/holdout comparison, budget ledger expenditure by category, and evaluation cache stats. |
| `GET` | `/v1/experiments/{experiment_id}/candidates` | `200` | Paginated list of candidates with `config` and evaluation stats. Query params: `generation` (`>=0`), `status` (`pending`\|`invalid`\|`evaluated`\|`rejected`\|`error`), `feasible` (`bool`), `sort` (`fitness`\|`generation`, default `fitness`), `limit` (`1..1000`, default `50`), `offset` (`>=0`, default `0`). |
| `GET` | `/v1/experiments/{experiment_id}/events` | `200` | Poll ordered experiment lifecycle events. Query params: `after_seq` (`>=0`, default `0`, alias `after`), `limit` (`1..1000`, default `100`). Returns `{"items": [Event], "last_seq": int}`. |
| `GET` | `/v1/experiments/{experiment_id}/export` | `200` | Download persisted experiment export artifact. Query param: `format` (`json`\|`yaml`\|`csv`, default `json`). Returns `409` if results are not yet available. |
| `GET` | `/v1/experiments/{experiment_id}/report` | `200` | Download full experiment report. Query param: `format` (`md`\|`json`, default `md`). `md` returns `text/markdown`; `json` returns `ExperimentResult` JSON with all ordered `events`. |

---

## Example `curl` Workflow (Local Mock Provider)

```bash
# 1. Check health
curl -s http://127.0.0.1:8000/health

# 2. Upload a synthetic dataset
DS_ID=$(curl -s -X POST http://127.0.0.1:8000/v1/datasets \
  -F "name=support-dev" \
  -F "file=@examples/customer_support/dev.jsonl" | .venv/bin/python -c "import sys,json; print(json.load(sys.stdin)['id'])")

# 3. Create a draft EvoPrompt experiment
EXP_ID=$(curl -s -X POST http://127.0.0.1:8000/v1/experiments \
  -H "Content-Type: application/json" \
  -d "{
    \"name\": \"API quick test\",
    \"engine\": \"prompt\",
    \"provider\": \"mock\",
    \"model\": \"mock-small\",
    \"dataset_id\": \"$DS_ID\",
    \"baseline\": {
      \"system_prompt\": \"Please answer politely.\nIf the message mentions \\\"refund\\\", answer \\\"billing\\\".\nOtherwise answer \\\"general\\\".\"
    },
    \"population_size\": 4,
    \"generations\": 3,
    \"evaluator\": {\"scorer\": \"classification\"},
    \"budget\": {\"max_cost_usd\": 0, \"max_total_tokens\": 50000}
  }" | .venv/bin/python -c "import sys,json; print(json.load(sys.stdin)['id'])")

# 4. Start the experiment
curl -s -X POST "http://127.0.0.1:8000/v1/experiments/$EXP_ID/start"

# 5. Poll status and download Markdown report once completed
curl -s "http://127.0.0.1:8000/v1/experiments/$EXP_ID"
curl -s "http://127.0.0.1:8000/v1/experiments/$EXP_ID/report?format=md"
```

For full JSON payload shapes and state transition rules, see [ARCHITECTURE.md](../ARCHITECTURE.md) and the live OpenAPI UI at `/docs`.
