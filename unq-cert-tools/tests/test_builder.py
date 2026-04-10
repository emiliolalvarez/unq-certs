from __future__ import annotations

from pathlib import Path

from unq_cert_tools.models import TemplateModel
from unq_cert_tools.builder import build_unsigned_certificate


GOLDEN_KEYS = [
    "@context", "type", "issuer", "issuanceDate", "id",
    "credentialSubject", "nonce", "display", "name",
]


def _load_template() -> TemplateModel:
    import json
    tmpl_path = Path(__file__).parent / "fixtures" / "sample_template.json"
    with open(tmpl_path) as f:
        return TemplateModel.model_validate(json.load(f))


def test_build_produces_all_required_keys(sample_recipient: dict):
    template = _load_template()
    cert = build_unsigned_certificate(
        template=template,
        recipient=sample_recipient,
        issuer_id="did:web:test.example.com",
        nonce="sec:nonce",
    )
    for key in GOLDEN_KEYS:
        assert key in cert, f"Missing key: {key}"


def test_build_key_order_matches_golden(sample_recipient: dict):
    template = _load_template()
    cert = build_unsigned_certificate(
        template=template,
        recipient=sample_recipient,
        issuer_id="did:web:test.example.com",
        nonce="sec:nonce",
    )
    assert list(cert.keys()) == GOLDEN_KEYS


def test_build_credential_subject_fields(sample_recipient: dict):
    template = _load_template()
    cert = build_unsigned_certificate(
        template=template,
        recipient=sample_recipient,
        issuer_id="did:web:test.example.com",
        nonce="sec:nonce",
    )
    subj = cert["credentialSubject"]
    assert subj["id"] == "ecdsa-koblitz-pubkey:msBCHdwaQ7N2ypBYupkp6uNxtr9Pg76imj"
    assert subj["name"] == "Juan Pérez"
    assert subj["alumniOf"] == {"id": "https://www.unq.edu.ar"}
    assert subj["finalGrade"] == "9.5"
    assert subj["educationalCredentialAwarded"] == "Licenciado en Informática"


def test_build_display_and_name(sample_recipient: dict):
    template = _load_template()
    cert = build_unsigned_certificate(
        template=template,
        recipient=sample_recipient,
        issuer_id="did:web:test.example.com",
        nonce="sec:nonce",
    )
    assert cert["display"]["contentMediaType"] == "text/html"
    assert cert["display"]["content"] == "<div>test</div>"
    assert cert["name"] == "Licenciado en Informática"


def test_build_id_is_urn_uuid(sample_recipient: dict):
    template = _load_template()
    cert = build_unsigned_certificate(
        template=template,
        recipient=sample_recipient,
        issuer_id="did:web:test.example.com",
        nonce="sec:nonce",
    )
    assert cert["id"].startswith("urn:uuid:")


def test_build_issuer_from_config(sample_recipient: dict):
    template = _load_template()
    cert = build_unsigned_certificate(
        template=template,
        recipient=sample_recipient,
        issuer_id="did:web:test.example.com",
        nonce="sec:nonce",
    )
    # Template has no issuer set, so config issuer is used
    assert cert["issuer"] == "did:web:test.example.com"


def test_build_issuer_template_overrides_config(sample_recipient: dict):
    template = _load_template()
    template.issuer = "did:web:override.example.com"
    cert = build_unsigned_certificate(
        template=template,
        recipient=sample_recipient,
        issuer_id="did:web:test.example.com",
        nonce="sec:nonce",
    )
    assert cert["issuer"] == "did:web:override.example.com"


def test_build_context_matches_golden(sample_recipient: dict):
    template = _load_template()
    cert = build_unsigned_certificate(
        template=template,
        recipient=sample_recipient,
        issuer_id="did:web:test.example.com",
        nonce="sec:nonce",
    )
    ctx = cert["@context"]
    assert ctx[0] == "https://www.w3.org/2018/credentials/v1"
    assert ctx[1] == "https://w3id.org/blockcerts/v3"
    assert isinstance(ctx[2], dict)
    assert "alumniOf" in ctx[2]
