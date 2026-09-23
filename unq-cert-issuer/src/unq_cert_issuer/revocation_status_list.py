from __future__ import annotations

import base64
import json
import zlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import hashlib

from eth_keys import keys
from pyld import jsonld

from .actions.canonicalize import _build_document_loader

# The status list is fetched and verified by third-party Blockcerts tooling, so
# its signature must use a cryptosuite that tooling recognises. cert-verifier-js
# supports EcdsaSecp256k1Signature2019 and not ethereum-personal-sign-2023, which
# this module used previously — certificates were rejected for that reason alone.
PROOF_TYPE = "EcdsaSecp256k1Signature2019"

# Header fixed by @blockcerts/ecdsa-secp256k1-verification-key-2019: the payload
# is signed raw (b64=false) and omitted from the JWS, hence the detached form.
_JWS_HEADER = {"alg": "ES256K", "b64": False, "crit": ["b64"]}


def encode_revocation_bits(*, capacity: int, revoked_indices: list[int]) -> str:
    if capacity <= 0:
        raise ValueError("capacity must be > 0")

    bits = bytearray((capacity + 7) // 8)
    for index in revoked_indices:
        if index < 0 or index >= capacity:
            raise ValueError(f"revoked index out of range: {index}")
        byte_index = index // 8
        bit_offset = index % 8
        bits[byte_index] |= 1 << bit_offset

    compressed = zlib.compress(bytes(bits), level=9)
    return base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")


def _canonical_payload(document: dict[str, Any]) -> str:
    return json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def build_unsigned_status_list_credential(
    *,
    issuer_did: str,
    list_credential_url: str,
    list_number: int,
    encoded_list: str,
) -> dict[str, Any]:
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return {
        "@context": [
            "https://www.w3.org/2018/credentials/v1",
            "https://w3id.org/vc/status-list/2021/v1",
        ],
        "id": list_credential_url,
        "type": ["VerifiableCredential", "StatusList2021Credential"],
        "issuer": issuer_did,
        "issuanceDate": now,
        "name": f"UNQ revocation status list #{list_number}",
        "credentialSubject": {
            "id": f"{list_credential_url}#list",
            "type": "StatusList2021",
            "statusPurpose": "revocation",
            "encodedList": encoded_list,
        },
    }


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _canonicalize(document: dict[str, Any]) -> str:
    loader = _build_document_loader(Path("contexts"))
    return jsonld.normalize(
        document,
        {"algorithm": "URDNA2015", "format": "application/n-quads", "documentLoader": loader},
    )


def _build_verify_data(*, credential: dict[str, Any], proof_options: dict[str, Any]) -> bytes:
    """Reproduce the LD-Signatures verify data: sha256(proof) || sha256(document).

    Both halves are canonicalized with URDNA2015 independently. The proof options
    borrow the document's @context so their terms resolve; `jws` is excluded
    because it is what we are about to produce.
    """
    options = {k: v for k, v in proof_options.items() if k != "jws"}
    options["@context"] = credential["@context"]
    document = {k: v for k, v in credential.items() if k != "proof"}

    proof_hash = hashlib.sha256(_canonicalize(options).encode("utf-8")).digest()
    doc_hash = hashlib.sha256(_canonicalize(document).encode("utf-8")).digest()
    return proof_hash + doc_hash


def sign_status_list_credential(
    *,
    credential: dict[str, Any],
    private_key_path: Path,
    verification_method: str,
) -> dict[str, Any]:
    private_key = private_key_path.read_text(encoding="utf-8").strip()
    if private_key.startswith("0x"):
        private_key = private_key[2:]

    proof_options = {
        "type": PROOF_TYPE,
        "created": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "verificationMethod": verification_method,
        "proofPurpose": "assertionMethod",
    }

    verify_data = _build_verify_data(credential=credential, proof_options=proof_options)

    encoded_header = _b64url(json.dumps(_JWS_HEADER, separators=(",", ":")).encode("utf-8"))
    digest = hashlib.sha256(f"{encoded_header}.".encode("utf-8") + verify_data).digest()

    signature = keys.PrivateKey(bytes.fromhex(private_key)).sign_msg_hash(digest)
    # Compact r||s, dropping the recovery byte: the suite verifies against a known
    # public key, so recovery is not needed and the format expects 64 bytes.
    compact = signature.to_bytes()[:64]

    result = dict(credential)
    result["proof"] = {**proof_options, "jws": f"{encoded_header}..{_b64url(compact)}"}
    return result
