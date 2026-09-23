"""The verifier must validate status lists signed with EcdsaSecp256k1Signature2019.

The issuer switched the status list to this suite so third-party Blockcerts
tooling can verify it. Our own verifier has to follow, and the two sides must
agree on the wire format: detached JWS over sha256(proofHash || documentHash).
"""
from __future__ import annotations

import base64
import hashlib
import json

import pytest
from eth_keys import keys

TEST_KEY = "4c0883a69102937d6231471b5dbb6204fe512961708279a2b2a1a1d4c0f0b0f1"


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _sign_like_the_issuer(credential: dict, vm_id: str) -> dict:
    """Mirror unq_cert_issuer.revocation_status_list.sign_status_list_credential."""
    from unq_cert_verifier.steps.s12_check_revocation import _build_verify_data

    proof_options = {
        "type": "EcdsaSecp256k1Signature2019",
        "created": "2026-01-01T00:00:00Z",
        "verificationMethod": vm_id,
        "proofPurpose": "assertionMethod",
    }
    verify_data = _build_verify_data(credential=credential, proof_options=proof_options)
    header = _b64url(json.dumps({"alg": "ES256K", "b64": False, "crit": ["b64"]},
                                separators=(",", ":")).encode())
    digest = hashlib.sha256(f"{header}.".encode() + verify_data).digest()
    sig = keys.PrivateKey(bytes.fromhex(TEST_KEY)).sign_msg_hash(digest)
    out = dict(credential)
    out["proof"] = {**proof_options, "jws": f"{header}..{_b64url(sig.to_bytes()[:64])}"}
    return out


@pytest.fixture
def status_list():
    return {
        "@context": [
            "https://www.w3.org/2018/credentials/v1",
            "https://w3id.org/vc/status-list/2021/v1",
        ],
        "id": "https://example.org/status/revocation/1",
        "type": ["VerifiableCredential", "StatusList2021Credential"],
        "issuer": "did:web:example.org",
        "issuanceDate": "2026-01-01T00:00:00Z",
        "credentialSubject": {
            "id": "https://example.org/status/revocation/1#list",
            "type": "StatusList2021",
            "statusPurpose": "revocation",
            "encodedList": "eNrtwTEBAAAAwqD1T20ND6AAAAAAAAAAAAAAAAAAAAAAgLcBriwAAQ",
        },
    }


def test_accepts_valid_ecdsa_secp256k1_signature(status_list, base_ctx):
    from unq_cert_verifier.steps.s12_check_revocation import _validate_status_list_credential

    vm_id = "did:web:example.org#key-1"
    pub = keys.PrivateKey(bytes.fromhex(TEST_KEY)).public_key
    raw = pub.to_bytes()
    base_ctx.did_document = {
        "verificationMethod": [{
            "id": vm_id,
            "publicKeyJwk": {"kty": "EC", "crv": "K-256",
                             "x": _b64url(raw[:32]), "y": _b64url(raw[32:])},
        }]
    }
    signed = _sign_like_the_issuer(status_list, vm_id)
    ok, err = _validate_status_list_credential(signed, expected_url=signed["id"], ctx=base_ctx)
    assert ok, err


def test_rejects_tampered_status_list(status_list, base_ctx):
    """Changing the bitmap after signing must invalidate the signature."""
    from unq_cert_verifier.steps.s12_check_revocation import _validate_status_list_credential

    vm_id = "did:web:example.org#key-1"
    pub = keys.PrivateKey(bytes.fromhex(TEST_KEY)).public_key
    raw = pub.to_bytes()
    base_ctx.did_document = {
        "verificationMethod": [{
            "id": vm_id,
            "publicKeyJwk": {"kty": "EC", "crv": "K-256",
                             "x": _b64url(raw[:32]), "y": _b64url(raw[32:])},
        }]
    }
    signed = _sign_like_the_issuer(status_list, vm_id)
    signed["credentialSubject"]["encodedList"] = "eNrtwTEBAAAAwqD1T20ND6AAAAAAAAAAAAAAAAAAAAAAgLcBriwAAR"
    ok, err = _validate_status_list_credential(signed, expected_url=signed["id"], ctx=base_ctx)
    assert not ok
