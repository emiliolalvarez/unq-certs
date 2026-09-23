from __future__ import annotations

import base64
import json
import zlib
from urllib.parse import urlparse, urlunparse

from eth_keys import keys
from eth_keys.datatypes import Signature
from eth_utils import keccak

from ..context import VerificationContext
from ..models import StepResult, StepStatus

STEP_NAME = "Check revocation"


def _apply_host_remap(url: str, remap: str) -> str:
    rules = [r.strip() for r in remap.split(",") if r.strip()]
    if not rules:
        return url

    parsed = urlparse(url)
    netloc = parsed.netloc
    if not netloc:
        return url

    for rule in rules:
        if "=" not in rule:
            continue
        src, dst = [p.strip() for p in rule.split("=", 1)]
        if src and netloc == src:
            return urlunparse(parsed._replace(netloc=dst))
    return url


async def check_revocation(ctx: VerificationContext) -> StepResult:
    status = ctx.certificate.get("credentialStatus")
    if status is None:
        # credentialStatus is optional in the W3C VC data model. A credential
        # that does not declare one is simply not revocable — a valid state,
        # not a verification error. Blockcerts certificates issued by the
        # reference implementation carry none, so failing here would reject
        # every one of them.
        return StepResult(
            name=STEP_NAME,
            status=StepStatus.SKIP,
            message="No revocation mechanism declared — credential is not revocable",
        )

    if not isinstance(status, dict):
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message="Invalid credentialStatus format")

    status_list_url = status.get("statusListCredential")
    status_list_index = status.get("statusListIndex")
    if not status_list_url or status_list_index is None:
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message="Missing status list reference")

    try:
        index = int(status_list_index)
    except (TypeError, ValueError):
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message="Invalid statusListIndex")

    if ctx.http_client is None:
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message="HTTP client not available")

    remap = ctx.settings.revocation_host_remap if ctx.settings else ""
    base_url = _apply_host_remap(str(status_list_url), remap)
    url = base_url
    timeout = ctx.settings.revocation_timeout_seconds if ctx.settings else 10.0

    try:
        resp = await ctx.http_client.get(url, timeout=timeout)
    except Exception as exc:
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message=f"Revocation lookup failed: {exc}")

    if resp.status_code != 200:
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message=f"Revocation lookup HTTP {resp.status_code}")

    payload = resp.json()
    valid, error = _validate_status_list_credential(payload, expected_url=str(status_list_url), ctx=ctx)
    if not valid:
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message=error or "Invalid status list credential")

    try:
        revoked = _read_status_bit(payload["credentialSubject"]["encodedList"], index)
    except Exception as exc:
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message=f"Invalid encodedList: {exc}")

    if revoked:
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message="Certificate is revoked")

    return StepResult(name=STEP_NAME, status=StepStatus.PASS)


def _validate_status_list_credential(payload: dict, *, expected_url: str, ctx: VerificationContext) -> tuple[bool, str | None]:
    if not isinstance(payload, dict):
        return False, "Status list payload must be an object"

    types = payload.get("type")
    if not isinstance(types, list) or "StatusList2021Credential" not in types:
        return False, "Invalid status list credential type"

    if payload.get("id") != expected_url:
        return False, "Status list id mismatch"

    subject = payload.get("credentialSubject")
    if not isinstance(subject, dict):
        return False, "Missing credentialSubject"
    if subject.get("type") != "StatusList2021":
        return False, "Invalid status list subject type"
    if subject.get("statusPurpose") != "revocation":
        return False, "Unsupported statusPurpose"
    if not isinstance(subject.get("encodedList"), str):
        return False, "Missing encodedList"

    proof = payload.get("proof")
    if not isinstance(proof, dict):
        return False, "Missing proof"
    if proof.get("type") != "EcdsaSecp256k1Signature2019":
        return False, "Unsupported status list proof type"
    vm_id = proof.get("verificationMethod")
    if not isinstance(vm_id, str) or not vm_id:
        return False, "Missing verificationMethod in proof"

    did_doc = ctx.did_document or {}
    methods = did_doc.get("verificationMethod", []) if isinstance(did_doc, dict) else []
    vm = _find_verification_method(methods, vm_id)
    if vm is None:
        return False, "verificationMethod not present in DID document"

    public_key = vm.get("publicKeyJwk")
    if not isinstance(public_key, dict):
        return False, "publicKeyJwk missing in DID verification method"
    x_b64 = public_key.get("x")
    y_b64 = public_key.get("y")
    if not isinstance(x_b64, str) or not isinstance(y_b64, str):
        return False, "Invalid publicKeyJwk coordinates"

    try:
        x = _b64url_to_bytes(x_b64)
        y = _b64url_to_bytes(y_b64)
        vk = keys.PublicKey(x + y)
    except Exception as exc:
        return False, f"Invalid DID public key: {exc}"

    jws = proof.get("jws")
    if not isinstance(jws, str) or ".." not in jws:
        return False, "Missing or malformed detached jws"

    try:
        import hashlib

        encoded_header, encoded_signature = jws.split("..", 1)
        header = json.loads(_b64url_to_bytes(encoded_header))
        if header.get("alg") != "ES256K" or header.get("b64") is not False:
            return False, "Unexpected JWS header for EcdsaSecp256k1Signature2019"

        verify_data = _build_verify_data(
            credential=payload,
            proof_options={k: v for k, v in proof.items() if k != "jws"},
        )
        digest = hashlib.sha256(f"{encoded_header}.".encode("utf-8") + verify_data).digest()

        signature = _b64url_to_bytes(encoded_signature)
        if len(signature) != 64:
            return False, "Signature must be 64 bytes (compact r||s)"

        # The suite signs without a recovery byte, so try both parities and
        # compare the recovered key against the one published in the DID document.
        matched = False
        for parity in (0, 1):
            try:
                if keys.Signature(signature + bytes([parity])).recover_public_key_from_msg_hash(digest) == vk:
                    matched = True
                    break
            except Exception:
                continue
    except Exception as exc:
        return False, f"Invalid status list signature: {exc}"

    if not matched:
        return False, "Status list signature does not match DID key"

    return True, None


