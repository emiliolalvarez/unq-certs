from __future__ import annotations

import base64
import json
import zlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from eth_account import Account
from eth_account.messages import encode_defunct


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


def sign_status_list_credential(
    *,
    credential: dict[str, Any],
    private_key_path: Path,
    verification_method: str,
) -> dict[str, Any]:
    private_key = private_key_path.read_text(encoding="utf-8").strip()
    payload = _canonical_payload(credential)
    message = encode_defunct(text=payload)
    signed = Account.sign_message(message, private_key=private_key)

    proof = {
        "type": "DataIntegrityProof",
        "cryptosuite": "ethereum-personal-sign-2023",
        "proofPurpose": "assertionMethod",
        "created": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "verificationMethod": verification_method,
        "proofValue": signed.signature.hex(),
    }

    result = dict(credential)
    result["proof"] = proof
    return result
