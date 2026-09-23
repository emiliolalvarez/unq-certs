"""EcdsaSecp256k1Signature2019 signing of the status list credential.

The status list is fetched and verified by third-party Blockcerts tooling, so
its signature must use a cryptosuite that tooling recognises. cert-verifier-js
supports EcdsaSecp256k1Signature2019; it does not support the
ethereum-personal-sign-2023 suite this project used previously.

These tests pin the wire format that @blockcerts/ecdsa-secp256k1-signature-2019
and @blockcerts/ecdsa-secp256k1-verification-key-2019 implement.
"""
from __future__ import annotations

import base64
import hashlib
import json

import pytest

from unq_cert_issuer.revocation_status_list import (
    build_unsigned_status_list_credential,
    sign_status_list_credential,
)

# secp256k1 test key (public knowledge, used only in tests)
TEST_KEY = "0x4c0883a69102937d6231471b5dbb6204fe512961708279a2b2a1a1d4c0f0b0f1"


@pytest.fixture
def unsigned():
    return build_unsigned_status_list_credential(
        issuer_did="did:web:example.org",
        list_credential_url="https://example.org/status/revocation/1",
        list_number=1,
        encoded_list="uH4sIAAAAAAAAA-3BMQEAAADCoPVPbQwfoAAAAAAAAAAAAAAAAAAAAIC3AYbSVKsAQAAA",
    )


def _b64url_decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def test_proof_declares_the_interoperable_suite(unsigned, tmp_path):
    key = tmp_path / "k.txt"
    key.write_text(TEST_KEY)
    signed = sign_status_list_credential(
        credential=unsigned,
        private_key_path=key,
        verification_method="did:web:example.org#key-1",
    )
    proof = signed["proof"]
    assert proof["type"] == "EcdsaSecp256k1Signature2019"
    assert "cryptosuite" not in proof, "the suite is the proof type, not a DataIntegrityProof cryptosuite"
    assert "proofValue" not in proof, "this suite carries the signature in `jws`"
    assert proof["proofPurpose"] == "assertionMethod"
    assert proof["verificationMethod"] == "did:web:example.org#key-1"


def test_jws_is_detached_with_the_expected_header(unsigned, tmp_path):
    """Header must be {alg: ES256K, b64: false, crit: [b64]} and the payload omitted."""
    key = tmp_path / "k.txt"
    key.write_text(TEST_KEY)
    signed = sign_status_list_credential(
        credential=unsigned,
        private_key_path=key,
        verification_method="did:web:example.org#key-1",
    )
    jws = signed["proof"]["jws"]
    assert ".." in jws, "detached JWS omits the payload between the two dots"
    encoded_header, encoded_signature = jws.split("..")
    header = json.loads(_b64url_decode(encoded_header))
    assert header == {"alg": "ES256K", "b64": False, "crit": ["b64"]}
    assert len(_b64url_decode(encoded_signature)) == 64, "compact r||s signature, not DER"


def test_signature_verifies_against_the_public_key(unsigned, tmp_path):
    """Reproduces the verification @blockcerts/...-verification-key-2019 performs."""
    from eth_keys import keys

    key = tmp_path / "k.txt"
    key.write_text(TEST_KEY)
    signed = sign_status_list_credential(
        credential=unsigned,
        private_key_path=key,
        verification_method="did:web:example.org#key-1",
    )

    from unq_cert_issuer.revocation_status_list import _build_verify_data

    proof_options = {k: v for k, v in signed["proof"].items() if k != "jws"}
    verify_data = _build_verify_data(
        credential={k: v for k, v in signed.items() if k != "proof"},
        proof_options=proof_options,
    )
    assert len(verify_data) == 64, "proof hash concatenated with document hash"

    encoded_header, encoded_signature = signed["proof"]["jws"].split("..")
    digest = hashlib.sha256(f"{encoded_header}.".encode() + verify_data).digest()

    signature = _b64url_decode(encoded_signature)
    priv = keys.PrivateKey(bytes.fromhex(TEST_KEY[2:]))
    recovered_ok = False
    for v in (0, 1):
        try:
            sig = keys.Signature(signature + bytes([v]))
            if sig.recover_public_key_from_msg_hash(digest) == priv.public_key:
                recovered_ok = True
                break
        except Exception:
            continue
    assert recovered_ok, "signature must verify against the signing key over the JWS digest"


def test_signing_does_not_mutate_the_input(unsigned, tmp_path):
    key = tmp_path / "k.txt"
    key.write_text(TEST_KEY)
    before = json.dumps(unsigned, sort_keys=True)
    sign_status_list_credential(
        credential=unsigned,
        private_key_path=key,
        verification_method="did:web:example.org#key-1",
    )
    assert json.dumps(unsigned, sort_keys=True) == before
