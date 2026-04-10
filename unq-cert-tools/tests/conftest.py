from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).parent / "fixtures"
PROJECT_ROOT = Path(__file__).parent.parent


@pytest.fixture()
def sample_recipient() -> dict:
    return {
        "recipient_name": "Juan Pérez",
        "pubkey": "ecdsa-koblitz-pubkey:msBCHdwaQ7N2ypBYupkp6uNxtr9Pg76imj",
        "identity": "juan.perez@universidad.edu",
        "final_grade": "9.5",
        "alumni_of": "https://www.unq.edu.ar",
        "degree_name": "Licenciado en Informática",
        "display_content": "<div>test</div>",
    }


@pytest.fixture()
def sample_request_body() -> dict:
    with open(FIXTURES / "sample_request.json") as f:
        return json.load(f)


@pytest.fixture()
def templates_dir(tmp_path: Path) -> Path:
    tmpl_dir = tmp_path / "templates"
    tmpl_dir.mkdir()
    with open(FIXTURES / "sample_template.json") as f:
        data = f.read()
    (tmpl_dir / "academic-degree.json").write_text(data)
    return tmpl_dir


@pytest.fixture()
def app(tmp_path: Path, templates_dir: Path):
    import os

    schema_src = PROJECT_ROOT / "schemas" / "blockcerts-v3.json"
    schema_dst = tmp_path / "schemas" / "blockcerts-v3.json"
    schema_dst.parent.mkdir(parents=True, exist_ok=True)
    schema_dst.write_text(schema_src.read_text())

    config_yaml = tmp_path / "config.yaml"
    config_yaml.write_text(
        f'issuer_id: "did:web:test.example.com"\n'
        f'templates_dir: "{templates_dir}"\n'
        f'output_dir: "{tmp_path / "output"}"\n'
        f'schema_path: "{schema_dst}"\n'
    )

    original_cwd = os.getcwd()
    os.chdir(tmp_path)
    os.environ.pop("UNQ_ISSUER_ID", None)

    from unq_cert_tools.main import app as fastapi_app

    yield fastapi_app

    os.chdir(original_cwd)


@pytest.fixture()
def client(app) -> TestClient:
    with TestClient(app) as c:
        yield c
