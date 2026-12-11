# User Guide

This guide explains how to use the EvoTune web dashboard without writing code. Every screenshot below was captured from the running EvoTune v0.1.0-rc application using synthetic data and the deterministic `mock` provider.

---

## What EvoTune Helps You Do

When you use an AI model for tasks like customer-support classification, structured extraction, or multi-step workflows, verbose prompts and uncalibrated settings consume unnecessary tokens and budget.

EvoTune tests small, controlled variations of your prompt, agent settings, model inference settings, or workflow over an evaluation dataset, keeps only variations that preserve your required task quality, and validates the winner on held-out examples it never saw during search.

- **EvoTune optimises:** prompts (`EvoPrompt`), agent configs (`EvoAgent`), model inference parameters (`EvoModel`), workflow graphs (`EvoFlow`), and experimental multi-agent setups (`EvoSwarm`, experimental).
- **EvoTune does not:** fine-tune or modify model neural network weights, auto-deploy changes to production, or spend paid API money without explicit opt-in and a budget ceiling.

---

## 1. Overview Dashboard

Open `http://127.0.0.1:3000` after starting EvoTune (`./scripts/start_dev.sh`).

The **Overview** page shows backend health, total experiments, datasets, provider availability, and recent experiment outcomes. Use the theme toggle in the header to switch between light and dark mode.

![EvoTune Overview (Light Mode)](screenshots/overview.png)

![EvoTune Overview (Dark Mode)](screenshots/overview_dark.png)

The interface also adapts to smaller screens:

![EvoTune Mobile Overview](screenshots/mobile_overview.png)

---

## 2. Managing Datasets

Navigate to **Datasets** in the sidebar to upload evaluation examples.

- Supported file formats: `.jsonl`, `.csv`, `.json`, `.yaml`, `.yml` (up to `EVOTUNE_MAX_UPLOAD_MB`, default 5 MB).
- Each record has an `input` and an `expected` value (plus optional `id` and `metadata`).
- You can either upload separate **dev** and **holdout** datasets, or upload one dataset and let EvoTune split a holdout fraction automatically (default 30%).
- **Privacy reminder:** Only upload synthetic or non-sensitive data when testing, and never include credentials or secrets in dataset files.

![Datasets Management View](screenshots/datasets.png)

---

## 3. Checking Models & Providers

Navigate to **Models** in the sidebar to see which providers are currently reachable:

- **mock:** Always available, free, deterministic, and offline — ideal for learning the interface and testing configurations.
- **ollama:** Local CPU/GPU model server (requires Ollama running locally with downloaded models; see [providers.md](providers.md)).
- **llamacpp / openai_compat:** Experimental local/self-hosted HTTP adapters.
- **litellm:** Optional paid remote provider; requires explicit opt-in (`allow_remote`), a positive USD budget limit, and environment API keys.

![Models and Providers View](screenshots/models.png)

---

## 4. Creating an Experiment (Guided Wizard)

Click **New Experiment** in the sidebar to launch the step-by-step wizard:

1. **Choose an optimisation engine:**
   - **EvoPrompt (`prompt`):** Shorten and refine system prompts while keeping mandatory instructions (`[MANDATORY]` or `must_keep`).
   - **EvoAgent (`agent`):** Tune a single agent's prompt, memory policy, retries, and tool usage within an allowlist.
   - **EvoModel (`model`):** Tune decoding settings (`temperature`, `top_p`, `max_tokens`, `context_length`, quantisation, or model routing). Does **not** alter model weights.
   - **EvoFlow (`flow`):** Streamline multi-step workflows (DAGs) while protecting mandatory steps.
   - **EvoSwarm (`swarm`, Experimental):** Prototype multi-agent topology/round tuning (mock-tested only).

![New Experiment Wizard — Engine Selection](screenshots/wizard_engine.png)

2. **Select provider, model, dataset, and baseline configuration.**
3. **Set objectives, quality constraints, and resource budgets:**
   - Default quality floor: **95% retention** of baseline quality (`minimum_quality_retention = 0.95`). Candidates below this floor are marked infeasible and rejected.
   - Set hard limits on tokens, model calls, runtime, and (for paid providers) maximum USD spend.
4. **Review and launch** the experiment from the summary step.

![New Experiment Wizard — Review Step](screenshots/wizard_review.png)

---

## 5. Monitoring Live Progress

Once started, EvoTune opens the **Live Experiment** page:

- Watch the experiment status (`queued` → `running` → `completed` / `stopped` / `budget_exhausted`).
- Inspect generation-by-generation fitness, quality, and token usage curves.
- Track cumulative token, call, cache hit, and cost usage against your budget limits.
- Click **Stop** at any time to halt cleanly after the current step; stopped or budget-exhausted runs can be **resumed** from the latest checkpoint (after raising the exhausted limit when needed).

![Live Experiment Progress View](screenshots/live_experiment.png)

---

## 6. Reviewing Results & Exporting Configurations

Open **Results** (or the completed experiment's results view) to compare the unoptimised **baseline** against the **best feasible candidate**:

- Check **both** the development split and the unseen **holdout** split before trusting a gain.
- Review token and cost source labels (`measured`, `provider_reported`, `estimated`, or `unavailable`) so you always know whether a number is real or simulated.
- Export the winning configuration in **JSON**, **YAML**, **CSV** (metrics), or **Markdown** (full report).
- **Production approval:** EvoTune never pushes configurations into production automatically. Always review exported files and test them in your target environment before deployment.

![Experiment Results and Comparison View](screenshots/results.png)

---

## 7. Business Savings Calculator

Open **Savings Calculator** under Tools in the sidebar to project potential monthly token or cost savings from an experiment's measured per-request reduction and your expected request volume.

> Note: Projections using `mock` provider prices are illustrative simulations only. Local providers such as Ollama incur no API token fee (electricity and hardware costs are not measured by EvoTune).

![Business Savings Calculator](screenshots/savings_calculator.png)

---

## 8. Other Sidebar Pages

- **Experiments:** Filter, inspect, resume, or delete saved experiments (persisted in SQLite across restarts).
- **Integrations:** Status overview for planned ManaEd and ManaSim adapters (synthetic adapter interfaces only; no live production integration).
- **Settings:** Displays the configured API base URL (`NEXT_PUBLIC_EVOTUNE_API`) and optional `X-API-Key` configuration for authenticated deployments.
- **Documentation:** In-app quick reference linking to core concepts and `/docs`.
