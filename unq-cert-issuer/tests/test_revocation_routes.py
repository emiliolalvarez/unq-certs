from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from unq_cert_issuer.routes import (
    RevokeRequest,
    get_revocation_status_list,
    revoke_issued_certificate,
)


def test_revoke_issued_certificate_ok(monkeypatch):
    monkeypatch.setattr("unq_cert_issuer.routes.revoke_certificate", lambda certificate_id, reason=None: True)

    result = asyncio.run(revoke_issued_certificate(10, RevokeRequest(reason="fraud")))

    assert result["status"] == "ok"
    assert result["certificate_id"] == 10
    assert result["revoked"] is True


def test_revoke_issued_certificate_not_found(monkeypatch):
    monkeypatch.setattr("unq_cert_issuer.routes.revoke_certificate", lambda certificate_id, reason=None: False)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(revoke_issued_certificate(999, RevokeRequest(reason=None)))
    assert exc.value.status_code == 404


def test_get_revocation_status_list_credential(monkeypatch):
    monkeypatch.setattr(
        "unq_cert_issuer.routes.get_revocation_list_summary",
        lambda list_number: {
            "list_number": list_number,
            "capacity": 16,
            "next_index": 5,
            "version": 2,
            "revoked_indices": [1, 3],
        },
    )
    monkeypatch.setattr(
        "unq_cert_issuer.routes.sign_status_list_credential",
        lambda credential, private_key_path, verification_method: {
            **credential,
            "proof": {
                "type": "DataIntegrityProof",
                "cryptosuite": "ethereum-personal-sign-2023",
                "verificationMethod": verification_method,
                "proofValue": "00",
            },
        },
    )

    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(
                settings=SimpleNamespace(
                    revocation_base_url="https://issuer.example/status/revocation",
                    verification_method="did:web:issuer.example#key-1",
                    private_key_path="/tmp/fake.key",
                )
            )
        )
    )

    result = asyncio.run(get_revocation_status_list(1, request=request))

    assert result["id"] == "https://issuer.example/status/revocation/1"
    assert "StatusList2021Credential" in result["type"]
    assert result["credentialSubject"]["statusPurpose"] == "revocation"
    assert result["proof"]["cryptosuite"] == "ethereum-personal-sign-2023"
