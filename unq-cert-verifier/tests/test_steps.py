"""Unit tests for each verification step."""
from __future__ import annotations

import copy
import json
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from eth_keys import keys
from eth_utils import keccak

from unq_cert_verifier.context import VerificationContext
from unq_cert_verifier.models import StepStatus


# ─── Step 1: Parse certificate ───────────────────────────────────────────

async def test_s01_parse_valid(base_ctx):
    from unq_cert_verifier.steps.s01_parse_certificate import parse_certificate
    result = await parse_certificate(base_ctx)
    assert result.status == StepStatus.PASS
    assert base_ctx.proof_object is not None
    assert base_ctx.cert_without_proof is not None
    assert "proof" not in base_ctx.cert_without_proof


async def test_s01_parse_no_proof(base_ctx):
    from unq_cert_verifier.steps.s01_parse_certificate import parse_certificate
    del base_ctx.certificate["proof"]
    result = await parse_certificate(base_ctx)
    assert result.status == StepStatus.FAIL
    assert "no proof" in result.message.lower()


async def test_s01_parse_wrong_type(base_ctx):
    from unq_cert_verifier.steps.s01_parse_certificate import parse_certificate
    base_ctx.certificate["proof"]["type"] = "WrongType"
    result = await parse_certificate(base_ctx)
    assert result.status == StepStatus.FAIL
    assert "WrongType" in result.message


async def test_s01_parse_wrong_cryptosuite(base_ctx):
    from unq_cert_verifier.steps.s01_parse_certificate import parse_certificate
    base_ctx.certificate["proof"]["cryptosuite"] = "wrong-suite"
    result = await parse_certificate(base_ctx)
    assert result.status == StepStatus.FAIL


async def test_s01_parse_wrong_proof_purpose(base_ctx):
    from unq_cert_verifier.steps.s01_parse_certificate import parse_certificate
    base_ctx.certificate["proof"]["proofPurpose"] = "authentication"
    result = await parse_certificate(base_ctx)
    assert result.status == StepStatus.FAIL
    assert "proofPurpose" in result.message


async def test_s01_parse_missing_proof_purpose(base_ctx):
    from unq_cert_verifier.steps.s01_parse_certificate import parse_certificate
    del base_ctx.certificate["proof"]["proofPurpose"]
    result = await parse_certificate(base_ctx)
    assert result.status == StepStatus.FAIL


# ─── Step 2: Decode proof ────────────────────────────────────────────────

async def test_s02_decode_valid(base_ctx, proof_object):
    from unq_cert_verifier.steps.s01_parse_certificate import parse_certificate
    from unq_cert_verifier.steps.s02_decode_proof import decode_proof
    await parse_certificate(base_ctx)
    result = await decode_proof(base_ctx)
    assert result.status == StepStatus.PASS
    assert base_ctx.merkle_root is not None
    assert base_ctx.target_hash is not None
    assert base_ctx.tx_hash is not None
    assert base_ctx.anchor_chain_id == 11155111


async def test_s02_decode_bad_proof_value(base_ctx):
    from unq_cert_verifier.steps.s02_decode_proof import decode_proof
    base_ctx.proof_object = {"proofValue": "xinvalid"}
    result = await decode_proof(base_ctx)
    assert result.status == StepStatus.FAIL


# ─── Step 4: Compare hashes ─────────────────────────────────────────────

async def test_s04_hashes_match(base_ctx):
    from unq_cert_verifier.steps.s04_compare_hashes import compare_hashes
    base_ctx.computed_hash = "abc123"
    base_ctx.target_hash = "abc123"
    result = await compare_hashes(base_ctx)
    assert result.status == StepStatus.PASS


async def test_s04_hashes_mismatch(base_ctx):
    from unq_cert_verifier.steps.s04_compare_hashes import compare_hashes
    base_ctx.computed_hash = "abc123"
    base_ctx.target_hash = "def456"
    result = await compare_hashes(base_ctx)
    assert result.status == StepStatus.FAIL
    assert "mismatch" in result.message.lower()


# ─── Step 5: Verify Merkle proof ────────────────────────────────────────

