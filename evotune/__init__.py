"""EvoTune: CPU-first evolutionary optimisation of AI configurations.

Optimises token/cost efficiency subject to a quality constraint (PRD §9).
"""
__version__ = "0.1.0"
EVALUATOR_VERSION = "1"
__all__ = ["__version__", "EVALUATOR_VERSION", "EvoTune"]


def __getattr__(name):
    if name == "EvoTune":
        from evotune.sdk import EvoTune

        globals()[name] = EvoTune
        return EvoTune
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
