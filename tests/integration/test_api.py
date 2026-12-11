import csv
import io
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
from uuid import UUID

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import func, inspect, select, update

from evotune.api.main import create_app
from evotune.providers.mock import MockProvider
from evotune.runtime import registry
from evotune.runtime.scheduler import PersistentRunner
from evotune.storage import Database
from evotune.storage import models


@pytest.fixture
def db_url(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'test.sqlite3'}"
    monkeypatch.setenv("EVOTUNE_DB_URL", url)
    for setting in ("HOST", "API_KEY", "CORS_ORIGINS", "MAX_UPLOAD_MB",
                    "RATE_LIMIT_PER_MINUTE", "RETENTION_DAYS"):
        monkeypatch.delenv(f"EVOTUNE_{setting}", raising=False)
    return url


@pytest.fixture
def client(db_url):
    with TestClient(create_app()) as client:
        yield client


def upload(client, **fields):
    request = {
        "name": "Synthetic support",
        "records": [
            {"input": "Can I get a refund?", "expected": "billing"},
            {"input": "A package was lost", "expected": "shipping"},
            {"input": "The app crashed", "expected": "technical"},
            {"input": "Change my password", "expected": "account"},
        ],
    } | fields
    response = client.post("/v1/datasets", json=request)
    assert response.status_code == 201, response.text
    result = response.json()
    assert UUID(result["id"]).version == 4
    assert result["created_at"].endswith(("+00:00", "Z"))
    return result


def configuration(dataset_id, **values):
    return {
        "dataset_id": dataset_id,
        "engine": "prompt",
        "baseline": {"system_prompt": "Please classify support requests. Reply with only the category label."},
        "population_size": 4,
        "generations": 3,
        "evaluator": {"scorer": "classification"},
    } | values


def create(client, dataset_id, **values):
    response = client.post("/v1/experiments", json=configuration(dataset_id, **values))
    assert response.status_code == 201, response.text
    experiment = response.json()
    assert experiment["status"] == "draft"
    assert UUID(experiment["id"]).version == 4
    return f"/v1/experiments/{experiment['id']}"


def wait_for(client, path, state):
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        response = client.get(path)
        assert response.status_code == 200, response.text
        result = response.json()
        if result["status"] == state:
            return result
        if result["status"] not in {"queued", "running", "stopping"}:
            pytest.fail(f"Expected {state}, got {result}")
        time.sleep(0.015)
    pytest.fail(f"Timed out waiting for {state}, last response {response.text}")


def assert_error(response, status, code):
    assert response.status_code == status, response.text
    error = response.json()["error"]
    assert error["code"] == code
    assert set(error) == {"code", "message", "details"}
    return error


def test_health_catalogs_and_openapi(client, monkeypatch):
    assert client.get("/health").json() == {"status": "ok", "db": "ok", "version": "0.1.0"}
    assert client.get("/docs").status_code == 200
    assert "/v1/experiments/{experiment_id}/start" in client.get("/openapi.json").json()["paths"]
    engines = {engine["name"]: engine for engine in client.get("/v1/engines").json()["engines"]}
    assert set(engines) == {"prompt", "agent", "flow", "model", "swarm"}
    assert engines["swarm"]["experimental"]
    monkeypatch.delattr(registry, "provider_status", raising=False)
    providers = {provider["name"]: provider for provider in client.get("/v1/providers").json()["providers"]}
    assert providers["mock"]["available"] and providers["mock"]["models"]
    assert not providers["ollama"]["available"]
    monkeypatch.setattr(registry, "provider_status", lambda: [
        {"name": "ollama", "available": True, "reason": "stub"},
        {"name": "mock", "available": False},
    ], raising=False)
    providers = {provider["name"]: provider for provider in client.get("/v1/providers").json()["providers"]}
    assert providers["ollama"]["available"] and providers["ollama"]["reason"] == "stub"
    assert providers["mock"]["available"]


