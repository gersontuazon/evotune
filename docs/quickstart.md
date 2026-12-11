# Quick-Start Guide

Run your first deterministic EvoTune optimisation experiment in under two minutes with zero API keys, no model downloads, and no GPU.

---

## Option 1: Command-Line Interface (CLI)

Run the synthetic customer-support prompt optimisation example using the built-in `mock` provider:

```bash
.venv/bin/evotune run examples/customer_support/config.yaml --out /tmp/evotune_quickstart
```

You can also invoke the CLI via `python -m`:

```bash
.venv/bin/python -m evotune.cli run examples/customer_support/config.yaml --out /tmp/evotune_quickstart
```

This evaluates the baseline prompt from `examples/customer_support/baseline.yaml` against `examples/customer_support/dev.jsonl`, runs EvoPrompt evolution for up to 10 generations, validates the best candidate on the unseen `holdout.jsonl` split, and writes outputs to `/tmp/evotune_quickstart/`:

- `report.md` — Markdown comparison report (baseline vs. best on dev and holdout)
- `export.json` / `export.yaml` — exported winning configuration
- `metrics.csv` — per-generation progress table

To list available engines:

```bash
.venv/bin/evotune engines
```

---

## Option 2: Python SDK (In-Process, No Server Needed)

Run the included SDK example script (`examples/quickstart.py`):

```bash
.venv/bin/python examples/quickstart.py
```

Here is what `examples/quickstart.py` executes:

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
    experiment.run()
    experiment.report()
    experiment.export("optimized.yaml")
```

This creates a local SQLite database (default `data/evotune.db`), runs the experiment, prints the Markdown report, and writes `optimized.yaml`.

---

## Option 3: Web Dashboard

1. Start the backend API and dashboard together:

   ```bash
   ./scripts/start_dev.sh
   ```

2. Open `http://127.0.0.1:3000` in your browser.
3. Click **Datasets** and upload `examples/customer_support/dev.jsonl` (and optionally `holdout.jsonl`).
4. Click **New Experiment**, choose **EvoPrompt** (`prompt`), select the **mock** provider (`mock-small`), pick your dataset, paste or upload a baseline prompt, keep `budget.max_cost_usd = 0`, and launch.
5. Watch live generation progress, then open **Results** to inspect dev/holdout metrics and export the winning configuration as JSON, YAML, CSV, or Markdown.

---

## Next Steps

- Non-technical walkthrough with screenshots: [user_guide.md](user_guide.md)
- Connect a real local model (Ollama / llama.cpp) or opt-in remote model: [providers.md](providers.md)
- Explore the REST API at `http://127.0.0.1:8000/docs` or read [api_reference.md](api_reference.md)
- Reproduce the scientific benchmarks: [benchmark_methodology.md](benchmark_methodology.md)
