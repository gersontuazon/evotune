"""Check lifecycle and failure handling over HTTP against a real API process."""

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest
import yaml
from playwright.sync_api import expect

EXAMPLE = Path(__file__).resolve().parents[2] / "examples/customer_support"
ACTIVE_STATUSES = {"queued", "running", "stopping"}


def configuration(client, **overrides):
    upload = client.post(
        "/v1/datasets",
        files={"file": ("dev.jsonl", (EXAMPLE / "dev.jsonl").read_bytes(), "application/jsonl")},
        data={"name": "Synthetic support tickets"},
    )
    return {
        "name": "Support triage failure checks",
        "engine": "prompt",
        "provider": "mock",
        "model": "mock-small",
        "dataset_id": upload.raise_for_status().json()["id"],
        "baseline": yaml.safe_load((EXAMPLE / "baseline.yaml").read_text()),
        "evaluator": {"scorer": "classification"},
        "population_size": 4,
        "generations": 3,
    } | overrides


def create(client, **overrides):
    response = client.post("/v1/experiments", json=configuration(client, **overrides))
    assert response.status_code == 201, response.text
    return f"/v1/experiments/{response.json()['id']}"


def start(client, path):
    response = client.post(f"{path}/start")
    assert response.status_code == 202, response.text
    assert response.json()["status"] == "queued"


def wait_for(client, path, status):
    deadline = time.monotonic() + 30
    while True:
        result = client.get(path).raise_for_status().json()
        if result["status"] == status:
            return result
        assert result["status"] in ACTIVE_STATUSES, result
        assert time.monotonic() < deadline, f"Expected {status}, got {result}"
        time.sleep(0.025)


def test_invalid_dataset_upload_shows_error(app_page):
    field = app_page.get_by_test_id
    field("nav-new-experiment").click()
    for _ in range(3):
        field("wizard-next").click()
    field("wizard-dataset-file").set_input_files({
        "name": "invalid.jsonl",
        "mimeType": "application/jsonl",
        "buffer": b"{broken JSON",
    })
    field("wizard-dataset-upload-btn").click()
    expect(app_page.get_by_text("Invalid dataset content or unsupported file extension")).to_be_visible()
    expect(field("wizard-dataset-select")).to_have_value("")


@pytest.mark.parametrize(("overrides", "message", "details"), [
    ({"model": "missing-model"}, "Unknown model", None),
    ({"provider": "litellm", "allow_remote": True, "budget": {"max_cost_usd": 0}},
     "Paid providers require max_cost_usd > 0", None),
    ({"engine": "agent", "baseline": {"system_prompt": "Classify tickets.", "tools": ["calculator"]},
      "constraints": {"tool_allowlist": ["kb_lookup"]}},
     "Invalid baseline configuration", "unauthorised tool: 'calculator'"),
])
def test_invalid_experiment_rejected(api, overrides, message, details):
    response = api.post("/v1/experiments", json=configuration(api, **overrides))
    assert response.status_code == 422, response.text
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert message in error["message"]
    if details:
        assert details in error["details"]


@pytest.mark.parametrize("options", [
    pytest.param({"unavailable": True}, id="unavailable"),
    pytest.param({"timeout_rate": 1.0}, id="timeout"),
])
def test_mock_provider_failure(api, options):
    path = create(api, provider_options=options)
    start(api, path)
    failed = wait_for(api, path, "failed")
    assert failed["error"] == "Experiment execution failed"
    events = api.get(f"{path}/events").raise_for_status().json()["items"]
    event = next(event for event in events if event["type"] == "experiment_failed")
    assert event["payload"]["error"] == failed["error"]
    export = api.get(f"{path}/export").raise_for_status().json()
    assert export["configuration"] is None


def test_insufficient_token_budget(api):
    path = create(api, budget={"max_total_tokens": 1})
    start(api, path)
    result = wait_for(api, path, "budget_exhausted")
    assert result["stop_reason"] == "budget_exhausted:tokens"


@pytest.mark.parametrize(("overrides", "reason"), [
    ({"evaluator": {"scorer": "json_schema"}}, "invalid_output"),
    ({"baseline": {"system_prompt": (
        'Read every message carefully.\n'
        'Please be polite and professional.\n'
        '[MANDATORY] Otherwise answer "unknown".\n'
        'Reply with only the category label.'
    )},
      "constraints": {"minimum_quality_absolute": 1}}, "quality_below_min"),
])
def test_failed_candidate_validation(api, overrides, reason):
    path = create(api, **overrides)
    start(api, path)
    wait_for(api, path, "completed")
    events = api.get(f"{path}/events").raise_for_status().json()["items"]
    rejected = [event["payload"] for event in events if event["type"] == "candidate_rejected"]
    assert any(detail.startswith(reason) for payload in rejected for detail in payload["reasons"]), rejected
    candidates = api.get(f"{path}/candidates").raise_for_status().json()["items"]
    assert candidates and not any(candidate["feasible"] for candidate in candidates)


def test_duplicate_start_and_stop(api):
    path = create(api, population_size=32, generations=100, early_stopping_patience=100)
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(api.post, [f"{path}/start"] * 2))
    assert sorted(response.status_code for response in responses) == [202, 409]
    conflict = next(response for response in responses if response.status_code == 409)
    assert conflict.json()["error"]["message"] == "Only a draft experiment can be started"

    wait_for(api, path, "running")
    response = api.post(f"{path}/stop")
    assert response.status_code == 202, response.text
    assert wait_for(api, path, "stopped")["stop_reason"] == "stop_requested"


def test_restart_preserves_experiment_and_results(api_server_factory):
    # Use a separate API session for this test so the dashboard session stays up.
    base_url, launch = api_server_factory()
    with httpx.Client(base_url=base_url, trust_env=False) as client:
        with launch() as original:
            path = create(client)
            start(client, path)
            completed = wait_for(client, path, "completed")
            assert completed["comparison"]["holdout"]
            exported = client.get(f"{path}/export").raise_for_status().json()

        assert original.poll() is not None
        with launch() as restarted:
            assert restarted.pid != original.pid
            listed = client.get("/v1/experiments").raise_for_status().json()["items"]
            assert any(row["id"] == completed["id"] and row["status"] == "completed" for row in listed)
            assert client.get(path).raise_for_status().json()["comparison"] == completed["comparison"]
            assert client.get(f"{path}/export").raise_for_status().json() == exported
