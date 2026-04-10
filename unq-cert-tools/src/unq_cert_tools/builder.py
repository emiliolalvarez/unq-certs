from __future__ import annotations

import copy
import uuid
from datetime import datetime, timezone
from typing import Any

from .models import FieldType, TemplateModel


def build_unsigned_certificate(
    template: TemplateModel,
    recipient: dict[str, Any],
    issuer_id: str,
    nonce: str,
) -> dict[str, Any]:
    cert_uuid = str(uuid.uuid4())
    cert_id = f"urn:uuid:{cert_uuid}"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Build credentialSubject
    credential_subject: dict[str, Any] = {
        "id": recipient[template.credential_subject.id_source],
    }
    for field_name, field_def in template.credential_subject.fields.items():
        value = recipient.get(field_def.source, "")
        if field_def.type == FieldType.ID_OBJECT:
            credential_subject[field_name] = {"id": value}
        elif field_def.type == FieldType.NUMBER:
            try:
                credential_subject[field_name] = float(value) if "." in str(value) else int(value)
            except (ValueError, TypeError):
                credential_subject[field_name] = value
        elif field_def.type == FieldType.BOOLEAN:
            credential_subject[field_name] = str(value).lower() in ("true", "1", "yes")
        else:
            credential_subject[field_name] = value

    # Resolve issuer and nonce (template overrides config)
    effective_issuer = template.issuer or issuer_id
    effective_nonce = template.nonce or nonce

    # Assemble certificate — key order matches golden reference
    cert: dict[str, Any] = {
        "@context": copy.deepcopy(template.context),
        "type": list(template.type),
        "issuer": effective_issuer,
        "issuanceDate": now,
        "id": cert_id,
        "credentialSubject": credential_subject,
        "nonce": effective_nonce,
        "display": {
            "contentMediaType": template.display.content_media_type,
            "content": recipient.get(template.display_content_source, ""),
        },
        "name": recipient.get(template.name_source, ""),
    }

    return cert
