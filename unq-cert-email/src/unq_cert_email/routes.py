from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr

from . import crypto as _crypto
from .db import (
    create_sending_account,
    delete_sending_account,
    get_default_sending_account,
    get_sending_account,
    get_smtp_credentials_override,
    list_sending_accounts,
    set_default_sending_account,
    update_sending_account,
    upsert_email_settings,
)
from .mailer import Attachment

logger = logging.getLogger(__name__)

router = APIRouter()


# ── Request / Response schemas ──


class UpdateEmailSettingsRequest(BaseModel):
    smtp_user: EmailStr
    smtp_password: str = ""


class EmailSettingsView(BaseModel):
    smtp_user: str | None
    smtp_password_set: bool


class SendingAccountCreateRequest(BaseModel):
    from_name: str
    from_address: EmailStr
    smtp_host: str
    smtp_port: int
    smtp_use_tls: bool = True
    smtp_user: str
    smtp_password: str
    is_default: bool = False


class SendingAccountUpdateRequest(BaseModel):
    from_name: str | None = None
    from_address: EmailStr | None = None
    smtp_host: str | None = None
    smtp_port: int | None = None
    smtp_use_tls: bool | None = None
    smtp_user: str | None = None
    smtp_password: str | None = None
    is_default: bool | None = None


class SendingAccountView(BaseModel):
    id: int
    from_name: str
    from_address: EmailStr
    smtp_host: str
    smtp_port: int
    smtp_use_tls: bool
    smtp_user: str
    smtp_password_set: bool
    is_default: bool


class SendEmailRequest(BaseModel):
    to: EmailStr
    subject: str
    body: str
    attachments: list[Attachment] = []
    sending_account_id: int | None = None


class SendEmailResponse(BaseModel):
    status: str = "queued"
    sent_to: str


@dataclass
class EmailCommand:
    to: str
    subject: str
    body: str
    attachments: list[Attachment] | None = None


def _account_view(row: dict[str, object]) -> SendingAccountView:
    return SendingAccountView(
        id=int(row["id"]),
        from_name=str(row["from_name"]),
        from_address=str(row["from_address"]),
        smtp_host=str(row["smtp_host"]),
        smtp_port=int(row["smtp_port"]),
        smtp_use_tls=bool(row["smtp_use_tls"]),
        smtp_user=str(row["smtp_user"]),
        smtp_password_set=row.get("smtp_password_encrypted") is not None,
        is_default=bool(row["is_default"]),
    )


def _resolve_sending_account_id(conn_factory, requested_id: int | None) -> int:
    if requested_id is not None:
        account = get_sending_account(conn_factory, requested_id)
        if account is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Sending account not found",
            )
        return int(account["id"])

    account = get_default_sending_account(conn_factory)
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No sending account is configured",
        )
    return int(account["id"])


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


@router.get("/v1/email/sending-accounts", response_model=list[SendingAccountView])
async def get_sending_accounts(request: Request) -> list[SendingAccountView]:
    rows = list_sending_accounts(request.app.state.conn_factory)
    return [_account_view(row) for row in rows]


@router.post(
    "/v1/email/sending-accounts",
    response_model=SendingAccountView,
    status_code=status.HTTP_201_CREATED,
)
async def post_sending_account(
    body: SendingAccountCreateRequest,
    request: Request,
) -> SendingAccountView:
    encrypted_password = _crypto.encrypt_password(
        body.smtp_password,
        request.app.state.settings.auth_secret,
    )
    account = create_sending_account(
        request.app.state.conn_factory,
        from_name=body.from_name,
        from_address=str(body.from_address),
        smtp_host=body.smtp_host,
        smtp_port=body.smtp_port,
        smtp_use_tls=body.smtp_use_tls,
        smtp_user=body.smtp_user,
        smtp_password_encrypted=encrypted_password,
        is_default=body.is_default,
    )
    return _account_view(account)


@router.get("/v1/email/sending-accounts/{account_id}", response_model=SendingAccountView)
async def get_sending_account_by_id(account_id: int, request: Request) -> SendingAccountView:
    account = get_sending_account(request.app.state.conn_factory, account_id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sending account not found")
    return _account_view(account)


@router.put("/v1/email/sending-accounts/{account_id}", response_model=SendingAccountView)
async def put_sending_account(
    account_id: int,
    body: SendingAccountUpdateRequest,
    request: Request,
) -> SendingAccountView:
    updates = body.model_dump(exclude_unset=True, exclude={"smtp_password"})
    if "from_address" in updates:
        updates["from_address"] = str(updates["from_address"])
    encrypted_password = None
    if body.smtp_password:
        encrypted_password = _crypto.encrypt_password(
            body.smtp_password,
            request.app.state.settings.auth_secret,
        )
    account = update_sending_account(
        request.app.state.conn_factory,
        account_id=account_id,
        updates=updates,
        smtp_password_encrypted=encrypted_password,
    )
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sending account not found")
    return _account_view(account)


@router.delete("/v1/email/sending-accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_sending_account(account_id: int, request: Request) -> Response:
    deleted = delete_sending_account(request.app.state.conn_factory, account_id=account_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sending account not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/v1/email/sending-accounts/{account_id}/default", response_model=SendingAccountView)
async def make_default_sending_account(account_id: int, request: Request) -> SendingAccountView:
    account = set_default_sending_account(request.app.state.conn_factory, account_id=account_id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sending account not found")
    return _account_view(account)


@router.post("/v1/email/send", status_code=status.HTTP_202_ACCEPTED)
async def send_email(
    body: SendEmailRequest,
    request: Request,
) -> SendEmailResponse:
    sending_account_id = _resolve_sending_account_id(
        request.app.state.conn_factory,
        body.sending_account_id,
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
        "sending_account_id": sending_account_id,
    }, ensure_ascii=False)

    await request.app.state.publisher.publish(message_body.encode("utf-8"))

    return SendEmailResponse(sent_to=str(body.to))
