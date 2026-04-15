from __future__ import annotations

import hashlib

from unq_cert_issuer.actions.hash import HashAction
from unq_cert_issuer.actions.build_merkle_tree import BuildMerkleTreeAction
from unq_cert_issuer.actions.ensure_balance import EnsureBalanceAction
from unq_cert_issuer.actions.generate_proofs import GenerateProofsAction, _encode_proof_value
from unq_cert_issuer.actions.attach_proofs import AttachProofsAction
from unq_cert_issuer.actions.update_context import UpdateContextAction
from unq_cert_issuer.pipeline.context import CertificateData, PipelineContext


def test_hash_action():
    cert = CertificateData(uid="test", unsigned_certificate={}, canonical_form=b"hello world")
    ctx = PipelineContext(certificates=[cert])
    result = HashAction().execute(ctx)
    expected = hashlib.sha256(b"hello world").hexdigest()
    assert result.certificates[0].certificate_hash == expected
    assert result.errors == []


def test_hash_action_no_canonical():
    cert = CertificateData(uid="test", unsigned_certificate={})
    ctx = PipelineContext(certificates=[cert])
    result = HashAction().execute(ctx)
    assert len(result.errors) == 1


def test_build_merkle_tree_single_cert():
    h = hashlib.sha256(b"test").hexdigest()
    cert = CertificateData(uid="test", unsigned_certificate={}, certificate_hash=h)
    ctx = PipelineContext(certificates=[cert])
    result = BuildMerkleTreeAction().execute(ctx)
    assert result.merkle_root_hex is not None
    # Single cert: root == hash
    assert result.merkle_root_hex == h
    assert result.errors == []


def test_build_merkle_tree_multiple_certs():
    certs = []
    for i in range(3):
        h = hashlib.sha256(f"cert{i}".encode()).hexdigest()
        certs.append(CertificateData(uid=f"c{i}", unsigned_certificate={}, certificate_hash=h))
    ctx = PipelineContext(certificates=certs)
    result = BuildMerkleTreeAction().execute(ctx)
    assert result.merkle_root_hex is not None
    # Root should differ from any individual hash
    assert result.merkle_root_hex != certs[0].certificate_hash
    assert result.errors == []


def test_ensure_balance_ok(mock_settings, mock_ethereum):
    ctx = PipelineContext(config=mock_settings, ethereum=mock_ethereum)
    result = EnsureBalanceAction().execute(ctx)
    assert result.errors == []


def test_ensure_balance_insufficient(mock_settings, mock_ethereum):
    mock_ethereum.get_balance.return_value = 0
    ctx = PipelineContext(config=mock_settings, ethereum=mock_ethereum)
    result = EnsureBalanceAction().execute(ctx)
    assert len(result.errors) == 1
    assert "Insufficient" in result.errors[0].message


def test_encode_proof_value():
    pv = _encode_proof_value(
        merkle_root_hex="abcd1234",
        target_hash_hex="efgh5678",
        merkle_proof=[{"right": "1111"}, {"left": "2222"}],
        tx_hash="0xdeadbeef",
        chain_id=11155111,
    )
    assert pv.startswith("z")
    assert len(pv) > 10


def test_generate_proofs_action(mock_settings):
    h = hashlib.sha256(b"test").hexdigest()
    cert = CertificateData(uid="t1", unsigned_certificate={}, certificate_hash=h)
    ctx = PipelineContext(certificates=[cert], config=mock_settings, tx_hash="0xabc")

    # Build merkle tree first
    from merkletools import MerkleTools
    tree = MerkleTools(hash_type="sha256")
    tree.add_leaf(h, do_hash=False)
    tree.make_tree()
    ctx.merkle_tree = tree
    ctx.merkle_root_hex = tree.get_merkle_root()

    result = GenerateProofsAction().execute(ctx)
    assert result.errors == []
    proof = result.certificates[0].proof_object
    assert proof["type"] == "DataIntegrityProof"
    assert proof["cryptosuite"] == "merkle-proof-2019"
    assert proof["proofValue"].startswith("z")


def test_attach_proofs_action():
    cert = CertificateData(
        uid="t1",
        unsigned_certificate={"@context": [], "type": "test"},
        proof_object={"type": "DataIntegrityProof", "proofValue": "z123"},
    )
    ctx = PipelineContext(certificates=[cert])
    result = AttachProofsAction().execute(ctx)
    assert result.errors == []
    signed = result.certificates[0].signed_certificate
    assert signed is not None
    assert signed["proof"]["type"] == "DataIntegrityProof"
    # Original should be unchanged
    assert "proof" not in cert.unsigned_certificate


def test_update_context_action():
    cert = CertificateData(
        uid="t1",
        unsigned_certificate={},
        signed_certificate={
            "@context": [
                "https://www.w3.org/2018/credentials/v1",
                "https://w3id.org/blockcerts/v3",
                {"custom": "fields"},
            ],
        },
    )
    ctx = PipelineContext(certificates=[cert])
    result = UpdateContextAction().execute(ctx)
    new_ctx = result.certificates[0].signed_certificate["@context"]
    assert "https://w3id.org/blockcerts/v3" not in new_ctx
    assert "https://w3id.org/security/data-integrity/v2" in new_ctx
    assert "https://w3id.org/blockcerts/v3.1" in new_ctx
    assert new_ctx[0] == "https://www.w3.org/2018/credentials/v1"
