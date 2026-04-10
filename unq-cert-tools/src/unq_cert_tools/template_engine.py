from __future__ import annotations

import json
from pathlib import Path

from .models import TemplateModel


class TemplateNotFoundError(Exception):
    def __init__(self, name: str, available: list[str]) -> None:
        self.name = name
        self.available = available
        super().__init__(f"Template '{name}' not found. Available: {available}")


class TemplateEngine:
    def __init__(self, templates_dir: Path) -> None:
        self._templates: dict[str, TemplateModel] = {}
        self._templates_dir = templates_dir
        self._load_all()

    def _load_all(self) -> None:
        if not self._templates_dir.is_dir():
            return
        for path in sorted(self._templates_dir.glob("*.json")):
            with open(path) as f:
                data = json.load(f)
            template = TemplateModel.model_validate(data)
            self._templates[path.stem] = template

    def resolve(self, ref: str | TemplateModel) -> TemplateModel:
        if isinstance(ref, TemplateModel):
            return ref
        if ref not in self._templates:
            raise TemplateNotFoundError(ref, self.list_templates())
        return self._templates[ref]

    def validate_recipient(
        self, template: TemplateModel, recipient: dict
    ) -> list[str]:
        errors: list[str] = []
        # Check credentialSubject fields
        for field_name, field_def in template.credential_subject.fields.items():
            if field_def.required and field_def.source not in recipient:
                errors.append(
                    f"Missing required field '{field_def.source}' "
                    f"(maps to credentialSubject.{field_name})"
                )
        # Check id_source
        id_src = template.credential_subject.id_source
        if id_src not in recipient:
            errors.append(f"Missing required field '{id_src}' (maps to credentialSubject.id)")
        # Check name_source
        if template.name_source not in recipient:
            errors.append(
                f"Missing required field '{template.name_source}' (maps to certificate name)"
            )
        # Check display_content_source
        if template.display_content_source not in recipient:
            errors.append(
                f"Missing required field '{template.display_content_source}' "
                f"(maps to display.content)"
            )
        return errors

    def list_templates(self) -> list[str]:
        return sorted(self._templates.keys())

    def get_template(self, name: str) -> TemplateModel:
        if name not in self._templates:
            raise TemplateNotFoundError(name, self.list_templates())
        return self._templates[name]
