from __future__ import annotations

from typing import Any

import httpx


class DIDResolutionError(Exception):
    pass


async def resolve_did_document(
    client: httpx.AsyncClient, resolver_url: str, did: str
) -> dict[str, Any]:
    """Resolve a DID via the did-resolver service. Returns the didDocument."""
    url = f"{resolver_url}/{did}"
    response = await client.get(url)
    response.raise_for_status()

    resolution = response.json()

    metadata = resolution.get("didResolutionMetadata", {})
    if metadata.get("error"):
        raise DIDResolutionError(
            f"DID resolution error: {metadata['error']} - {metadata.get('message', '')}"
        )

    doc = resolution.get("didDocument")
    if doc is None:
        raise DIDResolutionError(f"No didDocument in resolution for {did}")

    return doc
