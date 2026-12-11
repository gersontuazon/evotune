"""Run from the repository root with python -m examples.business_simulation.run_manasim_example."""

import json
from pathlib import Path

import yaml

from evotune.integrations import ManaSimAdapter


def main():
    example = Path(__file__).resolve().parent
    baseline = yaml.safe_load((example / "baseline.yaml").read_text(encoding="utf-8"))
    with ManaSimAdapter(provider="mock", holdout_dataset=example / "holdout.jsonl") as adapter:
        adapter.submit(baseline, example / "dev.jsonl")
        adapter.run()
        print(json.dumps(adapter.validated_config(), indent=2))


if __name__ == "__main__":
    main()
