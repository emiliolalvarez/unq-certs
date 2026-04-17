"""Unit tests for each verification step."""
from __future__ import annotations

import copy
from unittest.mock import AsyncMock, MagicMock

import pytest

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
    base_ctx.merkle_root = "abcd1234"
    base_ctx.tx_input = "0xabcd1234"
    result = await verify_on_chain_anchor(base_ctx)
    assert result.status == StepStatus.PASS


async def test_s07_anchor_mismatch(base_ctx):
    from unq_cert_verifier.steps.s07_verify_on_chain_anchor import verify_on_chain_anchor
    base_ctx.merkle_root = "abcd1234"
    base_ctx.tx_input = "0xdeadbeef"
    result = await verify_on_chain_anchor(base_ctx)
    assert result.status == StepStatus.FAIL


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

async def test_s12_no_revocation(base_ctx):
    from unq_cert_verifier.steps.s12_check_revocation import check_revocation
    result = await check_revocation(base_ctx)
    assert result.status == StepStatus.PASS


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

async def test_s06_no_rpc_no_explorer(base_ctx):
    from unq_cert_verifier.steps.s06_fetch_transaction import fetch_transaction
    base_ctx.tx_hash = "0xabc123"
    base_ctx.settings.rpc_url = ""
    base_ctx.settings.explorer_base_url = ""
    base_ctx.settings.explorer_api_key = ""
    result = await fetch_transaction(base_ctx)
    assert result.status == StepStatus.FAIL
    assert "No RPC or explorer" in result.message


# ─── Step 10: Derive Ethereum address ───────────────────────────────────

async def test_s10_derive_from_jwk(base_ctx):
    from unq_cert_verifier.steps.s10_derive_ethereum_address import derive_ethereum_address
    # Real JWK from did.json of emiliolalvarez.github.io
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
