from pathlib import Path

import httpx
import yaml
from fastapi.testclient import TestClient

from evotune import EvoTune
from evotune.api.main import create_app
from examples.quickstart import main as quickstart


def test_mock_quickstart_and_exports(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("EVOTUNE_DB_URL", f"sqlite:///{tmp_path / 'quickstart.sqlite3'}")
    destination = tmp_path / "optimized.yaml"
    quickstart(destination)
    result = yaml.safe_load(destination.read_text())
    assert result["status"] == "completed" and result["configuration"]["system_prompt"]
    assert "# EvoTune report" in capsys.readouterr().out
    with EvoTune("mock", "mock-small") as sdk:
        dataset_id = sdk._request("GET", "/v1/datasets").json()["items"][0]["id"]
        experiment = sdk.optimize("prompt", {"system_prompt": "Classify the input."}, dataset_id,
                                  population=2, generations=1)
        assert experiment.status()["status"] == "draft"
        assert experiment.run()["status"] == "completed"
        assert experiment.report().startswith("# EvoTune report")
        assert experiment.export(tmp_path / "output.json").read_text().startswith("{")
        assert experiment.export(tmp_path / "output.csv").read_text().startswith("generation,")


def test_sdk_base_url_uses_httpx(tmp_path, monkeypatch):
    from evotune import sdk as sdk_module

    url = f"sqlite:///{tmp_path / 'remote.sqlite3'}"
    key = "synthetic-remote-api-access-key"
    monkeypatch.setenv("EVOTUNE_API_KEY", key)
    paths = []
    with TestClient(create_app(url)) as api:
        def transport(request):
            assert request.url.host == "remote.example"
            assert request.headers["X-API-Key"] == key
            paths.append(request.url.path)
            response = api.request(request.method, request.url.raw_path.decode(),
                                   headers=request.headers, content=request.read())
            return httpx.Response(response.status_code, headers=response.headers, content=response.content)

        client_factory = httpx.Client
        monkeypatch.setattr(sdk_module.httpx, "Client", lambda **options:
                            client_factory(transport=httpx.MockTransport(transport), **options))
        dataset = Path(__file__).resolve().parents[2] / "examples/customer_support/dev.jsonl"
        with EvoTune("mock", "mock-small", base_url="https://remote.example") as evo:
            experiment = evo.optimize("prompt", {"system_prompt": "Classify customer messages."}, dataset,
                                      population=2, generations=1)
            assert experiment.run()["status"] == "completed"
        assert paths[:2] == ["/v1/datasets", "/v1/experiments"]
