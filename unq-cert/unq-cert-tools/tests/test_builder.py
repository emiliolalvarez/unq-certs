from __future__ import annotations

import json
from pathlib import Path

from unq_cert_tools.builder import build_unsigned_certificate

FIXTURES = Path(__file__).parent / "fixtures"

GOLDEN_KEYS = [
    "@context", "type", "issuer", "issuanceDate", "id",
    "credentialSubject", "nonce", "display", "name",
]


def _load_template() -> dict:
    with open(FIXTURES / "sample_template.json") as f:
        return json.load(f)


def test_build_produces_all_required_keys(sample_recipient: dict):
    cert = build_unsigned_certificate(_load_template(), sample_recipient)
    for key in GOLDEN_KEYS:
        assert key in cert, f"Missing key: {key}"


def test_build_key_order_matches_golden(sample_recipient: dict):
    cert = build_unsigned_certificate(_load_template(), sample_recipient)
    assert list(cert.keys()) == GOLDEN_KEYS


def test_build_placeholders_replaced(sample_recipient: dict):
    cert = build_unsigned_certificate(_load_template(), sample_recipient)
    subj = cert["credentialSubject"]
    assert subj["id"] == "ecdsa-koblitz-pubkey:msBCHdwaQ7N2ypBYupkp6uNxtr9Pg76imj"
    assert subj["name"] == "Juan Pérez"
    assert subj["alumniOf"] == {"id": "https://www.unq.edu.ar"}
    assert subj["finalGrade"] == "9.5"
    assert subj["educationalCredentialAwarded"] == "Licenciado en Informática"


def test_build_display_and_name(sample_recipient: dict):
    cert = build_unsigned_certificate(_load_template(), sample_recipient)
    assert cert["display"]["contentMediaType"] == "text/html"
    assert cert["display"]["content"] == "<div>test</div>"
    assert cert["name"] == "Licenciado en Informática"


def test_build_id_is_urn_uuid(sample_recipient: dict):
    cert = build_unsigned_certificate(_load_template(), sample_recipient)
    assert cert["id"].startswith("urn:uuid:")
    # No leftover placeholder
    assert "*|" not in cert["id"]


def test_build_date_replaced(sample_recipient: dict):
    cert = build_unsigned_certificate(_load_template(), sample_recipient)
    assert "*|" not in cert["issuanceDate"]
    assert "T" in cert["issuanceDate"]
    assert cert["issuanceDate"].endswith("Z")


def test_build_no_leftover_placeholders(sample_recipient: dict):
    cert = build_unsigned_certificate(_load_template(), sample_recipient)
    raw = json.dumps(cert)
    assert "*|" not in raw, f"Leftover placeholders found in output: {raw}"


def test_build_context_matches_signed_cert(sample_recipient: dict):
    cert = build_unsigned_certificate(_load_template(), sample_recipient)
    ctx = cert["@context"]
    assert ctx[0] == "https://www.w3.org/2018/credentials/v1"
    assert isinstance(ctx[1], dict)
    assert "alumniOf" in ctx[1]
    assert ctx[2] == "https://w3id.org/security/data-integrity/v2"
    assert ctx[3] == "https://w3id.org/blockcerts/v3.1"


def test_build_issuer_from_template(sample_recipient: dict):
    cert = build_unsigned_certificate(_load_template(), sample_recipient)
    assert cert["issuer"] == "did:web:emiliolalvarez.github.io"
