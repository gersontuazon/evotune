"""Dataset loading/validation (JSONL / JSON list / YAML list). Treated as untrusted input."""
from __future__ import annotations

import json
import os
from typing import Any

import yaml

from evotune.core.types import DatasetRecord

MAX_RECORDS = 100_000
MAX_FILE_BYTES = 50 * 1024 * 1024


def parse_records(rows: list[Any]) -> list[DatasetRecord]:
    out = []
    for i, r in enumerate(rows):
        if not isinstance(r, dict):
            raise ValueError(f"record {i}: expected an object")
        r = dict(r)
        r.setdefault("id", f"r{i + 1:05d}")
        r["id"] = str(r["id"])
        if "input" not in r:
            raise ValueError(f"record {r['id']}: missing 'input'")
        r["input"] = str(r["input"])
        out.append(DatasetRecord(**{k: r[k] for k in ("id", "input", "expected", "metadata") if k in r}))
    if len(out) > MAX_RECORDS:
        raise ValueError("too many records")
    return out


def load_records(path: str) -> list[DatasetRecord]:
    if os.path.getsize(path) > MAX_FILE_BYTES:
        raise ValueError("dataset file too large")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if path.endswith(".jsonl"):
        rows = [json.loads(ln) for ln in text.splitlines() if ln.strip()]
    elif path.endswith(".json"):
        rows = json.loads(text)
    elif path.endswith((".yaml", ".yml")):
        rows = yaml.safe_load(text)
    else:
        raise ValueError("unsupported dataset file type (use .jsonl, .json, .yaml)")
    if isinstance(rows, dict) and "records" in rows:
        rows = rows["records"]
    if not isinstance(rows, list):
        raise ValueError("dataset must be a list of records")
    return parse_records(rows)
