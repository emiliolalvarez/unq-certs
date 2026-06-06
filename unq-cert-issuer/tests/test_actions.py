from __future__ import annotations

import hashlib

from unq_cert_issuer.actions.hash import HashAction
from unq_cert_issuer.actions.build_merkle_tree import BuildMerkleTreeAction
from unq_cert_issuer.actions.create_transaction import CreateTransactionAction
from unq_cert_issuer.actions.ensure_balance import EnsureBalanceAction
from unq_cert_issuer.actions.generate_proofs import GenerateProofsAction, _encode_proof_value
from unq_cert_issuer.actions.attach_proofs import AttachProofsAction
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


def test_create_transaction_uses_configured_chain_id(mock_settings, mock_ethereum):
    mock_settings.chain_id = 99118822
    ctx = PipelineContext(
        config=mock_settings,
        ethereum=mock_ethereum,
        merkle_root_hex="abcd1234",
    )

    result = CreateTransactionAction().execute(ctx)

    assert result.errors == []
    assert result.unsigned_tx is not None
    assert result.unsigned_tx["chainId"] == 99118822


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
    from unq_cert_issuer.merkle import MerkleTree
    tree = MerkleTree()
    tree.add_leaf(h)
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
