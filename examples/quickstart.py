"""Optimize a synthetic customer support prompt with no server or API keys."""
from pathlib import Path

from evotune import EvoTune


def main(output="optimized.yaml"):
    example = Path(__file__).resolve().parent / "customer_support"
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
        experiment.export(output)


if __name__ == "__main__":
    main()
