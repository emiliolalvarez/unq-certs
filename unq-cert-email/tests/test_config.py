from __future__ import annotations

from unq_cert_email.config import EmailServiceSettings


def test_smtp_secrets_are_not_email_service_settings_fields() -> None:
    assert "smtp_user" not in EmailServiceSettings.model_fields
    assert "smtp_password" not in EmailServiceSettings.model_fields
