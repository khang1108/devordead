"""UC01 – Đăng ký, đăng nhập, đặt lại mật khẩu, OAuth."""
from __future__ import annotations

import hashlib
import logging
import re
import uuid


def test_register_login_me(client):
    email = f"a-{uuid.uuid4().hex[:6]}@test.local"
    r = client.post("/api/v1/auth/register", json={"email": email, "password": "password-123"})
    assert r.status_code == 201
    token = r.json()["accessToken"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["email"] == email
    assert me.json()["accountRole"] == "candidate"
    login = client.post("/api/v1/auth/login", json={"email": email.upper(), "password": "password-123"})
    assert login.status_code == 200


def test_register_rejects_duplicate_and_weak_password(client, make_user):
    u = make_user()
    dup = client.post("/api/v1/auth/register", json={"email": u["email"], "password": "password-123"})
    assert dup.status_code == 409
    weak = client.post("/api/v1/auth/register", json={"email": "weak@test.local", "password": "short"})
    assert weak.status_code == 422


def test_login_error_does_not_reveal_which_field_is_wrong(client, make_user):
    u = make_user()
    wrong_pw = client.post("/api/v1/auth/login", json={"email": u["email"], "password": "wrong-password"})
    no_user = client.post("/api/v1/auth/login", json={"email": "nobody@test.local", "password": "wrong-password"})
    assert wrong_pw.status_code == no_user.status_code == 401
    assert wrong_pw.json()["detail"] == no_user.json()["detail"]


def test_tampered_or_missing_token_is_rejected(client, make_user):
    u = make_user()
    assert client.get("/api/v1/auth/me").status_code == 401
    bad = u["token"][:-2] + ("AA" if not u["token"].endswith("AA") else "BB")
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {bad}"}).status_code == 401


def test_password_reset_token_is_single_use(client, make_user, caplog):
    u = make_user()
    with caplog.at_level(logging.WARNING, logger="devordead.auth"):
        r = client.post("/api/v1/auth/forgot-password", json={"email": u["email"]})
    assert r.status_code == 200
    assert "token" not in r.json()  # never leaked in the HTTP response
    m = re.search(r"token=([\w\-]+)", caplog.text)
    assert m, "reset link should be written to the server log"
    token = m.group(1)

    ok = client.post("/api/v1/auth/reset-password", json={"token": token, "password": "new-password-456"})
    assert ok.status_code == 200
    again = client.post("/api/v1/auth/reset-password", json={"token": token, "password": "other-password-789"})
    assert again.status_code == 400
    assert client.post("/api/v1/auth/login", json={"email": u["email"], "password": "new-password-456"}).status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": u["email"], "password": "password-123"}).status_code == 401


def test_forgot_password_same_response_for_unknown_email(client, make_user):
    u = make_user()
    a = client.post("/api/v1/auth/forgot-password", json={"email": u["email"]}).json()["message"]
    b = client.post("/api/v1/auth/forgot-password", json={"email": "ghost@test.local"}).json()["message"]
    assert a.replace(u["email"], "X") == b.replace("ghost@test.local", "X")


def test_oauth_unconfigured_provider_does_not_create_accounts(client):
    providers = client.get("/api/v1/auth/oauth/providers").json()
    assert providers == {"google": False, "github": False}
    r = client.get("/api/v1/auth/oauth/github")
    assert r.status_code == 503
    assert client.get("/api/v1/auth/oauth/myspace").status_code == 400
    # Callback with a forged state must not log anyone in.
    cb = client.get("/api/v1/auth/oauth/github/callback?code=x&state=forged", follow_redirects=False)
    assert cb.status_code in (302, 307) and "oauthError" in cb.headers["location"]
