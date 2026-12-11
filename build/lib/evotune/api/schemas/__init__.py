"""HTTP payloads and safe error details."""
from typing import Any, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from evotune.core.config import Budget, ExperimentConfig
from evotune.core.dataset import MAX_RECORDS
from evotune.core.types import DatasetRecord

Split = Literal["dev", "holdout"]


class APIError(HTTPException):
    def __init__(self, status: int, code: str, message: str, details=None):
        super().__init__(status, {"code": code, "message": message, "details": details})


def invalid(message, details=None):
    return APIError(422, "validation_error", message, details)


class DatasetInputRecord(DatasetRecord):
    model_config = ConfigDict(extra="forbid")
    id: str | int | None = None
    expected: Any


class DatasetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=200)
    records: list[DatasetInputRecord] = Field(min_length=1, max_length=MAX_RECORDS)
    split: Split | None = None
    holdout_fraction: float | None = Field(None, ge=0, lt=1)
    seed: int = 42


class ExperimentCreate(ExperimentConfig):
    dataset_id: str = Field(min_length=1)
    model: str = Field("mock-small", min_length=1)
    provider: str = Field("mock", min_length=1)
    dataset_path: None = Field(None, exclude=True)
    holdout_dataset_path: None = Field(None, exclude=True)


class Resume(BaseModel):
    model_config = ConfigDict(extra="forbid")
    budget: Budget | None = None