async def test_s05_merkle_single_cert(base_ctx):
    from unq_cert_verifier.steps.s05_verify_merkle_proof import verify_merkle_proof
    # Single cert: root == target, empty path
    base_ctx.target_hash = "abcd1234" * 8
    base_ctx.merkle_root = "abcd1234" * 8
    base_ctx.proof_path = []
    result = await verify_merkle_proof(base_ctx)
    assert result.status == StepStatus.PASS


async def test_s05_merkle_invalid(base_ctx):
    from unq_cert_verifier.steps.s05_verify_merkle_proof import verify_merkle_proof
    base_ctx.target_hash = "abcd1234" * 8
    base_ctx.merkle_root = "00000000" * 8
    base_ctx.proof_path = [{"right": "11111111" * 8}]
    result = await verify_merkle_proof(base_ctx)
    assert result.status == StepStatus.FAIL


# ─── Step 7: Verify on-chain anchor ─────────────────────────────────────

async def test_s07_anchor_match(base_ctx):
    from unq_cert_verifier.steps.s07_verify_on_chain_anchor import verify_on_chain_anchor
    base_ctx.anchor_chain_id = base_ctx.settings.chain_id
    base_ctx.merkle_root = "abcd1234"
    base_ctx.tx_input = "0xabcd1234"
    result = await verify_on_chain_anchor(base_ctx)
    assert result.status == StepStatus.PASS


async def test_s07_anchor_mismatch(base_ctx):
    from unq_cert_verifier.steps.s07_verify_on_chain_anchor import verify_on_chain_anchor
    base_ctx.anchor_chain_id = base_ctx.settings.chain_id
    base_ctx.merkle_root = "abcd1234"
    base_ctx.tx_input = "0xdeadbeef"
    result = await verify_on_chain_anchor(base_ctx)
    assert result.status == StepStatus.FAIL


async def test_s07_chain_id_mismatch_fails_before_accepting_anchor(base_ctx):
    from unq_cert_verifier.steps.s07_verify_on_chain_anchor import verify_on_chain_anchor
    base_ctx.settings.chain_id = 99118822
    base_ctx.anchor_chain_id = 11155111
    base_ctx.merkle_root = "abcd1234"
    base_ctx.tx_input = "0xabcd1234"
    result = await verify_on_chain_anchor(base_ctx)
    assert result.status == StepStatus.FAIL
    assert "chain_id mismatch" in result.message


# ─── Step 9: Extract public key ─────────────────────────────────────────

async def test_s09_extract_jwk(base_ctx):
    from unq_cert_verifier.steps.s09_extract_public_key import extract_public_key
    base_ctx.proof_object = {"verificationMethod": "did:web:example.com#key-1"}
    base_ctx.did_document = {
        "verificationMethod": [
            {
                "id": "did:web:example.com#key-1",
                "type": "JsonWebKey2020",
                "publicKeyJwk": {"kty": "EC", "crv": "K-256", "x": "test", "y": "test"},
            }
        ]
    }
    result = await extract_public_key(base_ctx)
    assert result.status == StepStatus.PASS
    assert base_ctx.public_key_jwk is not None


async def test_s09_extract_not_found(base_ctx):
    from unq_cert_verifier.steps.s09_extract_public_key import extract_public_key
    base_ctx.proof_object = {"verificationMethod": "did:web:example.com#key-99"}
    base_ctx.did_document = {"verificationMethod": []}
    result = await extract_public_key(base_ctx)
    assert result.status == StepStatus.FAIL


# ─── Step 11: Compare issuer address ────────────────────────────────────

async def test_s11_address_match(base_ctx):
    from unq_cert_verifier.steps.s11_compare_issuer_address import compare_issuer_address
    base_ctx.derived_address = "0x8f64f436d9c0806a7662df1541a47e5ff3e36923"
    base_ctx.tx_from = "0x8f64f436d9c0806a7662df1541a47e5ff3e36923"
    result = await compare_issuer_address(base_ctx)
    assert result.status == StepStatus.PASS


async def test_s11_address_mismatch(base_ctx):
    from unq_cert_verifier.steps.s11_compare_issuer_address import compare_issuer_address
    base_ctx.derived_address = "0x8f64f436d9c0806a7662df1541a47e5ff3e36923"
    base_ctx.tx_from = "0x0000000000000000000000000000000000000000"
    result = await compare_issuer_address(base_ctx)
    assert result.status == StepStatus.FAIL


# ─── Step 12: Check revocation ───────────────────────────────────────────

