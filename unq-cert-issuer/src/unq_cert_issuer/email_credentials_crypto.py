from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet


def _derive_fernet_key(secret: str) -> bytes:
    return base64.urlsafe_b64encode(hashlib.sha256(secret.encode("utf-8")).digest())


def encrypt_password(plaintext: str, secret: str) -> str:
    return Fernet(_derive_fernet_key(secret)).encrypt(plaintext.encode("utf-8")).decode("ascii")


def decrypt_password(token: str, secret: str) -> str:
    return Fernet(_derive_fernet_key(secret)).decrypt(token.encode("ascii")).decode("utf-8")
