from __future__ import annotations

import base64
import zlib

from unq_cert_issuer.revocation_status_list import encode_revocation_bits


def _decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return zlib.decompress(base64.urlsafe_b64decode(encoded + padding))


def test_encode_revocation_bits_marks_indices() -> None:
    encoded = encode_revocation_bits(capacity=16, revoked_indices=[1, 3, 8])
    raw = _decode(encoded)

    assert raw[0] & (1 << 1)
    assert raw[0] & (1 << 3)
    assert raw[1] & (1 << 0)
    assert not (raw[0] & (1 << 2))


def test_encode_revocation_bits_rejects_out_of_range() -> None:
    try:
        encode_revocation_bits(capacity=8, revoked_indices=[8])
        assert False, "Expected ValueError"
    except ValueError:
        pass
