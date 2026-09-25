"""credentialStatus must be covered by the hash that gets anchored.

The certificate points at a revocation list and a position within it. If those
fields are not part of the canonicalized document, the Merkle proof does not
cover them, and a revoked certificate could be re-pointed at an attacker's list
while still verifying.

They are only covered if the @context defines their terms: JSON-LD drops
unmapped terms during URDNA2015 canonicalization. pyld drops them silently —
issuer and verifier agree, so nothing looks wrong — while jsonld.js aborts.
That asymmetry is why this went unnoticed until a third-party implementation
was used.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest
from pyld import jsonld

from unq_cert_issuer.actions.canonicalize import _build_document_loader

TEMPLATE = Path(__file__).resolve().parents[1].parent / "unq-cert-tools" / "templates" / "academic-degree.json"


def _canonical_hash(document: dict) -> str:
    loader = _build_document_loader(Path("contexts"))
    normalized = jsonld.normalize(
        document,
        {"algorithm": "URDNA2015", "format": "application/n-quads", "documentLoader": loader},
    )
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


@pytest.fixture
def certificate():
    template = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    return {
        "@context": template["@context"],
        "type": ["VerifiableCredential", "BlockcertsCredential"],
        "issuer": "did:web:example.org",
        "issuanceDate": "2026-01-01T00:00:00Z",
        "id": "urn:uuid:11111111-1111-1111-1111-111111111111",
        "credentialSubject": {"id": "ecdsa-koblitz-pubkey:0x0", "name": "Sujeto"},
        "credentialStatus": {
            "id": "https://example.org/status/revocation/1#42",
            "type": "StatusList2021Entry",
            "statusPurpose": "revocation",
            "statusListIndex": "42",
            "statusListCredential": "https://example.org/status/revocation/1",
        },
    }


def test_changing_the_status_list_index_changes_the_hash(certificate):
    """Re-pointing the certificate at another slot must break the Merkle proof."""
    tampered = copy.deepcopy(certificate)
    tampered["credentialStatus"]["statusListIndex"] = "99999"
    assert _canonical_hash(certificate) != _canonical_hash(tampered)


def test_changing_the_status_list_url_changes_the_hash(certificate):
    """Re-pointing at an attacker-controlled list must break the Merkle proof."""
    tampered = copy.deepcopy(certificate)
    tampered["credentialStatus"]["statusListCredential"] = "https://attacker.example/list/1"
    assert _canonical_hash(certificate) != _canonical_hash(tampered)


def test_status_list_terms_survive_canonicalization(certificate):
    """The terms must appear in the N-Quads, not be dropped as unmapped.

    jsonld.js refuses to normalize a document with unmapped fields, so a
    certificate whose credentialStatus is dropped here is rejected outright by
    Blockcerts tooling.
    """
    loader = _build_document_loader(Path("contexts"))
    normalized = jsonld.normalize(
        certificate,
        {"algorithm": "URDNA2015", "format": "application/n-quads", "documentLoader": loader},
    )
    assert "status-list#statusListIndex" in normalized or "statusListIndex" in normalized
    assert "StatusList2021Entry" in normalized
