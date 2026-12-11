"""SDK lifecycle shared by the synthetic workflow adapters."""

import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from evotune.sdk import EvoTune


class FlowAdapter:
    def __init__(
        self, *, provider="mock", model="mock-small", base_url=None, api_key=None,
        holdout_dataset=None, population=4, generations=2, minimum_quality=1.0,
    ):
        self._client = EvoTune(provider=provider, model=model, base_url=base_url, api_key=api_key)
        self._model = model
        self._holdout = holdout_dataset
        self._population = population
        self._generations = generations
        self._minimum_quality = minimum_quality
        self._experiment = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        self._client.close()

    def _submit(self, name, nodes, output, dataset, evaluator):
        baseline = {"nodes": nodes, "output": output, "context": "full"}
        experiment = self._client.optimize(
            "flow", baseline, dataset, name=name, holdout_dataset=self._holdout,
            population=self._population, generations=self._generations,
            constraints={
                "mandatory_nodes": [node["id"] for node in nodes],
                "minimum_quality_absolute": self._minimum_quality,
                "minimum_quality_retention": 1.0,
            },
            evaluator=evaluator,
        )
        self._baseline = baseline
        self._experiment = experiment
        return experiment

    def _submitted(self):
        if self._experiment is None:
            raise RuntimeError("Submit a baseline and dataset first")
        return self._experiment

    def run(self):
        """Run the submitted experiment and return its terminal SDK status."""
        return self._submitted().run()

    def validated_config(self):
        """Return an EvoFlow config that passed dev and holdout quality checks."""
        experiment = self._submitted()
        status = experiment.status()
        if status["status"] != "completed":
            raise RuntimeError(f"Experiment must complete before validation (status: {status['status']})")
        comparison = status["comparison"] or {}
        splits = [comparison.get(split) for split in ("dev", "holdout")]
        if not all(splits):
            raise RuntimeError("Dev and holdout results are required for a validated configuration")

        with TemporaryDirectory() as directory:
            path = experiment.export(Path(directory) / "configuration.json")
            candidate = json.loads(path.read_text(encoding="utf-8"))["configuration"]

        # EvoFlow's direct context mode keeps the edges but omits upstream LLM output.
        if candidate.get("context") == "full" and all(
            split["best_quality"] >= max(self._minimum_quality, split["baseline_quality"])
            for split in splits
        ):
            return candidate
        if all(split["baseline_quality"] >= self._minimum_quality for split in splits):
            return deepcopy(self._baseline)
        raise RuntimeError("No evaluated configuration preserved message forwarding and met the quality floor")
