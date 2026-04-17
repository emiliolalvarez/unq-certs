from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
from typing import Any

from pyld import jsonld

logger = logging.getLogger("unq_cert_verifier.canonicalize")

_CONTEXT_CACHE: dict[str, Any] = {}


def _build_document_loader(cache_dir: Path):
    default_loader = jsonld.requests_document_loader()

    def _loader(url: str, options: dict | None = None):
        if url in _CONTEXT_CACHE:
            return _CONTEXT_CACHE[url]
        safe_name = url.replace("https://", "").replace("http://", "").replace("/", "_")
        cached_file = cache_dir / f"{safe_name}.json"
        if cached_file.is_file():
            with open(cached_file) as f:
                doc = json.load(f)
            result = {
                "contentType": "application/ld+json",
                "contextUrl": None,
                "documentUrl": url,
                "document": doc,
            }
            _CONTEXT_CACHE[url] = result
            return result
        result = default_loader(url, options)
        _CONTEXT_CACHE[url] = result
        return result

    return _loader


def canonicalize_and_hash(certificate: dict[str, Any], cache_dir: Path) -> str:
    """Canonicalize (URDNA2015) and SHA-256 hash a certificate. Returns hex digest."""
    loader = _build_document_loader(cache_dir)
    normalized = jsonld.normalize(
        certificate,
        {
            "algorithm": "URDNA2015",
            "format": "application/n-quads",
            "documentLoader": loader,
        },
    )
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()
