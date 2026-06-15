from __future__ import annotations

import base64
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr


@dataclass
class Attachment:
    filename: str
    content_base64: str
    mime_type: str = "application/pdf"


@dataclass
class EmailCommand:
    to: str
    subject: str
    body: str
    attachments: list[Attachment] | None = None


@dataclass
class SmtpSettings:
    host: str
    port: int
    use_tls: bool
    user: str
    password: str
    from_address: str
    from_name: str = "Universidad Nacional de Quilmes"


def _sanitize_header_value(value: str) -> str:
    """Strip CR/LF characters so the value is safe to use in an email header."""
    return value.replace("\r\n", " ").replace("\r", " ").replace("\n", " ").strip()


def _auth_plain_utf8(smtp: smtplib.SMTP, user: str, password: str) -> None:
    smtp.ehlo_or_helo_if_needed()
    auth_bytes = f"\0{user}\0{password}".encode("utf-8")
    encoded = base64.b64encode(auth_bytes).decode("ascii")
    code, resp = smtp.docmd("AUTH", "PLAIN " + encoded)
    if code != 235:
        raise smtplib.SMTPAuthenticationError(code, resp)


def send_email(settings: SmtpSettings, command: EmailCommand) -> None:
    msg = EmailMessage()
    msg["Subject"] = _sanitize_header_value(command.subject)
    msg["From"] = formataddr(
        (_sanitize_header_value(settings.from_name), settings.from_address)
    )
    msg["To"] = command.to
    msg.set_content(command.body)

    if command.attachments:
        for attachment in command.attachments:
            decoded = base64.b64decode(attachment.content_base64)
            maintype, subtype = attachment.mime_type.split("/", 1)
            msg.add_attachment(
                decoded,
                maintype=maintype,
                subtype=subtype,
                filename=attachment.filename,
            )

    with smtplib.SMTP(settings.host, settings.port, timeout=10) as smtp:
        if settings.use_tls:
            smtp.starttls()
        if settings.user:
            _auth_plain_utf8(smtp, settings.user, settings.password)
        smtp.send_message(msg)
