from __future__ import annotations

import hashlib

from unq_cert_issuer.merkle import MerkleTree


def _hash(data: str) -> str:
    return hashlib.sha256(data.encode()).hexdigest()


def test_single_leaf():
    tree = MerkleTree()
    h = _hash("cert0")
    tree.add_leaf(h)
    tree.make_tree()
    assert tree.is_ready
    assert tree.get_merkle_root() == h


def test_two_leaves():
    tree = MerkleTree()
    h0 = _hash("cert0")
    h1 = _hash("cert1")
    tree.add_leaf(h0)
    tree.add_leaf(h1)
    tree.make_tree()

    root = tree.get_merkle_root()
    assert root is not None
    assert root != h0
    assert root != h1

    # Manually verify: root = sha256(h0 || h1)
    expected = hashlib.sha256(bytes.fromhex(h0) + bytes.fromhex(h1)).hexdigest()
    assert root == expected


def test_three_leaves():
    tree = MerkleTree()
    hashes = [_hash(f"cert{i}") for i in range(3)]
    for h in hashes:
        tree.add_leaf(h)
    tree.make_tree()

    root = tree.get_merkle_root()
    assert root is not None
    # With 3 leaves, the 3rd is promoted as-is at first level
    h01 = hashlib.sha256(bytes.fromhex(hashes[0]) + bytes.fromhex(hashes[1])).digest()
    h2 = bytes.fromhex(hashes[2])
    expected = hashlib.sha256(h01 + h2).hexdigest()
    assert root == expected


def test_proof_single_leaf():
    tree = MerkleTree()
    tree.add_leaf(_hash("cert0"))
    tree.make_tree()
    proof = tree.get_proof(0)
    assert proof == []  # No siblings


def test_proof_two_leaves():
    tree = MerkleTree()
    h0 = _hash("cert0")
    h1 = _hash("cert1")
    tree.add_leaf(h0)
    tree.add_leaf(h1)
    tree.make_tree()

    proof0 = tree.get_proof(0)
    assert len(proof0) == 1
    assert proof0[0] == {"right": h1}

    proof1 = tree.get_proof(1)
    assert len(proof1) == 1
    assert proof1[0] == {"left": h0}


def test_validate_proof():
    tree = MerkleTree()
    hashes = [_hash(f"cert{i}") for i in range(4)]
    for h in hashes:
        tree.add_leaf(h)
    tree.make_tree()

    root = tree.get_merkle_root()
    for i in range(4):
        proof = tree.get_proof(i)
        assert tree.validate_proof(proof, hashes[i], root)


def test_validate_proof_bad_hash():
    tree = MerkleTree()
    hashes = [_hash(f"cert{i}") for i in range(2)]
    for h in hashes:
        tree.add_leaf(h)
    tree.make_tree()

    root = tree.get_merkle_root()
    proof = tree.get_proof(0)
    assert not tree.validate_proof(proof, _hash("wrong"), root)


def test_empty_tree():
    tree = MerkleTree()
    tree.make_tree()
    assert not tree.is_ready
    assert tree.get_merkle_root() is None
    assert tree.get_proof(0) == []
