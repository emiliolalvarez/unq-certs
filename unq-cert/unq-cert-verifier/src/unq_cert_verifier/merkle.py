"""
Minimal Merkle tree implementation for SHA-256.

Based on the logic from Tierion/pymerkletools (MIT License):
https://github.com/Tierion/pymerkletools/blob/master/merkletools/__init__.py

Only implements the subset needed for Blockcerts certificate batching:
- add_leaf (hex hash strings, no re-hashing)
- make_tree (SHA-256 binary tree)
- get_merkle_root
- get_proof (sibling path for inclusion proof)
"""

from __future__ import annotations

import hashlib


class MerkleTree:
    def __init__(self) -> None:
        self.leaves: list[bytes] = []
        self.levels: list[list[bytes]] | None = None
        self.is_ready: bool = False

    def add_leaf(self, hex_hash: str) -> None:
        """Add a leaf node from a hex-encoded hash string."""
        self.is_ready = False
        self.leaves.append(bytes.fromhex(hex_hash))

    def make_tree(self) -> None:
        """Build the Merkle tree from the added leaves."""
        if not self.leaves:
            self.is_ready = False
            return

        self.levels = [list(self.leaves)]

        while len(self.levels[0]) > 1:
            current = self.levels[0]
            next_level: list[bytes] = []

            # Process pairs
            n = len(current)
            odd = n % 2 == 1
            for i in range(0, n - 1, 2):
                combined = current[i] + current[i + 1]
                next_level.append(hashlib.sha256(combined).digest())

            # Odd node gets promoted as-is
            if odd:
                next_level.append(current[-1])

            self.levels = [next_level] + self.levels

        self.is_ready = True

    def get_merkle_root(self) -> str | None:
        """Return the Merkle root as a hex string."""
        if not self.is_ready or self.levels is None:
            return None
        return self.levels[0][0].hex()

    def get_proof(self, index: int) -> list[dict[str, str]]:
        """
        Return the Merkle proof for the leaf at the given index.

        Each element is {"left": hex} or {"right": hex} indicating
        the sibling hash and its position relative to the path node.
        """
        if self.levels is None or not self.is_ready:
            return []
        if index < 0 or index >= len(self.leaves):
            return []

        proof: list[dict[str, str]] = []

        for level_idx in range(len(self.levels) - 1, 0, -1):
            level = self.levels[level_idx]
            level_len = len(level)

            # Odd end node at this level — skip (promoted without pairing)
            if index == level_len - 1 and level_len % 2 == 1:
                index = index // 2
                continue

            is_right = index % 2 == 1
            sibling_idx = index - 1 if is_right else index + 1
            sibling_hex = level[sibling_idx].hex()

            if is_right:
                proof.append({"left": sibling_hex})
            else:
                proof.append({"right": sibling_hex})

            index = index // 2

        return proof

    def validate_proof(
        self, proof: list[dict[str, str]], target_hash: str, merkle_root: str
    ) -> bool:
        """Verify a Merkle proof."""
        current = bytes.fromhex(target_hash)

        for node in proof:
            if "left" in node:
                sibling = bytes.fromhex(node["left"])
                current = hashlib.sha256(sibling + current).digest()
            else:
                sibling = bytes.fromhex(node["right"])
                current = hashlib.sha256(current + sibling).digest()

        return current == bytes.fromhex(merkle_root)
