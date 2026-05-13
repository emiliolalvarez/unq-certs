from __future__ import annotations

from typing import Any

from pydantic import BaseModel, field_validator


class SignRequest(BaseModel):
    certificates: list[dict[str, Any]]

    @field_validator("certificates")
    @classmethod
    def _at_least_one(cls, v: list) -> list:
        if not v:
            raise ValueError("certificates must contain at least one entry")
        return v


class SignedCertificateResult(BaseModel):
    id: str
    filename: str
    certificate: dict[str, Any]
    tx_hash: str | None = None
    saved: bool | None = None


class SignResponse(BaseModel):
    merkle_root: str | None = None
    tx_hash: str | None = None
    certificates: list[SignedCertificateResult]
