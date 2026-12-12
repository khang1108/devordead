"""Shared fixtures. Each test session uses a throw-away SQLite database and no LLM credentials,
so AI features run in their labelled heuristic mode unless a test patches `app.llm`."""
from __future__ import annotations

import os
import sys
import tempfile
import uuid
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="devordead-test-"))
os.environ["DEVORDEAD_DB_PATH"] = str(_TMP / "test.db")
os.environ["DEVORDEAD_LLM_ENABLED"] = "0"
os.environ["DEVORDEAD_LLM_PROVIDER"] = "anthropic"  # tests patch the provider explicitly; never call a real endpoint
os.environ["OPENAI_API_KEY"] = ""
os.environ["DEVORDEAD_GEMINI_API_KEY"] = ""  # STT tests patch app.stt; never call Gemini
os.environ["GEMINI_API_KEY"] = ""
os.environ["DEVORDEAD_DISABLE_SWEEPER"] = "1"
os.environ["DEVORDEAD_SMTP_HOST"] = ""  # mail tests patch app.config; never reach a real SMTP server
os.environ["DEVORDEAD_JWT_SECRET"] = "test-secret-" + uuid.uuid4().hex
os.environ["DEVORDEAD_ADMIN_EMAIL"] = "admin@test.local"
os.environ["DEVORDEAD_ADMIN_PASSWORD"] = "admin-password-123"
os.environ.setdefault("ANTHROPIC_API_KEY", "")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client() -> TestClient:
    with TestClient(app) as c:
        yield c


def _register(client: TestClient, prefix: str = "user") -> dict:
    email = f"{prefix}-{uuid.uuid4().hex[:8]}@test.local"
    res = client.post("/api/v1/auth/register", json={"email": email, "password": "password-123", "name": prefix.title()})
    assert res.status_code == 201, res.text
    body = res.json()
    return {"email": email, "token": body["accessToken"], "id": body["user"]["id"],
            "headers": {"Authorization": f"Bearer {body['accessToken']}"}}


@pytest.fixture
def make_user(client):
    return lambda prefix="user": _register(client, prefix)


@pytest.fixture
def admin_headers(client) -> dict:
    res = client.post("/api/v1/auth/login", json={"email": "admin@test.local", "password": "admin-password-123"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['accessToken']}"}
