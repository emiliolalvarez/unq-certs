from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, EmailStr

from . import crypto as _crypto
from .db import get_smtp_credentials_override, upsert_email_settings
from .mailer import Attachment, SmtpSettings

logger = logging.getLogger(__name__)

router = APIRouter()


# ── Request / Response schemas ──


class UpdateEmailSettingsRequest(BaseModel):
    smtp_user: EmailStr
    smtp_password: str = ""


class EmailSettingsView(BaseModel):
    smtp_user: str | None
    smtp_password_set: bool


class SendEmailRequest(BaseModel):
    to: EmailStr
    subject: str
    body: str
    attachments: list[Attachment] = []


class SendEmailResponse(BaseModel):
    status: str = "queued"
    sent_to: str


@dataclass
class EmailCommand:
    to: str
    subject: str
    body: str
    attachments: list[Attachment] | None = None


# ── Routes ──


@router.get("/v1/email/settings", response_model=EmailSettingsView)
async def get_email_settings(request: Request) -> EmailSettingsView:
    conn_factory = request.app.state.conn_factory
    smtp_user, encrypted = get_smtp_credentials_override(conn_factory)
    return EmailSettingsView(
        smtp_user=smtp_user,
        smtp_password_set=encrypted is not None,
    )


@router.put("/v1/email/settings", response_model=EmailSettingsView)
async def update_email_settings(
    body: UpdateEmailSettingsRequest,
    request: Request,
) -> EmailSettingsView:
    conn_factory = request.app.state.conn_factory
    current_user, current_encrypted = get_smtp_credentials_override(conn_factory)

    if not body.smtp_password and current_encrypted is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="smtp_password is required when no password has been configured yet",
        )

    if body.smtp_password:
        encrypted_password = _crypto.encrypt_password(
            body.smtp_password,
            request.app.state.settings.auth_secret,
        )
    else:
        encrypted_password = current_encrypted

    result = upsert_email_settings(
        conn_factory,
        smtp_user=str(body.smtp_user),
        smtp_password_encrypted=encrypted_password,
    )
    return EmailSettingsView(
        smtp_user=result["smtp_user"],
        smtp_password_set=result["smtp_password_encrypted"] is not None,
    )


@router.post("/v1/email/send", status_code=status.HTTP_202_ACCEPTED)
async def send_email(
    body: SendEmailRequest,
    request: Request,
) -> SendEmailResponse:
    settings: "EmailServiceSettings" = request.app.state.settings  # noqa: F821

    # Resolve SMTP config: DB override or config defaults
    override_user, override_encrypted = get_smtp_credentials_override(
        request.app.state.conn_factory
    )

    smtp_host = settings.smtp_host
    smtp_port = settings.smtp_port
    smtp_use_tls = settings.smtp_use_tls
    smtp_user = settings.smtp_user
    smtp_password = settings.smtp_password
    smtp_from_address = settings.from_address
    smtp_from_name = settings.from_name

    if override_user and override_encrypted:
        decrypted = _crypto.decrypt_password(override_encrypted, settings.auth_secret)
        smtp_user = override_user
        smtp_password = decrypted
        smtp_from_address = override_user

    if not smtp_host:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SMTP host is not configured",
        )

    command = EmailCommand(
        to=str(body.to),
        subject=body.subject,
        body=body.body,
        attachments=body.attachments if body.attachments else None,
    )

    # Publish to RabbitMQ for async sending
    message_body = json.dumps({
        "to": command.to,
        "subject": command.subject,
        "body": command.body,
        "attachments": (
            [{"filename": a.filename, "content_base64": a.content_base64, "mime_type": a.mime_type}
             for a in command.attachments]
            if command.attachments
            else []
        ),
        "smtp_host": smtp_host,
        "smtp_port": smtp_port,
        "smtp_use_tls": smtp_use_tls,
        "smtp_user": smtp_user,
        "smtp_password": smtp_password,
        "smtp_from_address": smtp_from_address,
        "smtp_from_name": smtp_from_name,
    }, ensure_ascii=False)

    await request.app.state.publisher.publish(message_body.encode("utf-8"))

    return SendEmailResponse(sent_to=str(body.to))
