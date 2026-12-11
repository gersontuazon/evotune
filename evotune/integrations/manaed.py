"""ManaEd adapter only — not connected to ManaEd production; synthetic data only."""

import re

from ._flow import FlowAdapter


class ManaEdAdapter(FlowAdapter):
    """Map generation, assessment and feedback to an EvoFlow experiment.

    Set learning_outcomes and rubric_keywords to lists of phrases that must
    appear in final feedback. By default every phrase is required on every
    record. Dataset inputs are synthetic file paths or EvoTune dataset IDs.
    """

    def submit(self, baseline, dataset):
        """Submit prompts, rubric phrases, and the dev dataset through EvoTune."""
        assessment = baseline["assessment_agent"]
        phrases = []
        for key in ("learning_outcomes", "rubric_keywords"):
            values = baseline[key]
            if not isinstance(values, list) or not values or any(
                not isinstance(value, str) or not value.strip() for value in values
            ):
                raise ValueError(f"{key} must be a nonempty list of nonempty phrases")
            phrases.extend(value.strip() for value in values)
        nodes = [
            {"id": "simulation", "type": "llm", "prompt": baseline["simulation_generation_prompt"]},
            {"id": "assessment", "type": "llm", "prompt": assessment["system_prompt"],
             "model": assessment.get("model", self._model), "depends_on": ["simulation"]},
            {"id": "feedback", "type": "llm", "prompt": baseline["feedback_prompt"],
             "depends_on": ["assessment"]},
        ]
        evaluator = {
            "scorer": "rule",
            "params": {"must_match": [rf"(?<!\w){re.escape(phrase)}(?!\w)" for phrase in phrases]},
        }
        return self._submit("ManaEd synthetic workflow", nodes, "feedback", dataset, evaluator)
