from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import jsonschema


class CertificateValidator:
    def __init__(self, schema_path: Path) -> None:
        with open(schema_path) as f:
            self._schema = json.load(f)

    def validate(
        self, certificate: dict[str, Any], ignore_proof: bool = True
    ) -> list[str]:
        schema = copy.deepcopy(self._schema)
        if ignore_proof and "proof" in schema.get("required", []):
            schema["required"] = [
                r for r in schema["required"] if r != "proof"
            ]
        errors: list[str] = []
        validator = jsonschema.Draft7Validator(schema)
        for error in sorted(validator.iter_errors(certificate), key=str):
            errors.append(f"{error.json_path}: {error.message}")
        return errors