def _read_status_bit(encoded_list: str, index: int) -> bool:
    raw = _b64url_to_bytes(encoded_list)
    bitset = zlib.decompress(raw)
    byte_index = index // 8
    bit_offset = index % 8
    if byte_index >= len(bitset):
        raise ValueError("statusListIndex out of range")
    return bool(bitset[byte_index] & (1 << bit_offset))


def _b64url_to_bytes(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def _canonical_payload(document: dict) -> str:
    return json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _eth_personal_sign_hash(payload: str) -> bytes:
    msg = payload.encode("utf-8")
    prefix = f"\x19Ethereum Signed Message:\n{len(msg)}".encode("utf-8")
    return keccak(prefix + msg)


def _parse_signature(proof_value: str) -> Signature:
    sig_bytes = bytearray(bytes.fromhex(proof_value.removeprefix("0x")))
    if len(sig_bytes) != 65:
        raise ValueError("signature must be 65 bytes")
    if sig_bytes[64] >= 27:
        sig_bytes[64] -= 27
    return Signature(bytes(sig_bytes))


def _build_verify_data(*, credential: dict, proof_options: dict) -> bytes:
    """LD-Signatures verify data: sha256(proof) || sha256(document).

    Mirrors unq_cert_issuer.revocation_status_list. Both halves are canonicalized
    with URDNA2015 independently; the proof options borrow the document's
    @context so their terms resolve, and `jws` is excluded because it is the
    value being verified.
    """
    import hashlib
    from pathlib import Path

    from pyld import jsonld

    from ..canonicalize import _build_document_loader

    loader = _build_document_loader(Path("contexts"))
    opts = {"algorithm": "URDNA2015", "format": "application/n-quads", "documentLoader": loader}

    options = {k: v for k, v in proof_options.items() if k != "jws"}
    options["@context"] = credential["@context"]
    document = {k: v for k, v in credential.items() if k != "proof"}

    proof_hash = hashlib.sha256(jsonld.normalize(options, opts).encode("utf-8")).digest()
    doc_hash = hashlib.sha256(jsonld.normalize(document, opts).encode("utf-8")).digest()
    return proof_hash + doc_hash


def _find_verification_method(methods: list, proof_vm_id: str) -> dict | None:
    dict_methods = [m for m in methods if isinstance(m, dict)]
    if not dict_methods:
        return None

    # Exact match first
    for method in dict_methods:
        if method.get("id") == proof_vm_id:
            return method

    # Fallback by fragment (helps when DID prefix changes but key fragment is stable)
    if "#" in proof_vm_id:
        fragment = proof_vm_id.split("#", 1)[1]
        frag_matches = [m for m in dict_methods if isinstance(m.get("id"), str) and m.get("id", "").split("#", 1)[-1] == fragment]
        if len(frag_matches) == 1:
            return frag_matches[0]

    return None
