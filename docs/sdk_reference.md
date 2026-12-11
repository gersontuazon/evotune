# Python SDK Reference

EvoTune provides a synchronous Python SDK in `evotune.sdk` (also exported lazily as `from evotune import EvoTune`). It supports both **in-process mode** (runs the FastAPI app and SQLite database locally with no external server) and **remote REST mode** (connects to a running `evotune-api` server over HTTP).

---

## Installation

```bash
pip install .
```

Import the client:

```python
from evotune import EvoTune
from evotune.sdk import EvoTuneError, Experiment
```

---

## `EvoTune` Client

```python
EvoTune(
    provider: str,
    model: str,
    device: str = "cpu",
    base_url: str | None = None,
    *,
    api_key: str | None = None,
)
```

### Parameters
- `provider`: Provider name (`"mock"`, `"ollama"`, `"llamacpp"`, `"openai_compat"`, or `"litellm"`).
- `model`: Model identifier supported by the chosen provider (e.g. `"mock-small"`, `"qwen2.5:1.5b"`).
- `device`: Execution device. Only `"cpu"` is currently supported; passing another value raises `ValueError`.
- `base_url`:
  - `None` (default): Runs EvoTune in-process via ASGI transport (`httpx.ASGITransport`) with full SQLite persistence and scheduler lifecycle.
  - `"http://127.0.0.1:8000"` (or another server URL): Connects over HTTP using `httpx.Client`.
- `api_key`: Optional API key sent as `X-API-Key`. If omitted (`None`), reads `EVOTUNE_API_KEY` from the environment if present.

Use `EvoTune` as a context manager (`with EvoTune(...) as evo:`) or call `evo.close()` explicitly when finished so background scheduler threads and HTTP clients shut down cleanly.

### `EvoTune.optimize(...)`

```python
experiment = evo.optimize(
    engine: str,
    target: dict | str | os.PathLike,
    dataset: str | os.PathLike,
    population: int = 8,
    generations: int = 10,
    objectives: dict | None = None,
    constraints: dict | None = None,
    budget_usd: float = 0.0,
    *,
    holdout_dataset: str | os.PathLike | None = None,
    **options,
) -> Experiment
```

- `engine`: `"prompt"`, `"agent"`, `"model"`, `"flow"`, or `"swarm"` (experimental).
- `target`: Baseline configuration dictionary or path to a YAML file (loaded via `yaml.safe_load`).
- `dataset`: Path to a local dataset file (`.jsonl`, `.csv`, `.json`, `.yaml`, `.yml`) — automatically uploaded via `POST /v1/datasets` — **or** an existing dataset UUID string.
- `holdout_dataset`: Optional separate holdout dataset file path or UUID. When omitted, EvoTune splits a holdout fraction from `dataset` automatically (`holdout_fraction` defaults to `0.3`).
- `population`, `generations`: Population size and maximum generations (`elite_count` defaults to `min(2, population - 1)` unless passed in `options`).
- `objectives`: e.g. `{"token_efficiency": 0.5, "cost_efficiency": 0.5}`.
- `constraints`: e.g. `{"minimum_quality_retention": 0.95, "must_keep": [...]}`.
- `budget_usd`: Sets `budget.max_cost_usd`. Additional budget fields (e.g. `max_total_tokens`, `max_model_calls`, `max_runtime_seconds`) can be passed via `budget={...}` in `**options`.
- `**options`: Forwarded into the `ExperimentConfig` payload (for example `name`, `seed`, `evaluator={"scorer": "classification"}`, `allow_remote=True`, `generation_params={...}`, `provider_options={...}`).

Returns an `Experiment` handle in `draft` status.

---

## `Experiment` Handle

| Method / Property | Description |
| :--- | :--- |
| `experiment.id` | UUID string of the created experiment. |
| `experiment.status() -> dict` | Fetches `GET /v1/experiments/{id}` and returns the experiment JSON dictionary. |
| `experiment.run() -> dict` | Starts a `draft` experiment (`POST /start`), polls until it leaves `queued`/`running`/`stopping`, and returns the final experiment JSON dictionary. |
| `experiment.report() -> str` | Fetches the Markdown report (`GET /report`), prints it to stdout, and returns the Markdown text. |
| `experiment.export(path) -> Path` | Downloads the exported artifact (`GET /export?format=...`) to `path` and returns a `pathlib.Path`. Supported extensions: `.yaml`, `.yml`, `.json`, `.csv`. |

---

## Error Handling (`EvoTuneError`)

Non-2xx API responses raise `evotune.sdk.EvoTuneError(RuntimeError)` with:
- `err.status_code`: HTTP status integer
- `err.error`: Error dictionary from the API (`{"code", "message", "details"}`)

---

## Complete Examples

### 1. In-process mock optimisation (from `examples/quickstart.py`)

```python
from pathlib import Path
from evotune import EvoTune

example = Path("examples/customer_support")
with EvoTune(provider="mock", model="mock-small", device="cpu") as evo:
    experiment = evo.optimize(
        engine="prompt",
        target=example / "baseline.yaml",
        dataset=example / "dev.jsonl",
        population=8,
        generations=10,
        objectives={"token_efficiency": 0.5, "cost_efficiency": 0.5},
        constraints={"minimum_quality_retention": 0.95},
        budget_usd=0.00,
        evaluator={"scorer": "classification"},
    )
    result = experiment.run()
    print("Final status:", result["status"])
    experiment.report()
    experiment.export("optimized.yaml")
```

### 2. Connecting to a running EvoTune API server

```python
from evotune import EvoTune

with EvoTune(
    provider="mock",
    model="mock-small",
    base_url="http://127.0.0.1:8000",
    api_key=None,  # or pass key / set EVOTUNE_API_KEY
) as evo:
    exp = evo.optimize(
        engine="prompt",
        target={"system_prompt": "Be polite.\nIf the message mentions \"refund\", answer \"billing\".\nOtherwise answer \"general\"."},
        dataset="examples/customer_support/dev.jsonl",
        holdout_dataset="examples/customer_support/holdout.jsonl",
        population=6,
        generations=5,
        evaluator={"scorer": "classification"},
    )
    exp.run()
    exp.export("optimized.json")
```