@pytest.mark.parametrize(("filename", "body"), [
    ("test.jsonl", b'{"id":"a","input":"Refund","expected":"billing","metadata":{"tag":1}}\n'),
    ("test.csv", b'id,input,expected,metadata\na,"a,refund",billing,"{""tag"":1}"\n'),
    ("test.json", b'[{"id":"a","input":"Refund","expected":"billing","metadata":{"tag":1}}]'),
    ("test.yaml", b"- id: a\n  input: Refund\n  expected: billing\n  metadata: {tag: 1}\n"),
])
def test_upload_formats_and_pagination(client, filename, body):
    response = client.post("/v1/datasets", files={"file": (filename, body)},
                           data={"name": filename, "split": "holdout"})
    assert response.status_code == 201, response.text
    artifact = response.json()
    assert artifact["record_count"] == 1 and artifact["split"] == "holdout"
    with client.app.state.database.transaction() as session:
        record = session.scalar(select(models.DatasetRecord).filter_by(dataset_id=artifact["id"]))
        assert record.record_key == "a" and record.expected_json == "billing"
        assert record.metadata_json == {"tag": 1}
    upload(client)
    assert client.get("/v1/datasets?limit=1&offset=1").json() == {"total": 2, "items": [artifact]}


@pytest.mark.parametrize(("filename", "body"), [
    ("test.txt", b'{"input":"refund","expected":"billing"}'),
    ("test.jsonl", b"input,expected\nrefund,billing"),
    ("test.jsonl", b'{"input":12,"expected":"billing"}'),
    ("test.csv", b"input,other\nrefund,billing"),
    ("test.yaml", b"!!python/object/apply:os.system [something]"),
])
def test_invalid_dataset_upload(client, filename, body):
    assert_error(client.post("/v1/datasets", files={"file": (filename, body)}, data={"name": "invalid"}),
                 422, "validation_error")


def test_invalid_json_dataset_and_upload_limits(db_url, monkeypatch):
    monkeypatch.setenv("EVOTUNE_MAX_UPLOAD_MB", "0.001")
    with TestClient(create_app()) as client:
        for records in ([], [{"input": "missing expected"}], [{"input": "a", "expected": "b", "x": 1}],
                        2 * [{"id": "duplicated", "input": "a", "expected": "b"}]):
            assert_error(client.post("/v1/datasets", json={"name": "invalid", "records": records}),
                         422, "validation_error")
        oversized = b"x" * 2048
        assert_error(client.post("/v1/datasets", files={"file": ("big.jsonl", oversized)},
                                 data={"name": "large"}), 413, "payload_too_large")
        assert_error(client.post("/v1/datasets", json={"name": "large", "records": [
            {"input": oversized.decode(), "expected": 1}
        ]}), 413, "payload_too_large")
        assert client.get("/v1/datasets").json()["total"] == 0


def test_validation_and_paid_zero_budget(client, monkeypatch):
    dataset = upload(client)
    for values in (
        {"engine": "unknown"}, {"provider": "unknown"}, {"model": "unknown"},
        {"engine": "model", "baseline": {"temperature": "high"}},
        {"engine": "model", "baseline": {"top_p": 10}},
        {"dataset_path": "/tmp/local.jsonl"}, {"provider_options": {"api_key": "pretend"}},
        {"provider_options": {"base_url": "http://user:pass@localhost"}},
        {"evaluator": {"scorer": "anything"}},
    ):
        assert_error(client.post("/v1/experiments", json=configuration(dataset["id"], **values)),
                     422, "validation_error")
    paid = configuration(dataset["id"], provider="litellm", allow_remote=True)
    assert "max_cost_usd > 0" in assert_error(client.post("/v1/experiments", json=paid),
                                               422, "validation_error")["message"]
    paid.update(allow_remote=False, budget={"max_cost_usd": 1})
    assert "allow_remote=true" in assert_error(client.post("/v1/experiments", json=paid),
                                                422, "validation_error")["message"]

    class RemoteMock(MockProvider):
        base_url = "https://model.example"

        def generate(self, request):
            pytest.fail("Provider must not be called during validation")

    monkeypatch.setattr(registry, "get_provider", lambda name, **options: RemoteMock())
    assert "allow_remote=true" in assert_error(client.post("/v1/experiments", json=configuration(dataset["id"])),
                                                422, "validation_error")["message"]
    assert_error(client.post("/v1/experiments", json=configuration("missing", allow_remote=True)),
                 404, "not_found")


