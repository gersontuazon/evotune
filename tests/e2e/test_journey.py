"""Exercise the EvoPrompt workflow through the dashboard."""

import json
import re
from pathlib import Path

import yaml
from playwright.sync_api import expect

EXAMPLE = Path(__file__).resolve().parents[2] / "examples/customer_support"


def test_mock_evoprompt_journey(app_page, api):
    page = app_page
    field = page.get_by_test_id
    expect(page.get_by_role("heading", name="Overview")).to_be_visible()
    field("nav-new-experiment").click()
    field("wizard-experiment-name").fill("Customer support triage")
    field("wizard-engine-prompt").click()
    field("wizard-advanced-toggle").click()
    field("wizard-next").click()
    field("wizard-provider-select").select_option("mock")
    field("wizard-model-select").select_option("mock-small")
    field("wizard-next").click()

    # The wizard puts baseline configuration ahead of dataset upload.
    baseline = yaml.safe_load((EXAMPLE / "baseline.yaml").read_text())["system_prompt"]
    field("wizard-baseline-textarea").fill(baseline)
    field("wizard-next").click()
    field("wizard-dataset-upload-name").fill("Synthetic support tickets")
    field("wizard-dataset-file").set_input_files(EXAMPLE / "dev.jsonl")
    field("wizard-dataset-upload-btn").click()
    expect(page.get_by_text('Uploaded "Synthetic support tickets" (20 records) and selected it.')).to_be_visible()
    field("wizard-scorer-select").select_option("classification")
    field("wizard-holdout-fraction").fill("0.3")
    field("wizard-next").click()

    field("wizard-next").click()
    field("wizard-next").click()
    field("wizard-budget-max-cost").fill("0")
    field("wizard-budget-max-tokens").fill("1000000")
    field("wizard-budget-max-runtime").fill("60")
    field("wizard-next").click()
    expect(field("wizard-review-summary")).to_contain_text("$0.00 · 1,000,000 tokens · 60s")
    field("wizard-next").click()
    field("wizard-start").click()

    expect(page).to_have_url(re.compile(r"/experiments/[0-9a-f-]+$"))
    events = field("live-events-log")
    expect(events.get_by_text("generation_completed").first).to_be_visible(timeout=60_000)
    expect(field("live-status-badge")).to_have_text("Completed", timeout=60_000)
    expect(events.get_by_text("holdout_evaluated").first).to_be_visible()

    experiment_id = page.url.rsplit("/", 1)[1]
    experiment = api.get(f"/v1/experiments/{experiment_id}").raise_for_status().json()
    holdout = experiment["comparison"]["holdout"]
    assert holdout["best_mean_tokens"] < holdout["baseline_mean_tokens"]
    assert holdout["quality_retention"] >= 0.95

    field("live-results-link").click()
    expect(page.get_by_role("heading", name="Results: Customer support triage")).to_be_visible()
    holdout_table = page.get_by_role("heading", name="Holdout validation performance").locator(
        "../../.."
    ).get_by_role("table")
    token_cells = holdout_table.get_by_role("row", name=re.compile("Mean tokens")).get_by_role("cell")
    for index, metric in enumerate(("baseline_mean_tokens", "best_mean_tokens"), start=1):
        expect(token_cells.nth(index)).to_have_text(re.compile(r"^[\d,.]+$"))
        assert float(token_cells.nth(index).inner_text().replace(",", "")) == round(holdout[metric], 2)
    quality_cells = holdout_table.get_by_role("row", name=re.compile("Quality score")).get_by_role("cell")
    expect(quality_cells.nth(2)).to_have_text(f"{holdout['best_quality']:.1%}")
    expect(holdout_table.get_by_role("row", name=re.compile("Mean cost"))).to_contain_text("$0.00")

    optimised = field("results-config-diff").locator("pre").nth(1)
    expect(optimised).not_to_have_text("No optimised configuration available yet.")
    prompt = optimised.text_content()
    assert prompt.strip() and prompt.strip() != baseline.strip()
    with page.expect_download() as download_info:
        field("export-json-btn").click()
    download = download_info.value
    assert download.suggested_filename.endswith(".json")
    exported = json.loads(download.path().read_text(encoding="utf-8"))
    assert exported["configuration"]["system_prompt"] == prompt
