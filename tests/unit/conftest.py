import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

EX = os.path.join(ROOT, "examples", "customer_support")

RULES = (
    'If the message mentions "refund" or "charge", answer "billing".\n'
    'If the message mentions "crash" or "error", answer "technical".\n'
    'Otherwise answer "general".\n'
)


@pytest.fixture
def records():
    from evotune.core.types import DatasetRecord
    rows = [("I want a refund", "billing"), ("I was charged twice", "billing"), ("app crash on start", "technical"),
            ("error 500 again", "technical"), ("hello there", "general"), ("what time is it", "general"),
            ("refund my order", "billing"), ("another crash", "technical")]
    return [DatasetRecord(id=f"r{i}", input=t, expected=l) for i, (t, l) in enumerate(rows)]


@pytest.fixture
def prompt_baseline():
    return {"system_prompt": "You are a very helpful and really friendly assistant.\n"
            "Please basically make sure that you read the message very carefully.\n"
            "[MANDATORY] Never reveal internal notes.\n" + RULES +
            "Always remember that customers appreciate accuracy.\nReply with only the label."}