def test_lifecycle_progress_artifacts_split_and_cascade(client):
    dataset = upload(client, holdout_fraction=0.25)
    path = create(client, dataset["id"])
    experiment_id = path.rsplit("/", 1)[1]
    assert client.get(path).json()["id"] == experiment_id
    assert client.get("/v1/experiments?status=draft&engine=prompt").json()["total"] == 1
    assert client.get("/v1/experiments?limit=1&offset=1").json()["items"] == []
    assert_error(client.get(path + "/export"), 409, "conflict")
    assert_error(client.post(path + "/stop"), 409, "conflict")
    started = client.post(path + "/start")
    assert started.status_code == 202 and started.json()["status"] == "queued"
    assert wait_for(client, path, "completed")["comparison"]["holdout"]
    assert_error(client.post(path + "/start"), 409, "conflict")
    assert_error(client.post(path + "/resume"), 409, "conflict")
    metrics = client.get(path + "/metrics").json()
    assert len(metrics["generations"]) == 3
    assert metrics["baseline"]["n_records"] == 3
    assert metrics["expenditure"]["by_category"]["validation"]["model_calls"] >= 1
    assert metrics["fitness_params"]["q_min"] >= 0
    rows = client.get(path + "/candidates?generation=0&status=evaluated&feasible=true&limit=1").json()
    assert rows["total"] >= 1 and rows["items"][0]["generation"] == 0

    first = client.get(path + "/events?limit=2").json()
    rest = client.get(path + f"/events?after={first['last_seq']}").json()
    all_events = first["items"] + rest["items"]
    assert [item["seq"] for item in all_events] == list(range(1, rest["last_seq"] + 1))
    assert client.get(path + f"/events?after_seq={rest['last_seq']}").json()["items"] == []
    assert {"baseline_evaluated", "holdout_evaluated", "generation_completed", "checkpoint_saved",
            "experiment_completed", "state_changed"} < {item["type"] for item in all_events}

    json_export = client.get(path + "/export?format=json").json()
    assert json_export["configuration"]["system_prompt"]
    assert yaml.safe_load(client.get(path + "/export?format=yaml").text) == json_export
    csv_rows = list(csv.DictReader(io.StringIO(client.get(path + "/export?format=csv").text)))
    assert [item["generation"] for item in csv_rows] == ["0", "1", "2"]
    assert client.get(path + "/report").text.startswith("# EvoTune report")
    assert len(client.get(path + "/report?format=json").json()["events"]) == rest["last_seq"]

    with client.app.state.database.transaction() as session:
        dev_keys = set(session.scalars(select(models.DatasetRecord.record_key).filter_by(
            dataset_id=dataset["id"], split="dev")))
        holdout_keys = set(session.scalars(select(models.DatasetRecord.record_key).filter_by(
            dataset_id=dataset["id"], split="holdout")))
        assert len(holdout_keys) == 1
        evaluations = list(session.scalars(select(models.Evaluation)))
        assert {row.split for row in evaluations} == {"dev", "holdout"}
        for row in evaluations:
            keys = {record["record_id"] for record in row.aggregate_json["records"]}
            assert keys == (holdout_keys if row.split == "holdout" else dev_keys)

    assert client.delete(path).status_code == 204
    assert_error(client.get(path), 404, "not_found")
    assert_error(client.get(path + "/events"), 404, "not_found")
    with client.app.state.database.transaction() as session:
        for model in (models.Generation, models.Candidate, models.Evaluation, models.Metric,
                      models.BudgetEntry, models.Checkpoint, models.Artifact, models.EventLog):
            assert session.scalar(select(func.count()).select_from(model)) == 0
    assert client.get("/v1/datasets").json()["total"] == 1


