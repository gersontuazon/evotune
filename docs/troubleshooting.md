# Troubleshooting Guide

Common setup, runtime, and provider issues observed in EvoTune v0.1.0-rc and how to resolve them.

---

## Backend API Startup Errors

### `RuntimeError: EVOTUNE_API_KEY is required for a non-local EVOTUNE_HOST`
- **Cause:** `EVOTUNE_HOST` is set to a non-loopback address (for example `0.0.0.0` in Docker or a LAN IP) without `EVOTUNE_API_KEY`.
- **Fix:** Either bind locally (`EVOTUNE_HOST=127.0.0.1`) or set `EVOTUNE_API_KEY` in your environment / `.env` file and pass `X-API-Key: <key>` on every request.

### `RuntimeError: EVOTUNE_CORS_ORIGINS requires explicit origins`
- **Cause:** `EVOTUNE_CORS_ORIGINS` contains `*`. Wildcard CORS is forbidden by EvoTune's security policy (`evotune/api/main.py`).
- **Fix:** Specify explicit comma-separated origins, e.g. `EVOTUNE_CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000`.

### HTTP 401 `unauthorized` on API or `/health` requests
- **Cause:** `EVOTUNE_API_KEY` is set in the server environment, and the caller omitted or sent a wrong `X-API-Key` header.
- **Fix:** Send `-H "X-API-Key: $EVOTUNE_API_KEY"` with `curl`, pass `api_key=...` (or export `EVOTUNE_API_KEY`) for the Python SDK, or set the key in the dashboard **Settings** page.

### HTTP 413 `payload_too_large` when uploading a dataset
- **Cause:** Dataset exceeds `EVOTUNE_MAX_UPLOAD_MB` (default `5` MB).
- **Fix:** Reduce dataset size or raise `EVOTUNE_MAX_UPLOAD_MB` in `.env` and restart the API.

### HTTP 429 `rate_limited`
- **Cause:** More than `EVOTUNE_RATE_LIMIT_PER_MINUTE` (default `60`) `POST /v1/datasets` or `POST /v1/experiments` calls from the same client within 60 seconds.
- **Fix:** Wait for `Retry-After` (60s) or increase `EVOTUNE_RATE_LIMIT_PER_MINUTE` for trusted local batch scripts.

---

## Experiment Validation & Execution Issues

### Experiment rejected: `Paid providers require max_cost_usd > 0` or `Remote providers require allow_remote=true`
- **Cause:** Paid or non-local providers (such as `litellm` or remote `openai_compat` endpoints) are blocked by default unless explicitly opted in.
- **Fix:** Set `"allow_remote": true` and a positive `"budget": {"max_cost_usd": 1.0}` (and ensure the model has a price entry in `evotune/providers/pricing.yaml` for `litellm`).

### Experiment rejected: `Configure provider credentials through environment variables`
- **Cause:** The request body included a credential-like key (`api_key`, `password`, `secret`, `token`, etc.), embedded URL credentials (`user:pass@host`), or a value matching a configured environment secret.
- **Fix:** Remove secrets from JSON/YAML payloads and datasets; provide credentials strictly via environment variables.

### Experiment stops with `budget_exhausted` and refuses to resume
- **Cause:** Resuming a `budget_exhausted` experiment requires raising the specific exhausted limit (`max_cost_usd`, `max_total_tokens`, `max_model_calls`, or `max_runtime_seconds`).
- **Fix:** Send `POST /v1/experiments/{id}/resume` with an increased `budget` field (for example `{"budget": {"max_total_tokens": 100000}}`).

### Mock provider scores `0.000` on `structured_extraction`
- **Cause:** Expected limitation of `MockProvider`. The deterministic mock only emits `{"answer": "<label>"}` when JSON is requested and cannot copy arbitrary extraction fields from inputs.
- **Fix:** Use a real local model (e.g., Ollama with `qwen2.5:0.5b` or `qwen2.5:1.5b`) for structured JSON extraction benchmarks.

---

## Provider Issues

### `ollama pull` fails behind a proxy or restricted network
- **Cause:** In some proxy environments, Ollama's registry redirect resolves to a non-public IP or fails TLS/routing (this occurred on the EvoTune build box; see `DECISIONS.md` D008).
- **Fix:** Download an official GGUF model file manually (e.g., from Hugging Face) and register it locally using `ollama create` with a `Modelfile`. Exact steps are documented in [providers.md](providers.md#ollama-gguf-import-fallback).

### Provider shows `available: false` in `/v1/providers`
- **Ollama:** Confirm `ollama serve` is running and `curl http://127.0.0.1:11434/api/tags` succeeds. Check `OLLAMA_HOST`.
- **llama.cpp:** Confirm `llama-server` is running and `curl http://127.0.0.1:8080/health` returns `{"status": "ok"}`. Check `LLAMACPP_HOST`.
- **LiteLLM:** Confirm you installed the optional extra (`pip install ".[litellm]"`).

---

## Dashboard & Testing Issues

### Dashboard shows API offline / CORS error
- Check that the backend is running (`curl http://127.0.0.1:8000/health`).
- Confirm `NEXT_PUBLIC_EVOTUNE_API` points to the backend URL and that the browser origin (`http://localhost:3000` or `http://127.0.0.1:3000`) is listed in `EVOTUNE_CORS_ORIGINS`.

### Playwright E2E tests fail to launch browser
- Install Chromium for Playwright:

  ```bash
  .venv/bin/playwright install chromium
  ```

### Docker Compose issues
- Reminder: Docker Compose (`docker-compose.yml`, `docker/api.Dockerfile`, `docker/dashboard.Dockerfile`) is **untested** because Docker is not installed on the build box. If you encounter container build or networking issues, prefer the tested native Python + Node.js installation in [installation.md](installation.md).
