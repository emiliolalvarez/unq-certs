from __future__ import annotations

from typing import Any

from pydantic import BaseModel, field_validator


class CertificateRequest(BaseModel):
    template: str | dict[str, Any]
    recipients: list[dict[str, Any]]

    @field_validator("recipients")
    @classmethod
    def _at_least_one(cls, v: list) -> list:
        if not v:
            raise ValueError("recipients must contain at least one entry")
        return v


class BatchRequest(BaseModel):
    """Used by the CSV upload UI: template is always the full JSON, always saves to disk."""

    certificates: list[dict[str, Any]]
    template: dict[str, Any]

    @field_validator("certificates")
    @classmethod
    def _at_least_one(cls, v: list) -> list:
        if not v:
            raise ValueError("certificates must contain at least one entry")
        return v


class ValidationResult(BaseModel):
    schema_valid: bool
    schema_version: str = "blockcerts-v3"


class CertificateResult(BaseModel):
    id: str
    filename: str
    certificate: dict[str, Any]
    validation: ValidationResult | None = None
    saved: bool | None = None


class CertificateResponse(BaseModel):
    certificates: list[CertificateResult]


class BatchCertificateResult(BaseModel):
    id: str
    filename: str
    queued: bool


class BatchResponse(BaseModel):
    certificates: list[BatchCertificateResult]
