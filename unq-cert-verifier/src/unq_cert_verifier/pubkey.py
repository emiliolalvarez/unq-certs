from __future__ import annotations

import base64
from typing import Any

from eth_keys import keys


class PublicKeyError(Exception):
    pass


def _base64url_decode(s: str) -> bytes:
    """Decode base64url (no padding) to bytes."""
    s += "=" * (4 - len(s) % 4)
    return base64.urlsafe_b64decode(s)


def eth_address_from_jwk(jwk: dict[str, Any]) -> str:
    """Derive Ethereum checksum address from a JWK (EC secp256k1 / K-256)."""
    crv = jwk.get("crv", "")
    if crv not in ("secp256k1", "K-256"):
        raise PublicKeyError(f"Unsupported curve: {crv}. Expected secp256k1 or K-256.")

    x_bytes = _base64url_decode(jwk["x"])
    y_bytes = _base64url_decode(jwk["y"])

    if len(x_bytes) != 32 or len(y_bytes) != 32:
        raise PublicKeyError(f"Invalid key size: x={len(x_bytes)}, y={len(y_bytes)}")

    # eth_keys expects 64 bytes (x || y) without 0x04 prefix
    public_key = keys.PublicKey(x_bytes + y_bytes)
    return public_key.to_checksum_address().lower()


def eth_address_from_koblitz(value: str) -> str:
    """Extract Ethereum address from ecdsa-koblitz-pubkey:0x... format."""
    if ":" not in value:
        raise PublicKeyError(f"Invalid ecdsa-koblitz-pubkey format: {value}")
    address = value.split(":", 1)[1]
    if not address.startswith("0x") or len(address) != 42:
        raise PublicKeyError(f"Invalid Ethereum address: {address}")
    return address.lower()


def derive_eth_address(verification_method: dict[str, Any]) -> str:
    """Derive ETH address from a DID verificationMethod. Supports JWK and koblitz."""
    if "publicKeyJwk" in verification_method:
        return eth_address_from_jwk(verification_method["publicKeyJwk"])

    vm_id = verification_method.get("id", "")
    if "ecdsa-koblitz-pubkey:" in vm_id:
        return eth_address_from_koblitz(vm_id.split("ecdsa-koblitz-pubkey:", 1)[1])

    raise PublicKeyError(
        "No supported public key format found. Expected publicKeyJwk or ecdsa-koblitz-pubkey."
    )
