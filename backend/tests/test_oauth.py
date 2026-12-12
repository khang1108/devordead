"""UC01 OAuth2 login (Google/GitHub) against a fake provider.

`httpx.Client` is replaced by one using `httpx.MockTransport`, so the real code-exchange and
userinfo requests in `app.routers.auth` run end to end without touching the network.
"""
from __future__ import annotations

import sqlite3
import time
import uuid
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from app import config

GOOGLE = config.OAUTH["google"]
GITHUB = config.OAUTH["github"]


class FakeProvider:
    """Plays the provider's token, userinfo and emails endpoints."""

    def __init__(self):
        self.userinfo: dict = {}
        self.emails: list[dict] = []
        self.token_status = 200
        self.access_token: str | None = "provider-access-token"
        self.requests: list[httpx.Request] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        url = str(request.url)
        if url in (GOOGLE["token_url"], GITHUB["token_url"]):
            if self.token_status != 200:
                return httpx.Response(self.token_status, json={"error": "server_error"})
            body = {"token_type": "bearer"}
            if self.access_token:
                body["access_token"] = self.access_token
            return httpx.Response(200, json=body)
        if request.headers.get("Authorization") != f"Bearer {self.access_token}":
            return httpx.Response(401, json={"message": "bad token"})
        if url in (GOOGLE["userinfo_url"], GITHUB["userinfo_url"]):
            return httpx.Response(200, json=self.userinfo)
        if url == GITHUB["emails_url"]:
            return httpx.Response(200, json=self.emails)
        return httpx.Response(404)


