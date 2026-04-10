from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, field_validator


class FieldType(str, Enum):
    STRING = "string"
    ID_OBJECT = "id_object"
    NUMBER = "number"
    BOOLEAN = "boolean"


class TemplateFieldDef(BaseModel):
    source: str
    type: FieldType = FieldType.STRING
    required: bool = True


class DisplayConfig(BaseModel):
    content_media_type: str = "text/html"


class CredentialSubjectTemplate(BaseModel):
    id_source: str = "pubkey"
    fields: dict[str, TemplateFieldDef]


class TemplateModel(BaseModel):
    context: list[Any]
    type: list[str]
    issuer: str | None = None
    nonce: str | None = None
    display: DisplayConfig = DisplayConfig()
    credential_subject: CredentialSubjectTemplate
    name_source: str
    display_content_source: str


class CertificateRequest(BaseModel):
    template: str | TemplateModel
    recipients: list[dict[str, Any]]

    @field_validator("recipients")
    @classmethod
    def _at_least_one(cls, v: list) -> list:
        if not v:
            raise ValueError("recipients must contain at least one entry")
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


class ErrorDetail(BaseModel):
    field: str | None = None
    message: str
    schema_path: str | None = None
