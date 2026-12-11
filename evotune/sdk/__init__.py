"""Synchronous in-process and REST clients for EvoTune."""
import os
import time
from contextlib import ExitStack, asynccontextmanager
from functools import partial
from pathlib import Path
from weakref import finalize

import httpx
import yaml
from anyio.from_thread import start_blocking_portal

from evotune.core.types import ExperimentStatus


class EvoTuneError(RuntimeError):
    def __init__(self, response):
        self.status_code = response.status_code
        try:
            self.error = response.json()["error"]
        except (ValueError, KeyError, TypeError):
            self.error = {"message": f"EvoTune API returned HTTP {self.status_code}"}
        super().__init__(self.error["message"])


@asynccontextmanager
async def local_client(app, headers):
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://evotune.local", headers=headers) as client:
            yield client


class EvoTune:
    def __init__(self, provider, model, device="cpu", base_url=None, *, api_key=None):
        if device != "cpu":
            raise ValueError("EvoTune currently supports device='cpu'")
        self.provider, self.model, self.device = provider, model, device
        key = os.environ.get("EVOTUNE_API_KEY") if api_key is None else api_key
        headers = {"X-API-Key": key} if key else {}
        resources = ExitStack()
        if base_url is None:
            from evotune.api.main import create_app

            app = create_app()
            with resources:
                portal = resources.enter_context(start_blocking_portal())
                client = resources.enter_context(portal.wrap_async_context_manager(local_client(app, headers)))
                self._send = lambda *args, **kwargs: portal.call(partial(client.request, *args, **kwargs))
                self._close = finalize(self, resources.pop_all().close)
        else:
            client = resources.enter_context(httpx.Client(base_url=base_url, headers=headers))
            self._send = client.request
            self._close = finalize(self, resources.close)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        self._close()

    def _request(self, method, path, **kwargs):
        response = self._send(method, path, **kwargs)
        if not response.is_success:
            raise EvoTuneError(response)
        return response

    def _dataset_id(self, source, split=None):
        path = Path(source)
        if path.is_file():
            with path.open("rb") as file:
                data = {"name": path.stem}
                if split:
                    data["split"] = split
                return self._request("POST", "/v1/datasets", data=data,
                                     files={"file": (path.name, file)}).json()["id"]
        return str(source)

    def optimize(self, engine, target, dataset, population=8, generations=10,
                 objectives=None, constraints=None, budget_usd=0.0, *, holdout_dataset=None, **options):
        if isinstance(target, (str, os.PathLike)):
            with Path(target).open(encoding="utf-8") as stream:
                target = yaml.safe_load(stream)
        if not isinstance(target, dict):
            raise ValueError("target must be a configuration mapping or a YAML file containing one")
        budget = {"max_cost_usd": budget_usd} | options.pop("budget", {})
        options.setdefault("elite_count", min(2, population - 1))
        payload = options | {
            "engine": engine, "provider": self.provider, "model": self.model, "baseline": target,
            "dataset_id": self._dataset_id(dataset, "dev" if holdout_dataset else None),
            "population_size": population, "generations": generations, "budget": budget,
        }
        if holdout_dataset is not None:
            payload["holdout_dataset_id"] = self._dataset_id(holdout_dataset, "holdout")
        if objectives is not None:
            payload["objectives"] = objectives
        if constraints is not None:
            payload["constraints"] = constraints
        experiment = self._request("POST", "/v1/experiments", json=payload).json()
        return Experiment(self, experiment["id"])


class Experiment:
    def __init__(self, client, experiment_id):
        self._client = client
        self.id = experiment_id
        self._path = f"/v1/experiments/{experiment_id}"

    def status(self):
        return self._client._request("GET", self._path).json()

    def run(self):
        current = self.status()
        if current["status"] == ExperimentStatus.DRAFT:
            current = self._client._request("POST", f"{self._path}/start").json()
        while current["status"] in {
            ExperimentStatus.QUEUED, ExperimentStatus.RUNNING, ExperimentStatus.STOPPING
        }:
            time.sleep(0.05)
            current = self.status()
        return current

    def report(self):
        content = self._client._request("GET", f"{self._path}/report").text
        print(content, end="")
        return content

    def export(self, path):
        destination = Path(path)
        fmt = destination.suffix.lower().lstrip(".")
        if fmt == "yml":
            fmt = "yaml"
        if fmt not in {"yaml", "json", "csv"}:
            raise ValueError("Export paths must end in .yaml, .yml, .json or .csv")
        response = self._client._request("GET", f"{self._path}/export", params={"format": fmt})
        destination.write_bytes(response.content)
        return destination


__all__ = ["EvoTune", "EvoTuneError", "Experiment"]
