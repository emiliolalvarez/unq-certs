from __future__ import annotations

from unq_cert_issuer.email_credentials_crypto import decrypt_password, encrypt_password


def test_encrypt_decrypt_roundtrip() -> None:
    secret = "test-secret"
    plaintext = "my-smtp-password-ñ"

    encrypted = encrypt_password(plaintext, secret)

    assert encrypted != plaintext
    assert decrypt_password(encrypted, secret) == plaintext


def test_different_secrets_produce_different_ciphertext() -> None:
    plaintext = "my-smtp-password"

    encrypted_a = encrypt_password(plaintext, "secret-a")
    encrypted_b = encrypt_password(plaintext, "secret-b")

    assert encrypted_a != encrypted_b
