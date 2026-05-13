from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from pyld import jsonld

from ..pipeline.context import PipelineContext, PipelineError

logger = logging.getLogger("unq_cert_issuer.actions.canonicalize")

# Cache for JSON-LD context documents
_CONTEXT_CACHE: dict[str, Any] = {}


def _build_document_loader(cache_dir: Path):
    """Create a document loader that checks local cache first."""
    default_loader = jsonld.requests_document_loader()

    def _loader(url: str, options: dict | None = None):
        if url in _CONTEXT_CACHE:
            return _CONTEXT_CACHE[url]

        # Check local cache directory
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

        # Fallback to HTTP
        result = default_loader(url, options)
        _CONTEXT_CACHE[url] = result
        return result

    return _loader


class CanonicalizeAction:
    @property
    def name(self) -> str:
        return "canonicalize"

    def execute(self, context: PipelineContext) -> PipelineContext:
        cache_dir = Path(context.config.context_cache_dir)
        loader = _build_document_loader(cache_dir)

        for cert_data in context.certificates:
            try:
                normalized = jsonld.normalize(
                    cert_data.unsigned_certificate,
                    {
                        "algorithm": "URDNA2015",
                        "format": "application/n-quads",
                        "documentLoader": loader,
                    },
                )
                cert_data.canonical_form = normalized.encode("utf-8")
            except Exception as exc:
                context.errors.append(
                    PipelineError(
                        action=self.name,
                        message=f"Canonicalization failed for cert {cert_data.uid}: {exc}",
                    )
                )
                return context

        return context
