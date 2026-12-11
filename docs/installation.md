# Installation Guide

EvoTune runs on standard CPU-only machines with no dedicated GPU, no cloud account, and no paid API keys required. The built-in `mock` provider works immediately after installation.

> **Repository publication status:** EvoTune is currently a local repository preparing for release candidate `v0.1.0`. The proposed GitHub URL (`https://github.com/manaed-ai/evotune.git`) is **not yet published**; see [PUBLISHING.md](PUBLISHING.md). If you already have a local checkout, start from that directory.

---

## System Requirements

- **Operating system:** Linux, macOS, or Windows (tested on Linux x86_64)
- **CPU:** Multi-core CPU (tested on 8 logical vCPUs; 4-core CPU target — see [cpu_performance.md](cpu_performance.md))
- **Memory:** 8 GB RAM minimum target, 16 GB RAM recommended (tested on 15.6 GiB RAM)
- **GPU:** Not required for core optimisation
- **Software (native install):**
  - Python **3.11+** (tested on Python 3.13)
  - Node.js **20+** and `npm` (tested on Node.js 24) — required only for the web dashboard

---

## Method 1: Native Python + Node.js Installation (Tested, Recommended)

### 1. Create a Python virtual environment and install EvoTune

From the repository root:

```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install .
```

For development and running tests, install in editable mode with the `dev` extra:

```bash
.venv/bin/pip install -e ".[dev]"
```

Verify the CLI and backend entry points are available:

```bash
.venv/bin/evotune engines
```

### 2. Install dashboard dependencies (optional if using CLI/SDK only)

```bash
npm --prefix dashboard ci
```

### 3. Configure environment variables

Copy the example environment file:

```bash
cp .env.example .env
```

Default localhost settings require no API keys or secrets. See [.env.example](../.env.example) for all supported variables.

### 4. Launch EvoTune locally

#### Option A: Start both backend and dashboard with the dev script

```bash
./scripts/start_dev.sh
```

This starts:
- **Backend API:** `http://127.0.0.1:8000`
- **API documentation (OpenAPI / Swagger UI):** `http://127.0.0.1:8000/docs`
- **Dashboard (dev mode):** `http://127.0.0.1:3000`

#### Option B: Run backend and production-built dashboard separately

Terminal 1 (backend):

```bash
mkdir -p data
EVOTUNE_HOST=127.0.0.1 EVOTUNE_PORT=8000 \
  EVOTUNE_DB_URL="sqlite:///./data/evotune.db" \
  EVOTUNE_CORS_ORIGINS="http://localhost:3000,http://127.0.0.1:3000" \
  .venv/bin/evotune-api
```

Terminal 2 (dashboard):

```bash
NEXT_PUBLIC_EVOTUNE_API="http://127.0.0.1:8000" npm --prefix dashboard run build
npm --prefix dashboard run start
```

Verify the backend health endpoint:

```bash
curl -s http://127.0.0.1:8000/health
# {"status":"ok","version":"0.1.0","db":"ok"}
```

---

## Optional Python Extras

Core EvoTune installs only lightweight, CPU-native dependencies (`pydantic`, `pyyaml`, `numpy`, `fastapi`, `uvicorn`, `sqlalchemy`, `alembic`, `httpx`).

```bash
# Optional remote paid model provider (pinned to litellm==1.113.2)
# Review the 2026 LiteLLM supply-chain advisory in docs/providers.md before installing.
.venv/bin/pip install ".[litellm]"

# Optional continuous optimisation library (not required by MVP engines)
.venv/bin/pip install ".[nevergrad]"
```

---

## Local Model Providers (Optional)

You do **not** need to download any models to evaluate EvoTune with the `mock` provider.
To run experiments against real local models on CPU (such as `qwen2.5:0.5b` or `qwen2.5:1.5b` via Ollama, or `llama.cpp`), follow [providers.md](providers.md).

---

## Method 2: Docker Compose Installation (Untested)

> **Status: UNTESTED.** Docker is not installed on the EvoTune build and verification host, so `docker-compose.yml`, `docker/api.Dockerfile`, and `docker/dashboard.Dockerfile` have **not** been built or executed end-to-end yet. Treat Docker support as untested until verified in your own Docker environment.

### Steps (untested)

1. Copy `.env.example` to `.env`:

   ```bash
   cp .env.example .env
   ```

2. Set a strong local value for `EVOTUNE_API_KEY` in `.env` (required because the API container binds `EVOTUNE_HOST=0.0.0.0` for port forwarding, and EvoTune enforces `EVOTUNE_API_KEY` on non-local hosts):

   ```bash
   EVOTUNE_API_KEY=change-me-to-a-local-random-key
   ```

3. Build and start the services:

   ```bash
   docker compose up --build
   ```

4. Target local URLs (bound to `127.0.0.1` on the host):
   - **Dashboard:** `http://localhost:3000`
   - **API:** `http://localhost:8000`
   - **OpenAPI docs:** `http://localhost:8000/docs`

> Note: When `EVOTUNE_API_KEY` is enabled, include the `X-API-Key` header in direct API requests (or configure it in the dashboard Settings page).

---

## Verifying Your Installation

```bash
# Run unit and integration tests (no network or API keys required)
.venv/bin/pytest tests/unit tests/integration

# Run the standalone SDK quickstart (writes optimized.yaml)
.venv/bin/python examples/quickstart.py
```
