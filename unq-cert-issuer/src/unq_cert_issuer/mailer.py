from __future__ import annotations

import base64
import smtplib
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

from .config import IssuerSettings


def _sanitize_header_value(value: str) -> str:
    """Strip CR/LF characters so the value is safe to use in an email header."""
    return value.replace("\r\n", " ").replace("\r", " ").replace("\n", " ").strip()


def _auth_plain_utf8(smtp: smtplib.SMTP, user: str, password: str) -> None:
    """Authenticate via AUTH PLAIN, encoding credentials as UTF-8.

    smtplib.SMTP.login() encodes AUTH PLAIN/LOGIN credentials as ASCII,
    which raises UnicodeEncodeError for passwords containing accented
    characters (e.g. "ñ"). SASL PLAIN (RFC 4616) allows UTF-8, so the
    AUTH command is built and sent manually here.
    """
    smtp.ehlo_or_helo_if_needed()
    auth_bytes = f"\0{user}\0{password}".encode("utf-8")
    encoded = base64.b64encode(auth_bytes).decode("ascii")
    code, resp = smtp.docmd("AUTH", "PLAIN " + encoded)
    if code != 235:
        raise smtplib.SMTPAuthenticationError(code, resp)


def send_certificate_email(
    settings: IssuerSettings,
    to_email: str,
    recipient_name: str,
    degree_name: str,
    pdf_path: Path,
    verify_url: str,
) -> None:
    degree_name = _sanitize_header_value(degree_name)

    msg = EmailMessage()
    msg["Subject"] = f"Tu certificado: {degree_name}" if degree_name else "Tu certificado"
    msg["From"] = formataddr((_sanitize_header_value(settings.smtp_from_name), settings.smtp_from_address))
    msg["To"] = to_email

    greeting = f"Hola {recipient_name}," if recipient_name else "Hola,"
    intro = (
        f"Adjuntamos tu certificado: {degree_name}."
        if degree_name
        else "Adjuntamos tu certificado."
    )
    body = "\n".join(
        [
            greeting,
            "",
            intro,
            "",
            "Podes verificar su autenticidad en el siguiente enlace:",
            verify_url,
        ]
    )
    msg.set_content(body)

    msg.add_attachment(
        pdf_path.read_bytes(),
        maintype="application",
        subtype="pdf",
        filename=pdf_path.name,
    )

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls()
        if settings.smtp_user:
            _auth_plain_utf8(smtp, settings.smtp_user, settings.smtp_password)
        smtp.send_message(msg)
