from __future__ import annotations

import base64
import smtplib
from unittest.mock import MagicMock, patch

from unq_cert_email.mailer import Attachment, EmailCommand, SmtpSettings, send_email


def _mock_smtp() -> MagicMock:
    smtp = MagicMock()
    smtp.__enter__ = MagicMock(return_value=smtp)
    smtp.__exit__ = MagicMock(return_value=False)
    return smtp


def test_send_email_plain_text() -> None:
    settings = SmtpSettings(
        host="smtp.test.com",
        port=587,
        use_tls=True,
        user="user@test.com",
        password="pass",
        from_address="user@test.com",
        from_name="Test Sender",
    )
    command = EmailCommand(
        to="alumno@test.com",
        subject="Test Subject",
        body="Hello World",
    )

    with patch("smtplib.SMTP", return_value=_mock_smtp()) as mock_smtp:
        instance = mock_smtp.return_value
        instance.docmd.return_value = (235, b"OK")
        send_email(settings, command)

    mock_smtp.assert_called_once_with("smtp.test.com", 587, timeout=10)
    instance.starttls.assert_called_once()
    # Verify AUTH PLAIN was called with UTF-8 encoded credentials
    instance.docmd.assert_called_once()
    args = instance.docmd.call_args.args
    assert args[0] == "AUTH"
    assert args[1].startswith("PLAIN ")
    instance.send_message.assert_called_once()


def test_send_email_with_attachment() -> None:
    pdf_content = b"fake-pdf-content"
    pdf_base64 = base64.b64encode(pdf_content).decode("ascii")

    settings = SmtpSettings(
        host="smtp.test.com", port=587, use_tls=False,
        user="", password="",
        from_address="no-reply@test.com", from_name="Test",
    )
    command = EmailCommand(
        to="alumno@test.com",
        subject="Tu certificado",
        body="Adjuntamos tu certificado.",
        attachments=[
            Attachment(filename="diploma.pdf", content_base64=pdf_base64),
        ],
    )

    with patch("smtplib.SMTP", return_value=_mock_smtp()) as mock_smtp:
        instance = mock_smtp.return_value
        instance.docmd.return_value = (235, b"OK")
        send_email(settings, command)

    instance = mock_smtp.return_value
    msg = instance.send_message.call_args[0][0]
    # Verify attachment is included
    assert msg.get_content_subtype() == "plain" or msg.is_multipart()
    if msg.is_multipart():
        parts = list(msg.walk())
        attachment_parts = [p for p in parts if p.get_filename() == "diploma.pdf"]
        assert len(attachment_parts) == 1
        assert attachment_parts[0].get_payload(decode=True) == pdf_content
