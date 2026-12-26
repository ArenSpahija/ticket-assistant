import os

import pytest

# No language model in tests: always use the rule-based classifier.
os.environ["USE_LLM"] = "false"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """A test client with its own empty database for every test."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
