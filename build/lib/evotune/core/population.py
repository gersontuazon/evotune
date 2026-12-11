"""Population bookkeeping: candidate ids, archive and fingerprint dedup index."""
from __future__ import annotations

from typing import Any, Iterable, Optional

from evotune.core.types import Candidate, fingerprint


class Population:
    def __init__(self):
        self.archive: dict[str, Candidate] = {}
        self.by_fp: dict[str, str] = {}  # fingerprint -> first evaluated candidate id
        self.current: list[str] = []
        self._next = 0

    def new_id(self) -> str:
        self._next += 1
        return f"c{self._next:05d}"

    def add(self, config: dict[str, Any], generation: int, operator: str,
            parent_ids: Optional[list[str]] = None, is_baseline: bool = False) -> Candidate:
        c = Candidate(id=self.new_id(), config=config, generation=generation, operator=operator,
                      parent_ids=parent_ids or [], is_baseline=is_baseline)
        self.archive[c.id] = c
        return c

    def lookup_evaluated(self, config: dict[str, Any]) -> Optional[Candidate]:
        cid = self.by_fp.get(fingerprint(config))
        return self.archive.get(cid) if cid else None

    def register_evaluated(self, c: Candidate) -> None:
        self.by_fp.setdefault(c.fingerprint, c.id)

    def members(self) -> list[Candidate]:
        return [self.archive[i] for i in self.current]

    def set_current(self, cands: Iterable[Candidate]) -> None:
        self.current = [c.id for c in cands]

    def state(self) -> dict[str, Any]:
        return {"archive": {k: v.model_dump(mode="json") for k, v in self.archive.items()},
                "by_fp": self.by_fp, "current": self.current, "next": self._next}

    @classmethod
    def from_state(cls, st: dict[str, Any]) -> "Population":
        p = cls()
        p.archive = {k: Candidate(**v) for k, v in st["archive"].items()}
        p.by_fp = dict(st["by_fp"])
        p.current = list(st["current"])
        p._next = st["next"]
        return p
