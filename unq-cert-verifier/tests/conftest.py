from __future__ import annotations

import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture()
def signed_cert() -> dict:
    with open(FIXTURES / "signed_cert.json") as f:
        return json.load(f)