@pytest.fixture
def provider(monkeypatch):
    fake = FakeProvider()
    real_client = httpx.Client
    monkeypatch.setattr(httpx, "Client",
                        lambda *a, **kw: real_client(*a, transport=httpx.MockTransport(fake.handler), **kw))
    for cfg, name in ((GOOGLE, "google"), (GITHUB, "github")):
        monkeypatch.setitem(cfg, "client_id", f"{name}-client-id")
        monkeypatch.setitem(cfg, "client_secret", f"{name}-client-secret")
    return fake


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(config.DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def _start(client, prov: str) -> str:
    r = client.get(f"/api/v1/auth/oauth/{prov}")
    assert r.status_code == 200, r.text
    return parse_qs(urlparse(r.json()["authorizeUrl"]).query)["state"][0]


def _callback(client, prov: str, **params) -> dict:
    r = client.get(f"/api/v1/auth/oauth/{prov}/callback", params=params, follow_redirects=False)
    assert r.status_code in (302, 307), r.text
    loc = r.headers["location"]
    assert loc.startswith(f"{config.FRONTEND_URL}/app/#/login?")
    return {k: v[0] for k, v in parse_qs(loc.split("?", 1)[1]).items()}


def _login(client, prov: str, code: str = "auth-code") -> dict:
    return _callback(client, prov, code=code, state=_start(client, prov))


def _me(client, token: str) -> dict:
    r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200, r.text
    return r.json()


def _google_user(email: str, verified: bool = True) -> dict:
    return {"sub": f"g-{uuid.uuid4().hex[:8]}", "email": email, "email_verified": verified, "name": "Google User"}


def _user_count(email: str) -> int:
    with _db() as conn:
        return conn.execute("SELECT COUNT(*) FROM users WHERE email = ?", (email,)).fetchone()[0]


# --- start ------------------------------------------------------------------------------------

def test_providers_report_configured(client, provider):
    assert client.get("/api/v1/auth/oauth/providers").json() == {"google": True, "github": True}


def test_start_builds_authorize_url_and_stores_state(client, provider):
    r = client.get("/api/v1/auth/oauth/google")
    url = urlparse(r.json()["authorizeUrl"])
    assert f"{url.scheme}://{url.netloc}{url.path}" == GOOGLE["authorize_url"]
    q = {k: v[0] for k, v in parse_qs(url.query).items()}
    assert q["client_id"] == "google-client-id"
    assert q["redirect_uri"] == f"{config.BACKEND_URL}/api/v1/auth/oauth/google/callback"
    assert q["response_type"] == "code"
    assert q["scope"] == GOOGLE["scope"]
    assert "client_secret" not in q
    with _db() as conn:
        row = conn.execute("SELECT provider FROM oauth_states WHERE state = ?", (q["state"],)).fetchone()
    assert row["provider"] == "google"


# --- successful callback ----------------------------------------------------------------------

def test_google_login_creates_candidate_and_returns_session(client, provider):
    email = f"g-{uuid.uuid4().hex[:6]}@gmail.test"
    provider.userinfo = _google_user(email.upper())
    result = _login(client, "google", code="google-code-123")

    assert "oauthError" not in result
    me = _me(client, result["oauthToken"])
    assert me["email"] == email  # stored lower-case
    assert me["accountRole"] == "candidate"
    assert me["name"] == "Google User"

    token_req = provider.requests[0]
    form = parse_qs(token_req.content.decode())
    assert form["code"] == ["google-code-123"]
    assert form["client_secret"] == ["google-client-secret"]
    assert form["grant_type"] == ["authorization_code"]
    assert form["redirect_uri"] == [f"{config.BACKEND_URL}/api/v1/auth/oauth/google/callback"]


def test_repeat_login_reuses_same_account(client, provider):
    email = f"g-{uuid.uuid4().hex[:6]}@gmail.test"
    provider.userinfo = _google_user(email)
    first = _me(client, _login(client, "google")["oauthToken"])
    second = _me(client, _login(client, "google")["oauthToken"])
    assert first["id"] == second["id"]
    assert _user_count(email) == 1


def test_oauth_links_existing_password_account_by_email(client, provider, make_user):
    u = make_user("linked")
    provider.userinfo = _google_user(u["email"])
    me = _me(client, _login(client, "google")["oauthToken"])
    assert me["id"] == u["id"]
    assert _user_count(u["email"]) == 1
    # The password login still works after linking.
    assert client.post("/api/v1/auth/login", json={"email": u["email"], "password": "password-123"}).status_code == 200


def test_github_login_uses_public_email(client, provider):
    email = f"gh-{uuid.uuid4().hex[:6]}@github.test"
    provider.userinfo = {"id": 4242001, "login": "octo-dev", "name": None, "email": email}
    me = _me(client, _login(client, "github")["oauthToken"])
    assert me["email"] == email
    assert me["name"] == "octo-dev"  # falls back to login when name is empty
    assert all(str(r.url) != GITHUB["emails_url"] for r in provider.requests)


def test_github_private_email_uses_verified_primary(client, provider):
    email = f"gh-{uuid.uuid4().hex[:6]}@github.test"
    provider.userinfo = {"id": 4242002, "login": "private-dev", "name": "Private Dev", "email": None}
    provider.emails = [
        {"email": "old@github.test", "primary": False, "verified": True},
        {"email": email, "primary": True, "verified": True},
    ]
    me = _me(client, _login(client, "github")["oauthToken"])
    assert me["email"] == email


# --- provider rejects or returns bad data ------------------------------------------------------

def test_github_without_verified_primary_email_is_rejected(client, provider):
    email = f"gh-{uuid.uuid4().hex[:6]}@github.test"
    provider.userinfo = {"id": 4242003, "login": "unverified", "email": None}
    provider.emails = [{"email": email, "primary": True, "verified": False}]
    result = _login(client, "github")
    assert "oauthToken" not in result and "oauthError" in result
    assert _user_count(email) == 0


def test_google_unverified_email_is_rejected(client, provider):
    email = f"g-{uuid.uuid4().hex[:6]}@gmail.test"
    provider.userinfo = _google_user(email, verified=False)
    result = _login(client, "google")
    assert "oauthToken" not in result and "oauthError" in result
    assert _user_count(email) == 0


@pytest.mark.parametrize("token_status,access_token", [(500, "x"), (200, None)])
def test_token_exchange_failure_is_reported(client, provider, token_status, access_token):
    provider.token_status = token_status
    provider.access_token = access_token
    result = _login(client, "google")
    assert result == {"oauthError": "Không xác thực được với nhà cung cấp OAuth."}


def test_user_cancelled_at_provider(client, provider):
    state = _start(client, "google")
    result = _callback(client, "google", error="access_denied", state=state)
    assert result == {"oauthError": "Bạn đã hủy hoặc nhà cung cấp từ chối đăng nhập."}
    assert provider.requests == []


# --- state (CSRF) ------------------------------------------------------------------------------

INVALID_STATE = "Phiên đăng nhập OAuth không hợp lệ hoặc đã hết hạn."


def test_forged_state_is_rejected_without_calling_provider(client, provider):
    result = _callback(client, "google", code="c", state="forged-state")
    assert result == {"oauthError": INVALID_STATE}
    assert provider.requests == []


def test_state_is_single_use(client, provider):
    provider.userinfo = _google_user(f"g-{uuid.uuid4().hex[:6]}@gmail.test")
    state = _start(client, "google")
    assert "oauthToken" in _callback(client, "google", code="c", state=state)
    assert _callback(client, "google", code="c", state=state) == {"oauthError": INVALID_STATE}


def test_state_from_other_provider_is_rejected(client, provider):
    state = _start(client, "google")
    assert _callback(client, "github", code="c", state=state) == {"oauthError": INVALID_STATE}
    assert provider.requests == []


def test_expired_state_is_rejected(client, provider):
    state = _start(client, "google")
    with _db() as conn:
        conn.execute("UPDATE oauth_states SET created_at = ? WHERE state = ?", (time.time() - 601, state))
    assert _callback(client, "google", code="c", state=state) == {"oauthError": INVALID_STATE}
    assert provider.requests == []


def test_unknown_provider_callback(client, provider):
    assert _callback(client, "myspace", code="c", state="s") == {"oauthError": "Nhà cung cấp OAuth không được hỗ trợ."}
