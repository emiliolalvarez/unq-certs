from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request

from .builder import build_unsigned_certificate
from .models import (
    CertificateRequest,
    CertificateResponse,
    CertificateResult,
    ErrorDetail,
    ValidationResult,
)
from .template_engine import TemplateNotFoundError

router = APIRouter()


@router.post("/v1/certificates/unsigned", response_model=CertificateResponse)
async def create_unsigned_certificates(
    body: CertificateRequest,
    request: Request,
    save: bool = Query(default=False, description="Write certificates to disk"),
) -> CertificateResponse:
    engine = request.app.state.engine
    validator = request.app.state.validator
    settings = request.app.state.settings

    # Resolve template
    try:
        template = engine.resolve(body.template)
    except TemplateNotFoundError as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "message": f"Template '{exc.name}' not found",
                "available": exc.available,
            },
        )

    results: list[CertificateResult] = []

    for idx, recipient in enumerate(body.recipients):
        # Validate recipient has required fields
        errors = engine.validate_recipient(template, recipient)
        if errors:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": f"Recipient at index {idx} is missing required fields",
                    "errors": errors,
                },
            )

        # Build unsigned certificate
        cert = build_unsigned_certificate(
            template=template,
            recipient=recipient,
            issuer_id=settings.issuer_id,
            nonce=settings.nonce,
        )

        # Validate against schema
        validation: ValidationResult | None = None
        if settings.validate_certificates and validator is not None:
            schema_errors = validator.validate(cert, ignore_proof=True)
            if schema_errors:
                raise HTTPException(
                    status_code=400,
                    detail={
                        "message": f"Certificate for recipient at index {idx} failed schema validation",
                        "errors": schema_errors,
                    },
                )
            validation = ValidationResult(schema_valid=True)

        # Extract uuid from cert id
        cert_uuid = cert["id"].replace("urn:uuid:", "")
        filename = f"{cert_uuid}.json"

        # Save to disk if requested
        saved: bool | None = None
        if save:
            output_path = Path(settings.output_dir) / filename
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w") as f:
                json.dump(cert, f)
            saved = True

        results.append(
            CertificateResult(
                id=cert["id"],
                filename=filename,
                certificate=cert,
                validation=validation,
                saved=saved,
            )
        )

    return CertificateResponse(certificates=results)


@router.get("/v1/templates")
async def list_templates(request: Request) -> dict[str, Any]:
    engine = request.app.state.engine
    return {"templates": engine.list_templates()}


@router.get("/v1/templates/{name}")
async def get_template(name: str, request: Request) -> dict[str, Any]:
    engine = request.app.state.engine
    try:
        template = engine.get_template(name)
    except TemplateNotFoundError:
        raise HTTPException(status_code=404, detail=f"Template '{name}' not found")
    return template.model_dump()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
