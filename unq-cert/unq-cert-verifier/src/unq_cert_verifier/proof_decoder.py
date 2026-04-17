"""
Decode a Blockcerts proofValue (multibase base58btc + CBOR).

Inverse of _encode_proof_value() in unq-cert-issuer/actions/generate_proofs.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import base58
import cbor2

# CBOR integer key constants (same as issuer's generate_proofs.py)
_KEY_MERKLE_ROOT = 0
_KEY_TARGET_HASH = 1
_KEY_ANCHORS = 2
_KEY_PATH = 3

_DIR_LEFT = 0
_DIR_RIGHT = 1

_ANCHOR_CHAIN = 0
_ANCHOR_NETWORK = 1
_ANCHOR_TX_ID = 2

_CHAIN_ETH = 1


@dataclass
class DecodedProof:
    merkle_root: str
    target_hash: str
    path: list[dict[str, str]] = field(default_factory=list)
    tx_hash: str = ""
    chain: str = "unknown"
    chain_id: int = 0


class ProofDecodeError(Exception):
    pass


def decode_proof_value(proof_value: str) -> DecodedProof:
    """Decode proofValue: strip 'z', base58 decode, CBOR decode with double-encoding."""
    if not proof_value or proof_value[0] != "z":
        raise ProofDecodeError("proofValue must start with 'z' (base58btc multibase)")

    try:
        raw = base58.b58decode(proof_value[1:])
    except Exception as exc:
        raise ProofDecodeError(f"base58 decode failed: {exc}") from exc

    try:
        data = cbor2.loads(raw)
    except Exception as exc:
        raise ProofDecodeError(f"CBOR decode failed: {exc}") from exc

    merkle_root: str | None = None
    target_hash: str | None = None
    path: list[dict[str, str]] = []
    tx_hash: str = ""
    chain: str = "unknown"
    chain_id: int = 0

    for item in data:
        key, value = item[0], item[1]

        if key == _KEY_PATH:
            for entry in value:
                direction, sibling_cbor = entry[0], entry[1]
                sibling = cbor2.loads(sibling_cbor)  # double-CBOR decode
                if direction == _DIR_LEFT:
                    path.append({"left": sibling})
                else:
                    path.append({"right": sibling})

        elif key == _KEY_MERKLE_ROOT:
            merkle_root = cbor2.loads(value)  # double-CBOR decode

        elif key == _KEY_TARGET_HASH:
            target_hash = cbor2.loads(value)  # double-CBOR decode

        elif key == _KEY_ANCHORS:
            for anchor in value:
                anchor_dict = dict(anchor)
                chain_type = anchor_dict.get(_ANCHOR_CHAIN)
                chain = "eth" if chain_type == _CHAIN_ETH else "btc"
                chain_id = anchor_dict.get(_ANCHOR_NETWORK, 0)
                tx_hash = cbor2.loads(anchor_dict[_ANCHOR_TX_ID])  # double-CBOR decode

    if merkle_root is None or target_hash is None:
        raise ProofDecodeError("Incomplete proof: missing merkleRoot or targetHash")

    return DecodedProof(
        merkle_root=merkle_root,
        target_hash=target_hash,
        path=path,
        tx_hash=tx_hash,
        chain=chain,
        chain_id=chain_id,
    )
