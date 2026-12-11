"""Experiment state machine (PRD §14.1). State transitions must be validated."""
from __future__ import annotations

from evotune.core.types import ExperimentStatus as S

TRANSITIONS: dict[S, set[S]] = {
    S.DRAFT: {S.QUEUED, S.VALIDATION_FAILED},
    S.QUEUED: {S.RUNNING, S.STOPPED, S.VALIDATION_FAILED, S.FAILED},
    S.RUNNING: {S.STOPPING, S.COMPLETED, S.FAILED, S.BUDGET_EXHAUSTED, S.VALIDATION_FAILED, S.STOPPED},
    S.STOPPING: {S.STOPPED, S.COMPLETED, S.FAILED, S.BUDGET_EXHAUSTED},
    S.STOPPED: {S.QUEUED},            # resume
    S.BUDGET_EXHAUSTED: {S.QUEUED},   # resume after budget raised
    S.FAILED: {S.QUEUED},             # resume from last checkpoint
    S.COMPLETED: set(),
    S.VALIDATION_FAILED: {S.DRAFT},   # edit config and retry
}
TERMINAL = {S.COMPLETED, S.FAILED, S.BUDGET_EXHAUSTED, S.VALIDATION_FAILED, S.STOPPED}
RESUMABLE = {S.STOPPED, S.BUDGET_EXHAUSTED, S.FAILED}


class InvalidTransition(ValueError):
    pass


def can_transition(src: S | str, dst: S | str) -> bool:
    return S(dst) in TRANSITIONS[S(src)]


def validate_transition(src: S | str, dst: S | str) -> S:
    if not can_transition(src, dst):
        raise InvalidTransition(f"invalid transition {S(src).value} -> {S(dst).value}")
    return S(dst)