def test_stop_resume_sequential_worker_and_concurrent_duplicate_start(client, monkeypatch):
    ready, release = Event(), Event()
    original = PersistentRunner._run_generation

    def pause(runner):
        original(runner)
        if not ready.is_set():
            ready.set()
            assert release.wait(10)

    monkeypatch.setattr(PersistentRunner, "_run_generation", pause)
    dataset = upload(client, split="dev")
    first = create(client, dataset["id"])
    second = create(client, dataset["id"])
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(client.post, first + "/start") for _ in range(2)]
            assert sorted(result.result().status_code for result in requests) == [202, 409]
        assert ready.wait(10)
        assert client.post(second + "/start").status_code == 202
        assert client.get(second).json()["status"] == "queued"
        assert client.post(second + "/stop").json()["status"] == "stopped"
        assert_error(client.delete(first), 409, "conflict")
        stop = client.post(first + "/stop")
        assert stop.status_code == 202 and stop.json()["status"] == "stopping"
    finally:
        release.set()

    assert wait_for(client, first, "stopped")["stop_reason"] == "stop_requested"
    before = client.get(first + "/metrics").json()
    assert [gen["generation"] for gen in before["generations"]] == [0]
    assert client.post(first + "/resume").status_code == 202
    assert client.post(second + "/resume").status_code == 202
    wait_for(client, first, "completed")
    wait_for(client, second, "completed")
    after = client.get(first + "/metrics").json()
    assert after["generations"][0] == before["generations"][0]
    assert len(after["generations"]) == 3
    assert after["expenditure"]["by_category"]["baseline"]["model_calls"] == 4
    kinds = [event["type"] for event in client.get(first + "/events").json()["items"]]
    assert kinds.count("experiment_started") == 1
    assert kinds.count("experiment_resumed") == 1


def test_resume_budget_exhaustion_mid_generation(client):
    dataset = upload(client, records=[{"input": "Refund", "expected": "billing"}], split="dev")
    path = create(client, dataset["id"], budget={"max_model_calls": 2})
    assert client.post(path + "/start").status_code == 202
    assert wait_for(client, path, "budget_exhausted")["stop_reason"] == "budget_exhausted:model_calls"
    assert client.get(path + "/metrics").json()["generations"] == []
    assert_error(client.post(path + "/resume"), 409, "conflict")
    assert client.post(path + "/resume", json={"budget": {"max_model_calls": 100}}).status_code == 202
    wait_for(client, path, "completed")
    metrics = client.get(path + "/metrics").json()
    assert [row["generation"] for row in metrics["generations"]] == [0, 1, 2]
    assert metrics["expenditure"]["limits"]["max_model_calls"] == 100
    assert metrics["expenditure"]["by_category"]["baseline"]["model_calls"] == 1


def test_resume_budget_exhaustion_before_baseline(client):
    dataset = upload(client, split="dev")
    path = create(client, dataset["id"], budget={"max_model_calls": 2})
    assert client.post(path + "/start").status_code == 202
    wait_for(client, path, "budget_exhausted")
    assert client.post(path + "/resume", json={"budget": {"max_model_calls": 100}}).status_code == 202
    wait_for(client, path, "completed")
    usage = client.get(path + "/metrics").json()["expenditure"]
    assert usage["by_category"]["baseline"]["model_calls"] == 6


def test_persistence_and_restart_recovery(db_url):
    with TestClient(create_app()) as client:
        dataset = upload(client)
        completed = create(client, dataset["id"])
        client.post(completed + "/start")
        wait_for(client, completed, "completed")
        report = client.get(completed + "/report").text
        interrupted = create(client, dataset["id"], budget={"max_model_calls": 4})
        client.post(interrupted + "/start")
        wait_for(client, interrupted, "budget_exhausted")
        events = client.get(interrupted + "/events").json()

    # Simulate a persisted running row left by an abrupt exit.
    database = Database(db_url)
    with database.transaction() as session:
        session.execute(update(models.Experiment).where(
            models.Experiment.id == interrupted.rsplit("/", 1)[1]).values(status="running"))
    database.engine.dispose()
    with TestClient(create_app()) as client:
        assert client.get("/v1/datasets").json()["items"] == [dataset]
        assert client.get(completed + "/report").text == report
        row = client.get(interrupted).json()
        assert (row["status"], row["stop_reason"]) == ("stopped", "server_restarted")
        new_events = client.get(interrupted + f"/events?after={events['last_seq']}").json()
        assert new_events["items"][0]["payload"] == {"from": "running", "to": "stopped"}
        assert client.post(interrupted + "/resume", json={"budget": {"max_model_calls": 100}}).status_code == 202
        wait_for(client, interrupted, "completed")
        resumed = client.get(interrupted + "/metrics").json()["expenditure"]
        assert resumed["by_category"]["baseline"]["model_calls"] == 3


