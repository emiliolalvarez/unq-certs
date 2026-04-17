from __future__ import annotations

from unq_cert_verifier.proof_decoder import decode_proof_value, ProofDecodeError
import pytest


def test_decode_real_proof(signed_cert: dict):
    pv = signed_cert["proof"]["proofValue"]
    decoded = decode_proof_value(pv)
    assert decoded.merkle_root
    assert decoded.target_hash
    assert decoded.tx_hash
    assert decoded.chain == "eth"
    assert decoded.chain_id == 11155111


def test_decode_invalid_prefix():
    with pytest.raises(ProofDecodeError, match="must start with 'z'"):
        decode_proof_value("abc123")


def test_decode_empty():
    with pytest.raises(ProofDecodeError):
        decode_proof_value("")
