from __future__ import annotations

from pathlib import Path

import pytest

from unq_cert_tools.template_engine import TemplateEngine, TemplateNotFoundError


def test_load_templates(templates_dir: Path):
    engine = TemplateEngine(templates_dir)
    assert engine.list_templates() == ["academic-degree"]


def test_resolve_by_name(templates_dir: Path):
    engine = TemplateEngine(templates_dir)
    tmpl = engine.resolve("academic-degree")
    assert tmpl["type"] == ["VerifiableCredential", "BlockcertsCredential"]


def test_resolve_not_found(templates_dir: Path):
    engine = TemplateEngine(templates_dir)
    with pytest.raises(TemplateNotFoundError) as exc_info:
        engine.resolve("nonexistent")
    assert exc_info.value.name == "nonexistent"
    assert "academic-degree" in exc_info.value.available


def test_resolve_inline(templates_dir: Path):
    engine = TemplateEngine(templates_dir)
    inline = {"type": "test", "id": "*|CERTUID|*"}
    result = engine.resolve(inline)
    assert result is inline


def test_scan_placeholders(templates_dir: Path):
    engine = TemplateEngine(templates_dir)
    fields = engine.get_required_fields("academic-degree")
    # Should contain recipient fields, not system fields (DATE, CERTUID)
    assert "RECIPIENT_NAME" in fields
    assert "PUBKEY" in fields
    assert "ALUMNI_OF" in fields
    assert "FINAL_GRADE" in fields
    assert "DEGREE_NAME" in fields
    assert "DISPLAY_CONTENT" in fields
    # System fields should NOT be in required
    assert "DATE" not in fields
    assert "CERTUID" not in fields


def test_validate_recipient_ok(templates_dir: Path, sample_recipient: dict):
    engine = TemplateEngine(templates_dir)
    tmpl = engine.resolve("academic-degree")
    errors = engine.validate_recipient(tmpl, sample_recipient)
    assert errors == []


def test_validate_recipient_missing_fields(templates_dir: Path):
    engine = TemplateEngine(templates_dir)
    tmpl = engine.resolve("academic-degree")
    errors = engine.validate_recipient(tmpl, {"recipient_name": "Test"})
    assert len(errors) > 0
    messages = " ".join(errors)
    assert "ALUMNI_OF" in messages
    assert "PUBKEY" in messages


def test_get_template(templates_dir: Path):
    engine = TemplateEngine(templates_dir)
    tmpl = engine.get_template("academic-degree")
    assert "*|DATE|*" in tmpl["issuanceDate"]


def test_get_template_not_found(templates_dir: Path):
    engine = TemplateEngine(templates_dir)
    with pytest.raises(TemplateNotFoundError):
        engine.get_template("missing")


def test_empty_templates_dir(tmp_path: Path):
    empty = tmp_path / "empty_templates"
    empty.mkdir()
    engine = TemplateEngine(empty)
    assert engine.list_templates() == []