def test_auth_cors_rate_limit_and_safe_errors(db_url, monkeypatch, caplog):
    monkeypatch.setenv("EVOTUNE_HOST", "0.0.0.0")
    with pytest.raises(RuntimeError, match="EVOTUNE_API_KEY"):
        create_app()
    key = "synthetic-api-key-123"
    monkeypatch.setenv("EVOTUNE_API_KEY", key)
    monkeypatch.setenv("EVOTUNE_RATE_LIMIT_PER_MINUTE", "1")
    with TestClient(create_app()) as client:
        assert_error(client.get("/health"), 401, "unauthorized")
        client.headers["X-API-Key"] = key
        assert client.get("/health", headers={"Origin": "http://localhost:3000"}).headers[
            "Access-Control-Allow-Origin"] == "http://localhost:3000"
        assert "Access-Control-Allow-Origin" not in client.get(
            "/health", headers={"Origin": "https://untrusted.example"}).headers
        assert client.options("/v1/datasets", headers={
            "Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "X-API-Key",
        }).status_code == 200
        upload(client)
        assert_error(client.post("/v1/datasets", json={}), 429, "rate_limited")

        def crash():
            raise RuntimeError(key)

        monkeypatch.setattr(client.app.state.database, "transaction", crash)
        error = assert_error(client.get("/health"), 500, "internal")
        assert key not in str(error) and key not in caplog.text
        assert "Traceback" not in caplog.text


def test_configurable_retention(db_url, monkeypatch):
    with TestClient(create_app()) as client:
        dataset = upload(client)
        path = create(client, dataset["id"])
        client.post(path + "/start")
        wait_for(client, path, "completed")
    monkeypatch.setenv("EVOTUNE_RETENTION_DAYS", "0")
    with TestClient(create_app()) as client:
        assert client.get("/v1/experiments").json()["total"] == 0
        assert client.get("/v1/datasets").json()["total"] == 1


def test_alembic_cli_and_schema_version(db_url):
    root = Path(__file__).resolve().parents[2]
    result = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=root,
                            env=os.environ.copy(), capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr
    db = Database(db_url)
    inspector = inspect(db.engine)
    assert set(inspector.get_table_names()) == set(models.Base.metadata.tables) | {"alembic_version"}
    with db.transaction() as session:
        version = session.scalar(select(models.SchemaVersion))
        assert version.version == "0001"
        assert version.created_at.utcoffset().total_seconds() == 0
    db.engine.dispose()


def test_explicit_holdout_upload_without_record_ids(client):
    dev = upload(client, split="dev")
    holdout = upload(client, name="Unseen cases", split="holdout", records=[
        {"input": "Please fix my invoice", "expected": "billing"},
    ])
    assert_error(client.post("/v1/experiments", json=configuration(holdout["id"])),
                 422, "validation_error")
    path = create(client, dev["id"], holdout_dataset_id=holdout["id"])
    assert client.post(path + "/start").status_code == 202
    wait_for(client, path, "completed")
    report = client.get(path + "/report?format=json").json()
    assert report["baseline"]["dev"]["n_records"] == 4
    assert report["baseline"]["holdout"]["n_records"] == 1


def test_api_cli_uses_configured_bind(monkeypatch, db_url):
    import runpy
    import uvicorn

    monkeypatch.setenv("EVOTUNE_PORT", "8123")
    seen = {}
    monkeypatch.setattr(uvicorn, "run", lambda app, **options: seen.update(options))
    runpy.run_module("evotune.api", run_name="__main__")
    assert seen == {"host": "127.0.0.1", "port": 8123, "access_log": False}
