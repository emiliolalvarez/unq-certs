from __future__ import annotations

import copy
import uuid
from datetime import datetime, timezone
from typing import Any

from .template_engine import PLACEHOLDER_RE


def _replace_placeholders(obj: Any, values: dict[str, str]) -> Any:
    """Recursively replace *|PLACEHOLDER|* tags in a JSON structure."""
    if isinstance(obj, str):
        # Replace all placeholders found in this string
        def _sub(match: Any) -> str:
            key = match.group(1)
            return values.get(key, match.group(0))
        return PLACEHOLDER_RE.sub(_sub, obj)
    elif isinstance(obj, dict):
        return {k: _replace_placeholders(v, values) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_replace_placeholders(item, values) for item in obj]
    return obj


def build_unsigned_certificate(
    template: dict[str, Any],
    recipient: dict[str, Any],
    issuer_id: str = "",
) -> dict[str, Any]:
    # Build replacement values: recipient keys (uppercased) + system fields
    values: dict[str, str] = {}
    for k, v in recipient.items():
        values[k.upper()] = str(v)

    # System-generated values
    values["CERTUID"] = str(uuid.uuid4())
    values["DATE"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if issuer_id:
        values["ISSUER_ID"] = issuer_id

    # Deep copy template and replace all placeholders
    cert = _replace_placeholders(copy.deepcopy(template), values)

    return cert
