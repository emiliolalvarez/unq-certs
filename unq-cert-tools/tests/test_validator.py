from __future__ import annotations

from pathlib import Path

from unq_cert_tools.validator import CertificateValidator


SCHEMA_PATH = Path(__file__).parent.parent / "schemas" / "blockcerts-v3.json"


def _valid_cert() -> dict:
    return {
        "@context": [
            "https://www.w3.org/2018/credentials/v1",
            "https://w3id.org/blockcerts/v3",
        ],
        "type": ["VerifiableCredential", "BlockcertsCredential"],
        "issuer": "did:web:test.example.com",
        "issuanceDate": "2025-01-01T00:00:00Z",
        "id": "urn:uuid:12345678-1234-1234-1234-123456789abc",
        "credentialSubject": {"id": "test-pubkey", "name": "Test User"},
        "nonce": "sec:nonce",
        "display": {"contentMediaType": "text/html", "content": "<p>test</p>"},
        "name": "Test Cert",
    }


def test_valid_cert_passes():
    v = CertificateValidator(SCHEMA_PATH)
    errors = v.validate(_valid_cert(), ignore_proof=True)
    assert errors == []


def test_missing_nonce_fails():
    v = CertificateValidator(SCHEMA_PATH)
    cert = _valid_cert()
    del cert["nonce"]
    errors = v.validate(cert, ignore_proof=True)
    assert len(errors) > 0
    assert any("nonce" in e for e in errors)


def test_missing_id_fails():
    v = CertificateValidator(SCHEMA_PATH)
    cert = _valid_cert()
    del cert["id"]
    errors = v.validate(cert, ignore_proof=True)
    assert len(errors) > 0


def test_ignore_proof_true_no_proof_needed():
    v = CertificateValidator(SCHEMA_PATH)
    cert = _valid_cert()
    # No proof field — should pass with ignore_proof=True
    errors = v.validate(cert, ignore_proof=True)
    assert errors == []


def test_ignore_proof_false_proof_required():
    v = CertificateValidator(SCHEMA_PATH)
    cert = _valid_cert()
    # No proof field — should fail with ignore_proof=False
    errors = v.validate(cert, ignore_proof=False)
    assert len(errors) > 0
    assert any("proof" in e for e in errors)