async def test_s12_no_credential_status_is_not_applicable(base_ctx):
    """A credential without credentialStatus is simply not revocable.

    credentialStatus is optional in the W3C VC data model, so its absence is a
    valid state, not a verification error. Blockcerts certificates issued by the
    reference implementation carry no credentialStatus at all; failing here
    would reject every one of them.

    The step reports SKIP — it ran and concluded there was nothing to check.
    The runner treats a step-returned SKIP as satisfying dependents, so the
    remaining checks still run.
    """
    from unq_cert_verifier.steps.s12_check_revocation import check_revocation
    base_ctx.certificate.pop("credentialStatus", None)
    result = await check_revocation(base_ctx)
    assert result.status == StepStatus.SKIP
    assert "no revocation" in result.message.lower()


async def test_s12_malformed_credential_status_still_fails(base_ctx):
    """Declaring credentialStatus and getting it wrong is still an error.

    Absence is valid; a malformed declaration is not.
    """
    from unq_cert_verifier.steps.s12_check_revocation import check_revocation
    base_ctx.certificate["credentialStatus"] = "not-an-object"
    result = await check_revocation(base_ctx)
    assert result.status == StepStatus.FAIL


def _b64url(data: bytes) -> str:
    import base64

    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _encode_list(capacity: int, revoked: list[int]) -> str:
    import base64
    import zlib

    bits = bytearray((capacity + 7) // 8)
    for i in revoked:
        bits[i // 8] |= 1 << (i % 8)
    compressed = zlib.compress(bytes(bits), level=9)
    return base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")


def _status_list_payload(vm_id: str, encoded_list: str) -> dict:
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return {
        "@context": [
            "https://www.w3.org/2018/credentials/v1",
            "https://w3id.org/vc/status-list/2021/v1",
        ],
        "id": "https://issuer.example/status/revocation/1",
        "type": ["VerifiableCredential", "StatusList2021Credential"],
        "issuer": "did:web:issuer.example",
        "issuanceDate": now,
        "credentialSubject": {
            "id": "https://issuer.example/status/revocation/1#list",
            "type": "StatusList2021",
            "statusPurpose": "revocation",
            "encodedList": encoded_list,
        },
        "proof": {
            "type": "EcdsaSecp256k1Signature2019",
            "proofPurpose": "assertionMethod",
            "created": now,
            "verificationMethod": vm_id,
        },
    }


def _sign_payload(payload: dict, private_key: keys.PrivateKey) -> dict:
    """Sign a status list the way the issuer does: EcdsaSecp256k1Signature2019.

    LD-Signatures verify data is sha256(proof) || sha256(document), carried in a
    detached JWS. Kept in sync with unq_cert_issuer.revocation_status_list.
    """
    import hashlib

    from unq_cert_verifier.steps.s12_check_revocation import _build_verify_data

    proof_options = {
        "type": "EcdsaSecp256k1Signature2019",
        "created": payload["proof"]["created"],
        "verificationMethod": payload["proof"]["verificationMethod"],
        "proofPurpose": "assertionMethod",
    }
    credential = {k: v for k, v in payload.items() if k != "proof"}
    verify_data = _build_verify_data(credential=credential, proof_options=proof_options)

    header = _b64url(json.dumps({"alg": "ES256K", "b64": False, "crit": ["b64"]},
                                separators=(",", ":")).encode("utf-8"))
    digest = hashlib.sha256(f"{header}.".encode("utf-8") + verify_data).digest()
    signature = private_key.sign_msg_hash(digest)

    payload["proof"] = {**proof_options, "jws": f"{header}..{_b64url(signature.to_bytes()[:64])}"}
    return payload


async def test_s12_revoked_fails(base_ctx):
    from unq_cert_verifier.steps.s12_check_revocation import check_revocation

    private_key = keys.PrivateKey(b"\x11" * 32)
    pub = private_key.public_key
    raw_pub = pub.to_bytes()
    x_bytes = raw_pub[:32]
    y_bytes = raw_pub[32:]
    vm_id = "did:web:issuer.example#key-1"
    base_ctx.did_document = {
        "verificationMethod": [
            {
                "id": vm_id,
                "publicKeyJwk": {
                    "kty": "EC",
                    "crv": "K-256",
                    "x": _b64url(x_bytes),
                    "y": _b64url(y_bytes),
                },
            }
        ]
    }

    base_ctx.certificate["credentialStatus"] = {
        "type": "StatusList2021Entry",
        "statusPurpose": "revocation",
        "statusListIndex": "7",
        "statusListCredential": "https://issuer.example/status/revocation/1",
    }
    payload = _status_list_payload(vm_id, _encode_list(16, [7]))
    payload = _sign_payload(payload, private_key)
    base_ctx.http_client.get.return_value = MagicMock(
        status_code=200,
        json=MagicMock(return_value=payload),
    )

    result = await check_revocation(base_ctx)
    assert result.status == StepStatus.FAIL
    assert "revoked" in result.message.lower()


async def test_s12_active_passes(base_ctx):
    from unq_cert_verifier.steps.s12_check_revocation import check_revocation

    private_key = keys.PrivateKey(b"\x22" * 32)
    pub = private_key.public_key
    raw_pub = pub.to_bytes()
    x_bytes = raw_pub[:32]
    y_bytes = raw_pub[32:]
    vm_id = "did:web:issuer.example#key-1"
    base_ctx.did_document = {
        "verificationMethod": [
            {
                "id": vm_id,
                "publicKeyJwk": {
                    "kty": "EC",
                    "crv": "K-256",
                    "x": _b64url(x_bytes),
                    "y": _b64url(y_bytes),
                },
            }
        ]
    }

    base_ctx.certificate["credentialStatus"] = {
        "type": "StatusList2021Entry",
        "statusPurpose": "revocation",
        "statusListIndex": "8",
        "statusListCredential": "https://issuer.example/status/revocation/1",
    }
    payload = _status_list_payload(vm_id, _encode_list(16, []))
    payload = _sign_payload(payload, private_key)
    base_ctx.http_client.get.return_value = MagicMock(
        status_code=200,
        json=MagicMock(return_value=payload),
    )

    result = await check_revocation(base_ctx)
    assert result.status == StepStatus.PASS


async def test_s12_host_remap_applied(base_ctx):
    from unq_cert_verifier.steps.s12_check_revocation import check_revocation

    private_key = keys.PrivateKey(b"\x33" * 32)
    pub = private_key.public_key
    raw_pub = pub.to_bytes()
    x_bytes = raw_pub[:32]
    y_bytes = raw_pub[32:]
    vm_id = "did:web:issuer.example#key-1"
    base_ctx.did_document = {
        "verificationMethod": [
            {
                "id": vm_id,
                "publicKeyJwk": {
                    "kty": "EC",
                    "crv": "K-256",
                    "x": _b64url(x_bytes),
                    "y": _b64url(y_bytes),
                },
            }
        ]
    }

    base_ctx.settings.revocation_host_remap = "localhost:8005=unq-cert-issuer:8005"
    base_ctx.certificate["credentialStatus"] = {
        "type": "StatusList2021Entry",
        "statusPurpose": "revocation",
        "statusListIndex": "9",
        "statusListCredential": "https://localhost:8005/status/revocation/1",
    }
    payload = _status_list_payload(vm_id, _encode_list(16, []))
    payload["id"] = "https://localhost:8005/status/revocation/1"
    payload["credentialSubject"]["id"] = "https://localhost:8005/status/revocation/1#list"
    payload = _sign_payload(payload, private_key)
    base_ctx.http_client.get.return_value = MagicMock(
        status_code=200,
        json=MagicMock(return_value=payload),
    )

    result = await check_revocation(base_ctx)
    assert result.status == StepStatus.PASS
    called_url = base_ctx.http_client.get.call_args[0][0]
    assert called_url.startswith("https://unq-cert-issuer:8005/status/revocation/1")


# ─── Step 13: Check expiration ───────────────────────────────────────────

async def test_s13_no_expiration(base_ctx):
    from unq_cert_verifier.steps.s13_check_expiration import check_expiration
    result = await check_expiration(base_ctx)
    assert result.status == StepStatus.PASS


async def test_s13_expired(base_ctx):
    from unq_cert_verifier.steps.s13_check_expiration import check_expiration
    base_ctx.certificate["expirationDate"] = "2020-01-01T00:00:00Z"
    result = await check_expiration(base_ctx)
    assert result.status == StepStatus.FAIL
    assert "expired" in result.message.lower()


async def test_s13_not_expired(base_ctx):
    from unq_cert_verifier.steps.s13_check_expiration import check_expiration
    base_ctx.certificate["expirationDate"] = "2099-01-01T00:00:00Z"
    result = await check_expiration(base_ctx)
    assert result.status == StepStatus.PASS


# ─── Step 6: Fetch transaction (mocked) ─────────────────────────────────

def _rpc_transaction_response() -> MagicMock:
    response = MagicMock()
    response.json.return_value = {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "hash": "0xabc123",
            "from": "0x8f64f436d9c0806a7662df1541a47e5ff3e36923",
            "input": "0xabcd1234",
            "blockNumber": "0x1",
        },
    }
    return response


async def test_s06_rpc_uses_configured_headers(base_ctx):
    from unq_cert_verifier.steps.s06_fetch_transaction import fetch_transaction

    base_ctx.settings.chain_id = 99118822
    base_ctx.settings.rpc_headers = {"X-Access-Token": "secret-token"}
    base_ctx.anchor_chain_id = 99118822
    base_ctx.tx_hash = "0xabc123"
    base_ctx.http_client.post.return_value = _rpc_transaction_response()

    result = await fetch_transaction(base_ctx)

    assert result.status == StepStatus.PASS
    _, kwargs = base_ctx.http_client.post.call_args
    assert kwargs["headers"] == {
        "Content-Type": "application/json",
        "X-Access-Token": "secret-token",
    }


async def test_s06_ethereum_rpc_does_not_use_custom_headers(base_ctx):
    from unq_cert_verifier.steps.s06_fetch_transaction import fetch_transaction

    base_ctx.settings.chain = "ethereum"
    base_ctx.settings.chain_id = 11155111
    base_ctx.anchor_chain_id = 11155111
    base_ctx.tx_hash = "0xabc123"
    base_ctx.http_client.post.return_value = _rpc_transaction_response()

    result = await fetch_transaction(base_ctx)

    assert result.status == StepStatus.PASS
    _, kwargs = base_ctx.http_client.post.call_args
    assert "headers" not in kwargs


async def test_s06_chain_id_mismatch_fails_before_rpc(base_ctx):
    from unq_cert_verifier.steps.s06_fetch_transaction import fetch_transaction

    base_ctx.settings.chain_id = 99118822
    base_ctx.anchor_chain_id = 11155111
    base_ctx.tx_hash = "0xabc123"

    result = await fetch_transaction(base_ctx)

    assert result.status == StepStatus.FAIL
    assert "chain_id mismatch" in result.message
    base_ctx.http_client.post.assert_not_called()


async def test_s06_no_rpc_configured(base_ctx):
    from unq_cert_verifier.steps.s06_fetch_transaction import fetch_transaction
    base_ctx.tx_hash = "0xabc123"
    base_ctx.anchor_chain_id = base_ctx.settings.chain_id
    base_ctx.settings.rpc_url = ""
    result = await fetch_transaction(base_ctx)
    assert result.status == StepStatus.FAIL
    assert "No RPC configured" in result.message


# ─── Step 10: Derive Ethereum address ───────────────────────────────────

async def test_s10_derive_from_jwk(base_ctx):
    from unq_cert_verifier.steps.s10_derive_ethereum_address import derive_ethereum_address
    # Real JWK used for test fixtures (EC K-256)
    base_ctx.public_key_jwk = {
        "kty": "EC",
        "crv": "K-256",
        "x": "Aw9s7HjIUOALhDDwf26ySCeZoJFFu2K3ZDnzqAHvt9k",
        "y": "f5w8pYvE5hC0kZRDMoeKEvTQFXRn-18cQjCO2NARB2g",
    }
    result = await derive_ethereum_address(base_ctx)
    assert result.status == StepStatus.PASS
    assert base_ctx.derived_address is not None
    assert base_ctx.derived_address.startswith("0x")


async def test_s10_derive_from_koblitz(base_ctx):
    from unq_cert_verifier.steps.s10_derive_ethereum_address import derive_ethereum_address
    base_ctx.public_key_jwk = None
    base_ctx.public_key_koblitz = "ecdsa-koblitz-pubkey:0x8f64f436d9c0806a7662df1541a47e5ff3e36923"
    result = await derive_ethereum_address(base_ctx)
    assert result.status == StepStatus.PASS
    assert base_ctx.derived_address == "0x8f64f436d9c0806a7662df1541a47e5ff3e36923"


async def test_s10_derive_no_key(base_ctx):
    from unq_cert_verifier.steps.s10_derive_ethereum_address import derive_ethereum_address
    base_ctx.public_key_jwk = None
    base_ctx.public_key_koblitz = None
    result = await derive_ethereum_address(base_ctx)
    assert result.status == StepStatus.FAIL


# ─── Step 14: Verify validity start date ────────────────────────────────

async def test_s14_valid_past_date(base_ctx):
    from unq_cert_verifier.steps.s14_verify_validity_start import verify_validity_start
    base_ctx.certificate["issuanceDate"] = "2020-01-01T00:00:00Z"
    result = await verify_validity_start(base_ctx)
    assert result.status == StepStatus.PASS


async def test_s14_future_date_fails(base_ctx):
    from unq_cert_verifier.steps.s14_verify_validity_start import verify_validity_start
    base_ctx.certificate["issuanceDate"] = "2099-01-01T00:00:00Z"
    result = await verify_validity_start(base_ctx)
    assert result.status == StepStatus.FAIL
    assert "not yet valid" in result.message.lower()


async def test_s14_no_date_passes(base_ctx):
    from unq_cert_verifier.steps.s14_verify_validity_start import verify_validity_start
    base_ctx.certificate.pop("issuanceDate", None)
    base_ctx.certificate.pop("validFrom", None)
    result = await verify_validity_start(base_ctx)
    assert result.status == StepStatus.PASS


async def test_s14_valid_from_field(base_ctx):
    from unq_cert_verifier.steps.s14_verify_validity_start import verify_validity_start
    base_ctx.certificate.pop("issuanceDate", None)
    base_ctx.certificate["validFrom"] = "2020-06-15T00:00:00Z"
    result = await verify_validity_start(base_ctx)
    assert result.status == StepStatus.PASS


# ─── Step 15: Ensure verification method validity ───────────────────────

async def test_s15_vm_in_assertion_method(base_ctx):
    from unq_cert_verifier.steps.s15_ensure_vm_validity import ensure_verification_method_validity
    base_ctx.proof_object = {"verificationMethod": "did:web:example.com#key-1"}
    base_ctx.did_document = {
        "assertionMethod": ["did:web:example.com#key-1"],
    }
    result = await ensure_verification_method_validity(base_ctx)
    assert result.status == StepStatus.PASS


async def test_s15_vm_not_in_assertion_method(base_ctx):
    from unq_cert_verifier.steps.s15_ensure_vm_validity import ensure_verification_method_validity
    base_ctx.proof_object = {"verificationMethod": "did:web:example.com#key-99"}
    base_ctx.did_document = {
        "assertionMethod": ["did:web:example.com#key-1"],
    }
    result = await ensure_verification_method_validity(base_ctx)
    assert result.status == StepStatus.FAIL
    assert "not listed" in result.message.lower()


async def test_s15_vm_no_did_document(base_ctx):
    from unq_cert_verifier.steps.s15_ensure_vm_validity import ensure_verification_method_validity
    base_ctx.proof_object = {"verificationMethod": "did:web:example.com#key-1"}
    base_ctx.did_document = None
    result = await ensure_verification_method_validity(base_ctx)
    assert result.status == StepStatus.FAIL


async def test_s15_vm_empty_assertion_method(base_ctx):
    from unq_cert_verifier.steps.s15_ensure_vm_validity import ensure_verification_method_validity
    base_ctx.proof_object = {"verificationMethod": "did:web:example.com#key-1"}
    base_ctx.did_document = {"assertionMethod": []}
    result = await ensure_verification_method_validity(base_ctx)
    assert result.status == StepStatus.FAIL


async def test_s15_vm_object_in_assertion_method(base_ctx):
    from unq_cert_verifier.steps.s15_ensure_vm_validity import ensure_verification_method_validity
    base_ctx.proof_object = {"verificationMethod": "did:web:example.com#key-1"}
    base_ctx.did_document = {
        "assertionMethod": [
            {"id": "did:web:example.com#key-1", "type": "JsonWebKey2020"}
        ],
    }
    result = await ensure_verification_method_validity(base_ctx)
    assert result.status == StepStatus.PASS
