"""Shared pytest fixtures.

Tests run against a throwaway SQLite file so the real data/library.db is never
touched.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.main import create_app  # noqa: E402


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    app = create_app(tmp_path / "test-library.db")
    with TestClient(app) as test_client:
        yield test_client


def make_item(**overrides):
    payload = {
        "name": "El Quijote",
        "author": "Miguel de Cervantes",
        "format": "libro",
        "completion": "no",
    }
    payload.update(overrides)
    return payload
