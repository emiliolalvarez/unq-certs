from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import aio_pika
from fastapi import APIRouter, HTTPException, Query, Request

from .builder import build_unsigned_certificate
from .models import (
    BatchCertificateResult,
    BatchRequest,
    BatchResponse,
    CertificateRequest,
    CertificateResponse,
    CertificateResult,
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
        cert = build_unsigned_certificate(template=template, recipient=recipient)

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
        return engine.get_template(name)
    except TemplateNotFoundError:
        raise HTTPException(status_code=404, detail=f"Template '{name}' not found")


@router.get("/ui/upload", include_in_schema=False)
async def upload_ui(request: Request):
    engine = request.app.state.engine
    jinja = request.app.state.ui_templates
    return jinja.TemplateResponse(
        request=request,
        name="index.html",
        context={"template_names": engine.list_templates()},
    )


@router.post("/v1/certificates/batch", response_model=BatchResponse)
async def create_certificates_batch(
    body: BatchRequest,
    request: Request,
) -> BatchResponse:
    engine = request.app.state.engine
    validator = request.app.state.validator
    settings = request.app.state.settings
    channel: aio_pika.abc.AbstractChannel = request.app.state.rabbitmq_channel

    results: list[BatchCertificateResult] = []

    for idx, recipient in enumerate(body.certificates):
        errors = engine.validate_recipient(body.template, recipient)
        if errors:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": f"Recipient at index {idx} is missing required fields",
                    "errors": errors,
                },
            )

        cert = build_unsigned_certificate(template=body.template, recipient=recipient)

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

        cert_uuid = cert["id"].replace("urn:uuid:", "")
        filename = f"{cert_uuid}.json"

        await channel.default_exchange.publish(
            aio_pika.Message(
                body=json.dumps(cert).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                content_type="application/json",
            ),
            routing_key=settings.rabbitmq_queue,
        )

        results.append(
            BatchCertificateResult(
                id=cert["id"],
                filename=filename,
                queued=True,
            )
        )

    return BatchResponse(certificates=results)


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
