from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel


class StepStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    SKIP = "skip"


class StepResult(BaseModel):
    name: str
    status: StepStatus
    message: str = ""


class VerifyRequest(BaseModel):
    certificate: dict[str, Any]


class VerifyResponse(BaseModel):
    valid: bool
    steps: list[StepResult]
