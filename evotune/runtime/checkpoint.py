"""JSON checkpoint store (incremental, atomic writes). The runner produces/consumes plain dicts."""
from __future__ import annotations

import json
import os
from typing import Any, Optional


class CheckpointStore:
    """In-memory store with optional JSON file persistence (one file per experiment)."""

    def __init__(self, directory: Optional[str] = None):
        self.directory = directory
        self._mem: dict[str, dict[str, Any]] = {}
        if directory:
            os.makedirs(directory, exist_ok=True)

    def _path(self, key: str) -> str:
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in key)
        return os.path.join(self.directory or ".", f"{safe}.checkpoint.json")

    def save(self, key: str, state: dict[str, Any]) -> None:
        data = json.loads(json.dumps(state, default=str))  # ensure JSON-safe deep copy
        self._mem[key] = data
        if self.directory:
            p = self._path(key)
            with open(p + ".tmp", "w", encoding="utf-8") as f:
                json.dump(data, f)
            os.replace(p + ".tmp", p)

    def load(self, key: str) -> Optional[dict[str, Any]]:
        if key in self._mem:
            return json.loads(json.dumps(self._mem[key]))
        if self.directory and os.path.exists(self._path(key)):
            with open(self._path(key), encoding="utf-8") as f:
                return json.load(f)
        return None

    def delete(self, key: str) -> None:
        self._mem.pop(key, None)
        if self.directory and os.path.exists(self._path(key)):
            os.remove(self._path(key))
