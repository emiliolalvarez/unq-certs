from __future__ import annotations

import uuid
from datetime import datetime, timezone

import base58
import cbor2

from ..pipeline.context import PipelineContext, PipelineError

# CBOR integer key mappings from lds-merkle-proof-2019
_KEY_PATH = 3
_KEY_MERKLE_ROOT = 0
_KEY_TARGET_HASH = 1
_KEY_ANCHORS = 2

# Path direction
_DIR_LEFT = 0
_DIR_RIGHT = 1

# Anchor keys
_ANCHOR_CHAIN = 0       # 0=btc, 1=eth
_ANCHOR_NETWORK = 1     # chain_id (11155111 for Sepolia)
_ANCHOR_TX_ID = 2

_CHAIN_ETH = 1


def _encode_proof_value(
    merkle_root_hex: str,
    target_hash_hex: str,
    merkle_proof: list[dict],
    tx_hash: str,
    chain_id: int,
) -> str:
    """Encode Merkle proof as CBOR + base58btc multibase (matching lds-merkle-proof-2019)."""

    # Encode path: list of [direction, cbor(sibling_hash_hex)]
    path = []
    for node in merkle_proof:
        if "left" in node:
            path.append([_DIR_LEFT, cbor2.dumps(node["left"])])
        elif "right" in node:
            path.append([_DIR_RIGHT, cbor2.dumps(node["right"])])

    # Encode anchor: [[chain_type, chain_id], [network, chain_id], [tx_id, cbor(tx_hash)]]
    anchor = [
        [_ANCHOR_CHAIN, _CHAIN_ETH],
        [_ANCHOR_NETWORK, chain_id],
        [_ANCHOR_TX_ID, cbor2.dumps(tx_hash)],
    ]

    # Build CBOR structure: array of [key, value] pairs
    cbor_data = [
        [_KEY_PATH, path],
        [_KEY_MERKLE_ROOT, cbor2.dumps(merkle_root_hex)],
        [_KEY_TARGET_HASH, cbor2.dumps(target_hash_hex)],
        [_KEY_ANCHORS, [anchor]],
    ]

    cbor_bytes = cbor2.dumps(cbor_data)

    # Multibase: "z" prefix = base58btc
    return "z" + base58.b58encode(cbor_bytes).decode("ascii")


class GenerateProofsAction:
    @property
    def name(self) -> str:
        return "generate_proofs"

    def execute(self, context: PipelineContext) -> PipelineContext:
        if context.merkle_tree is None or context.tx_hash is None:
            context.errors.append(
                PipelineError(
                    action=self.name,
                    message="Merkle tree or tx_hash not available",
                )
            )
            return context

        config = context.config
        tree = context.merkle_tree

        for idx, cert_data in enumerate(context.certificates):
            merkle_proof = tree.get_proof(idx)

            proof_value = _encode_proof_value(
                merkle_root_hex=context.merkle_root_hex,
                target_hash_hex=cert_data.certificate_hash,
                merkle_proof=merkle_proof,
                tx_hash=context.tx_hash,
                chain_id=config.chain_id,
            )

            cert_data.proof_object = {
                "id": f"urn:uuid:{uuid.uuid4()}",
                "type": "DataIntegrityProof",
                "cryptosuite": "merkle-proof-2019",
                "proofPurpose": "assertionMethod",
                "created": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "proofValue": proof_value,
                "verificationMethod": config.verification_method,
            }

        return context
