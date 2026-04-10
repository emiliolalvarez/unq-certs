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
    assert tmpl.type == ["VerifiableCredential", "BlockcertsCredential"]


def test_resolve_not_found(templates_dir: Path):
    engine = TemplateEngine(templates_dir)
    with pytest.raises(TemplateNotFoundError) as exc_info:
        engine.resolve("nonexistent")
    assert exc_info.value.name == "nonexistent"
    assert "academic-degree" in exc_info.value.available


def test_resolve_inline(templates_dir: Path):
    from unq_cert_tools.models import TemplateModel

    engine = TemplateEngine(templates_dir)
    inline = engine.resolve("academic-degree")
    # Pass TemplateModel directly
    result = engine.resolve(inline)
    assert result is inline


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
    sources_mentioned = " ".join(errors)
    assert "alumni_of" in sources_mentioned
    assert "pubkey" in sources_mentioned


def test_get_template(templates_dir: Path):
    engine = TemplateEngine(templates_dir)
    tmpl = engine.get_template("academic-degree")
    assert tmpl.name_source == "degree_name"


def test_get_template_not_found(templates_dir: Path):
    engine = TemplateEngine(templates_dir)
    with pytest.raises(TemplateNotFoundError):
        engine.get_template("missing")


def test_empty_templates_dir(tmp_path: Path):
    empty = tmp_path / "empty_templates"
    empty.mkdir()
    engine = TemplateEngine(empty)
    assert engine.list_templates() == []
