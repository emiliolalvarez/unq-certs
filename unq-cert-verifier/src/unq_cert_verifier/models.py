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


class CertificateInfo(BaseModel):
    name: str = ""
    recipient_name: str = ""
    degree: str = ""
    grade: str = ""
    institution: str = ""
    issuer: str = ""
    issuer_name: str = ""
    issuer_image: str = ""  # data:image/png;base64,... or URL
    issuance_date: str = ""
    tx_hash: str = ""
    explorer_url: str = ""


class VerifyResponse(BaseModel):
    valid: bool
    steps: list[StepResult]
    certificate_info: CertificateInfo | None = None
