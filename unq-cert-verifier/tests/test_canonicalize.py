"""Verify canonicalization hash stability for Blockcerts v3.1 certificates.

This test ensures the URDNA2015 canonicalization + SHA-256 hash produced by
the verifier matches the issuer's output for the same input certificate.

Both services MUST produce identical hashes — if pyld is upgraded in one but
not the other, this test catches the mismatch before certificates fail
verification in production.

The expected hash was computed using pyld 2.x and verified to be identical
across both services. Update EXPECTED_HASH only when intentionally changing
the canonicalization behavior across BOTH services simultaneously.
"""

import hashlib
import json
from pathlib import Path

from pyld import jsonld

import pytest

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
CONTEXTS_DIR = FIXTURES_DIR / "contexts"
CERT_PATH = FIXTURES_DIR / "canonicalize_cert.json"

# Hash computed from the fixture cert using pre-downloaded JSON-LD contexts.
# Both verifier and issuer must produce this exact hash.
# pyld 2.x and 3.x produce DIFFERENT hashes for blockcerts/v3.1 contexts.
EXPECTED_HASH = "0f66d21e3302c603b9e3139083910a1853631a8707ac62da4b1bedde421c49af"

# URL-to-filename mapping for the pre-downloaded context documents
_CONTEXT_FILES: dict[str, str] = {
    "https://www.w3.org/2018/credentials/v1": "credentials-v1.json",
    "https://w3id.org/security/data-integrity/v2": "data-integrity-v2.json",
    "https://w3id.org/blockcerts/v3.1": "blockcerts-v3-1.json",
}


def _build_test_loader(cache_dir: Path):
    """Build a document loader that uses pre-downloaded context files,
    falling back to HTTP for any uncached URLs."""
    default = jsonld.requests_document_loader()
    cache: dict[str, dict] = {}

    for url, filename in _CONTEXT_FILES.items():
        path = cache_dir / filename
        if path.is_file():
            doc = json.loads(path.read_text())
            cache[url] = {
                "contentType": "application/ld+json",
                "contextUrl": None,
                "documentUrl": url,
                "document": doc,
            }

    def loader(url: str, options: dict | None = None):
        if url in cache:
            return cache[url]
        return default(url, options)

    return loader


def canonicalize_and_hash_test(cert: dict, cache_dir: Path) -> str:
    """Canonicalize (URDNA2015) and SHA-256 hash a certificate using
    pre-downloaded context files."""
    loader = _build_test_loader(cache_dir)
    normalized = jsonld.normalize(
        cert,
        {
            "algorithm": "URDNA2015",
            "format": "application/n-quads",
            "documentLoader": loader,
        },
    )
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def test_canonicalize_fixture_exists():
    """Sanity check: the fixture file and all context files exist."""
    assert CERT_PATH.is_file(), f"Fixture not found: {CERT_PATH}"
    for url, filename in _CONTEXT_FILES.items():
        path = CONTEXTS_DIR / filename
        assert path.is_file(), f"Context not found: {path} ({url})"


def test_canonicalize_matches_expected_hash():
    """Canonicalizing the test fixture produces the expected hash.

    If this test fails, either pyld was upgraded/downgraded or the fixture
    certificate content was modified. If pyld changed, update it across
    BOTH issuer and verifier simultaneously.
    """
    cert = json.loads(CERT_PATH.read_text())
    computed = canonicalize_and_hash_test(cert, CONTEXTS_DIR)
    assert computed == EXPECTED_HASH, (
        f"Canonicalization hash mismatch\n"
        f"  Expected: {EXPECTED_HASH}\n"
        f"  Got:      {computed}\n"
        f"Pyld version may have changed. Update across both services."
    )


def test_canonicalize_deterministic():
    """Canonicalizing the same cert twice produces the same hash."""
    cert = json.loads(CERT_PATH.read_text())
    h1 = canonicalize_and_hash_test(cert, CONTEXTS_DIR)
    h2 = canonicalize_and_hash_test(cert, CONTEXTS_DIR)
    assert h1 == h2
