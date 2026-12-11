#!/usr/bin/env python3
"""Capture the running EvoTune dashboard using an existing completed mock run."""

import argparse
from pathlib import Path
from urllib.parse import urlencode

import httpx
from playwright.sync_api import expect, sync_playwright

OUTPUT = Path(__file__).resolve().parents[1] / "docs/screenshots"
DESKTOP = {"width": 1440, "height": 900}
MOBILE = {"width": 390, "height": 844}


def completed_experiment(api_url, experiment_id):
    with httpx.Client(base_url=api_url, trust_env=False) as client:
        if not experiment_id:
            response = client.get("/v1/experiments", params={"status": "completed", "engine": "prompt"})
            runs = response.raise_for_status().json()["items"]
            experiment_id = next((run["id"] for run in runs if run["provider"] == "mock"), None)
        if not experiment_id:
            raise SystemExit("Complete a mock EvoPrompt experiment before capturing screenshots.")
        response = client.get(f"/v1/experiments/{experiment_id}")
        run = response.raise_for_status().json()
        if (run["provider"], run["engine"], run["status"]) != ("mock", "prompt", "completed"):
            raise SystemExit("Choose a completed EvoPrompt experiment using the mock provider.")
        return run


def save(page, name):
    page.evaluate("window.scrollTo(0, 0)")
    page.screenshot(path=OUTPUT / f"{name}.png", animations="disabled", scale="css")
    print(f"Saved {name}.png", flush=True)


def overview(page, dashboard_url, experiment_id, name):
    page.goto(dashboard_url)
    page.get_by_label("Select experiment for charts").select_option(experiment_id)
    expect(page.locator(".recharts-line-dots").first).to_be_visible(timeout=30_000)
    save(page, name)


def wizard(page, dashboard_url, run):
    page.goto(f"{dashboard_url}/experiments/new")
    field = page.get_by_test_id
    field("wizard-experiment-name").fill(run["name"])
    field("wizard-engine-prompt").click()
    save(page, "wizard_engine")

    config = run["config"]
    field("wizard-advanced-toggle").click()
    field("wizard-next").click()
    field("wizard-provider-select").select_option("mock")
    field("wizard-model-select").select_option(run["model"])
    field("wizard-next").click()
    field("wizard-baseline-textarea").fill(config["baseline"]["system_prompt"])
    field("wizard-next").click()
    field("wizard-dataset-select").select_option(config["dataset_id"])
    field("wizard-scorer-select").select_option(config["evaluator"]["scorer"])
    field("wizard-holdout-fraction").fill(str(config["holdout_fraction"]))
    if config["holdout_dataset_id"]:
        field("wizard-holdout-dataset-select").select_option(config["holdout_dataset_id"])
    field("wizard-next").click()
    field("wizard-next").click()
    field("wizard-next").click()
    budget_fields = {
        "max-cost": "max_cost_usd",
        "max-tokens": "max_total_tokens",
        "max-runtime": "max_runtime_seconds",
    }
    for field_name, key in budget_fields.items():
        value = config["budget"][key]
        field(f"wizard-budget-{field_name}").fill("" if value is None else str(value))
    field("wizard-next").click()
    expect(field("wizard-review-summary")).to_be_visible()
    save(page, "wizard_review")


def capture(dashboard_url, run):
    experiment_id = run["id"]
    live_url = f"{dashboard_url}/experiments/{experiment_id}"
    with sync_playwright() as playwright, playwright.chromium.launch() as browser:
        desktop = browser.new_context(viewport=DESKTOP, color_scheme="light")
        page = desktop.new_page()
        page.set_default_timeout(30_000)
        field = page.get_by_test_id
        overview(page, dashboard_url, experiment_id, "overview")
        wizard(page, dashboard_url, run)

        page.goto(live_url)
        expect(field("live-status-badge")).to_have_text("Completed")
        expect(field("live-events-log").get_by_text("generation_completed").first).to_be_visible()
        expect(page.locator(".recharts-line-dots").first).to_be_visible()
        save(page, "live_experiment")

        page.goto(f"{live_url}/results")
        expect(field("export-json-btn")).to_be_enabled()
        expect(page.get_by_role("heading", name=f"Results: {run['name']}")).to_be_visible()
        expect(page.get_by_role("cell", name="Mean tokens / request").first).to_be_visible()
        expect(field("results-config-diff").locator("pre").nth(1)).not_to_have_text(
            "No optimised configuration available yet."
        )
        save(page, "results")

        query = urlencode({"experimentId": experiment_id})
        page.goto(f"{dashboard_url}/savings?{query}")
        expect(page.get_by_text("Prefilled baseline cost", exact=False)).to_be_visible()
        expect(field("savings-payback-value")).to_be_visible()
        save(page, "savings_calculator")

        page.goto(f"{dashboard_url}/datasets")
        expect(page.get_by_role("row").nth(1)).to_be_visible()
        save(page, "datasets")

        page.goto(f"{dashboard_url}/models")
        expect(page.get_by_role("cell", name="mock-small", exact=True)).to_be_visible()
        save(page, "models")

        page.goto(dashboard_url)
        page.get_by_role("button", name="Switch to dark mode").click()
        expect(page.get_by_role("button", name="Switch to light mode")).to_be_visible()
        overview(page, dashboard_url, experiment_id, "overview_dark")
        desktop.close()

        mobile = browser.new_context(
            viewport=MOBILE, color_scheme="light", is_mobile=True, has_touch=True,
        )
        mobile_page = mobile.new_page()
        mobile_page.set_default_timeout(30_000)
        overview(mobile_page, dashboard_url, experiment_id, "mobile_overview")
        mobile.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dashboard-url", default="http://127.0.0.1:3000")
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--experiment-id", help="Defaults to the latest completed mock EvoPrompt run.")
    args = parser.parse_args()
    run = completed_experiment(args.api_url, args.experiment_id)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    capture(args.dashboard_url.rstrip("/"), run)


if __name__ == "__main__":
    main()
