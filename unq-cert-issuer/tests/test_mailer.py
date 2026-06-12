from __future__ import annotations

import base64
import smtplib
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from unq_cert_issuer.mailer import send_certificate_email


def _make_settings(**overrides) -> MagicMock:
    settings = MagicMock()
    settings.smtp_host = "smtp.test.com"
    settings.smtp_port = 587
    settings.smtp_use_tls = True
    settings.smtp_from_address = "no-reply@unq.edu.ar"
    settings.smtp_from_name = "Universidad Nacional de Quilmes"
    settings.smtp_user = ""
    settings.smtp_password = ""
    for key, value in overrides.items():
        setattr(settings, key, value)
    return settings


def _mock_smtp():
    instance = MagicMock()
    instance.docmd.return_value = (235, b"Authentication successful")
    cls = MagicMock()
    cls.return_value.__enter__.return_value = instance
    return cls, instance


def test_send_certificate_email_builds_message_and_sends(tmp_path: Path) -> None:
    pdf_path = tmp_path / "abc-123.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy")
    settings = _make_settings()

    smtp_cls, smtp_instance = _mock_smtp()

    with patch("unq_cert_issuer.mailer.smtplib.SMTP", smtp_cls):
        send_certificate_email(
            settings=settings,
            to_email="alumno@example.com",
            recipient_name="Juan Perez",
            degree_name="Licenciatura en Sistemas",
            pdf_path=pdf_path,
            verify_url="https://localhost:8007/verify?uid=abc-123",
        )

    smtp_cls.assert_called_once_with("smtp.test.com", 587)
    smtp_instance.starttls.assert_called_once()
    smtp_instance.login.assert_not_called()
    assert smtp_instance.send_message.call_count == 1

    sent_msg = smtp_instance.send_message.call_args[0][0]
    assert sent_msg["To"] == "alumno@example.com"
    assert "Licenciatura en Sistemas" in sent_msg["Subject"]
    assert "no-reply@unq.edu.ar" in sent_msg["From"]

    body = sent_msg.get_body(preferencelist=("plain",)).get_content()
    assert "Juan Perez" in body
    assert "https://localhost:8007/verify?uid=abc-123" in body

    attachments = list(sent_msg.iter_attachments())
    assert len(attachments) == 1
    assert attachments[0].get_filename() == "abc-123.pdf"
    assert attachments[0].get_content() == b"%PDF-1.4 dummy"


def test_send_certificate_email_skips_starttls_when_disabled(tmp_path: Path) -> None:
    pdf_path = tmp_path / "abc-123.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy")
    settings = _make_settings(smtp_use_tls=False)

    smtp_cls, smtp_instance = _mock_smtp()

    with patch("unq_cert_issuer.mailer.smtplib.SMTP", smtp_cls):
        send_certificate_email(
            settings=settings,
            to_email="alumno@example.com",
            recipient_name="Juan Perez",
            degree_name="Licenciatura en Sistemas",
            pdf_path=pdf_path,
            verify_url="https://localhost:8007/verify?uid=abc-123",
        )

    smtp_instance.starttls.assert_not_called()


def test_send_certificate_email_logs_in_when_credentials_set(tmp_path: Path) -> None:
    pdf_path = tmp_path / "abc-123.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy")
    settings = _make_settings(smtp_user="smtp-user", smtp_password="smtp-pass")

    smtp_cls, smtp_instance = _mock_smtp()

    with patch("unq_cert_issuer.mailer.smtplib.SMTP", smtp_cls):
        send_certificate_email(
            settings=settings,
            to_email="alumno@example.com",
            recipient_name="Juan Perez",
            degree_name="Licenciatura en Sistemas",
            pdf_path=pdf_path,
            verify_url="https://localhost:8007/verify?uid=abc-123",
        )

    smtp_instance.ehlo_or_helo_if_needed.assert_called_once()
    expected = base64.b64encode(b"\0smtp-user\0smtp-pass").decode("ascii")
    smtp_instance.docmd.assert_called_once_with("AUTH", f"PLAIN {expected}")


def test_send_certificate_email_authenticates_with_non_ascii_password(tmp_path: Path) -> None:
    pdf_path = tmp_path / "abc-123.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy")
    settings = _make_settings(smtp_user="matias.tixeira@unq.edu.ar", smtp_password="%07E%#a%!4%Yñ")

    smtp_cls, smtp_instance = _mock_smtp()

    with patch("unq_cert_issuer.mailer.smtplib.SMTP", smtp_cls):
        send_certificate_email(
            settings=settings,
            to_email="alumno@example.com",
            recipient_name="Juan Perez",
            degree_name="Licenciatura en Sistemas",
            pdf_path=pdf_path,
            verify_url="https://localhost:8007/verify?uid=abc-123",
        )

    expected = base64.b64encode("\0matias.tixeira@unq.edu.ar\0%07E%#a%!4%Yñ".encode("utf-8")).decode("ascii")
    smtp_instance.docmd.assert_called_once_with("AUTH", f"PLAIN {expected}")


def test_send_certificate_email_raises_on_auth_failure(tmp_path: Path) -> None:
    pdf_path = tmp_path / "abc-123.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy")
    settings = _make_settings(smtp_user="smtp-user", smtp_password="smtp-pass")

    smtp_cls, smtp_instance = _mock_smtp()
    smtp_instance.docmd.return_value = (535, b"Authentication failed")

    with patch("unq_cert_issuer.mailer.smtplib.SMTP", smtp_cls):
        with pytest.raises(smtplib.SMTPAuthenticationError):
            send_certificate_email(
                settings=settings,
                to_email="alumno@example.com",
                recipient_name="Juan Perez",
                degree_name="Licenciatura en Sistemas",
                pdf_path=pdf_path,
                verify_url="https://localhost:8007/verify?uid=abc-123",
            )


def test_send_certificate_email_sanitizes_degree_name_with_crlf(tmp_path: Path) -> None:
    pdf_path = tmp_path / "abc-123.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy")
    settings = _make_settings()

    smtp_cls, smtp_instance = _mock_smtp()

    with patch("unq_cert_issuer.mailer.smtplib.SMTP", smtp_cls):
        send_certificate_email(
            settings=settings,
            to_email="alumno@example.com",
            recipient_name="Juan Perez",
            degree_name="Licenciatura\r\nBcc: evil@example.com",
            pdf_path=pdf_path,
            verify_url="https://localhost:8007/verify?uid=abc-123",
        )

    sent_msg = smtp_instance.send_message.call_args[0][0]
    subject = sent_msg["Subject"]
    assert "\r" not in subject
    assert "\n" not in subject
    assert "Licenciatura" in subject


def test_send_certificate_email_sanitizes_from_name_with_crlf(tmp_path: Path) -> None:
    pdf_path = tmp_path / "abc-123.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy")
    settings = _make_settings(smtp_from_name="UNQ\r\nBcc: evil@example.com")

    smtp_cls, smtp_instance = _mock_smtp()

    with patch("unq_cert_issuer.mailer.smtplib.SMTP", smtp_cls):
        send_certificate_email(
            settings=settings,
            to_email="alumno@example.com",
            recipient_name="Juan Perez",
            degree_name="Licenciatura en Sistemas",
            pdf_path=pdf_path,
            verify_url="https://localhost:8007/verify?uid=abc-123",
        )

    sent_msg = smtp_instance.send_message.call_args[0][0]
    from_header = sent_msg["From"]
    assert "\r" not in from_header
    assert "\n" not in from_header
    assert "UNQ" in from_header
