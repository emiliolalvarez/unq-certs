from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

PLACEHOLDER_RE = re.compile(r"\*\|([A-Z_]+)\|\*")

# Placeholders handled automatically by the builder (not recipient data)
SYSTEM_PLACEHOLDERS = {"DATE", "CERTUID", "ISSUER_ID"}


class TemplateNotFoundError(Exception):
    def __init__(self, name: str, available: list[str]) -> None:
        self.name = name
        self.available = available
        super().__init__(f"Template '{name}' not found. Available: {available}")


class TemplateEngine:
    def __init__(self, templates_dir: Path) -> None:
        self._templates: dict[str, dict[str, Any]] = {}
        self._placeholders: dict[str, set[str]] = {}
        self._templates_dir = templates_dir
        self._load_all()

    def _load_all(self) -> None:
        if not self._templates_dir.is_dir():
            return
        for path in sorted(self._templates_dir.glob("*.json")):
            with open(path) as f:
                data = json.load(f)
            name = path.stem
            self._templates[name] = data
            self._placeholders[name] = self._scan_placeholders(data)

    def _scan_placeholders(self, obj: Any) -> set[str]:
        """Recursively find all *|PLACEHOLDER|* tags in a template."""
        found: set[str] = set()
        if isinstance(obj, str):
            found.update(PLACEHOLDER_RE.findall(obj))
        elif isinstance(obj, dict):
            for v in obj.values():
                found.update(self._scan_placeholders(v))
        elif isinstance(obj, list):
            for item in obj:
                found.update(self._scan_placeholders(item))
        return found

    def resolve(self, ref: str | dict) -> dict[str, Any]:
        """Resolve a template reference (name or inline dict)."""
        if isinstance(ref, dict):
            return ref
        if ref not in self._templates:
            raise TemplateNotFoundError(ref, self.list_templates())
        return self._templates[ref]

    def get_required_fields(self, template_name: str) -> set[str]:
        """Return the recipient fields needed for a template (excludes system placeholders)."""
        if template_name not in self._placeholders:
            # Inline template — scan on the fly
            return set()
        return self._placeholders[template_name] - SYSTEM_PLACEHOLDERS

    def validate_recipient(
        self, template: dict[str, Any], recipient: dict[str, Any]
    ) -> list[str]:
        """Check that recipient provides all required placeholder values."""
        placeholders = self._scan_placeholders(template) - SYSTEM_PLACEHOLDERS
        # Recipient keys are matched case-insensitively: "recipient_name" → "RECIPIENT_NAME"
        provided = {k.upper() for k in recipient}
        missing = placeholders - provided
        return [f"Missing required field '{p}'" for p in sorted(missing)]

    def list_templates(self) -> list[str]:
        return sorted(self._templates.keys())

    def get_template(self, name: str) -> dict[str, Any]:
        if name not in self._templates:
            raise TemplateNotFoundError(name, self.list_templates())
        return self._templates[name]
