"""Evaluation cache (PRD NFR-003).

Key = sha256 over provider, model+version, candidate config, dataset record content,
generation params, evaluator version + scorer spec, and seed. Any change => new key, so results
are never reused across incompatible configurations. Hits are counted separately from inference.
"""
from __future__ import annotations

import json
import os
from typing import Any, Optional

from evotune.core.types import EvalResult, fingerprint


def make_cache_key(*, provider: str, model: str, model_version: str, candidate_config: dict,
                   record: Any, generation_params: dict, evaluator_version: str,
                   scorer: dict, seed: Optional[int]) -> str:
    rec = record.model_dump() if hasattr(record, "model_dump") else record
    return fingerprint({
        "provider": provider, "model": model, "model_version": model_version,
        "candidate": candidate_config, "record": rec, "gen": generation_params,
        "evaluator_version": evaluator_version, "scorer": scorer, "seed": seed,
    })


class EvalCache:
    def __init__(self, path: Optional[str] = None):
        self.path = path
        self._data: dict[str, dict] = {}
        self.hits = 0
        self.misses = 0
        if path and os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                self._data = json.load(f)

    def get(self, key: str) -> Optional[EvalResult]:
        d = self._data.get(key)
        if d is None:
            self.misses += 1
            return None
        self.hits += 1
        r = EvalResult(**d)
        r.cache_hit = True
        return r

    def put(self, key: str, result: EvalResult) -> None:
        if result.error:  # never cache failures
            return
        d = result.model_dump()
        d["cache_hit"] = False
        self._data[key] = d

    def __len__(self) -> int:
        return len(self._data)

    def save(self) -> None:
        if self.path:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._data, f)
            os.replace(tmp, self.path)

    def stats(self) -> dict[str, int]:
        return {"entries": len(self._data), "hits": self.hits, "misses": self.misses}
