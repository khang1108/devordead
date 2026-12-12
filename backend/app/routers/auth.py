from __future__ import annotations

import hashlib
import logging
import secrets
import time
import uuid
from datetime import datetime, timezone
from urllib.parse import urlencode

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from .. import config, mailer
from ..database import get_db
from ..security import (
    create_access_token,
    derive_initials,
    get_authenticated_user,
    hash_password,
    row_to_user_profile,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Auth (UC01)"])
log = logging.getLogger("devordead.auth")


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=8)
    name: str | None = None


class LoginRequest(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=1)


class ForgotPasswordRequest(BaseModel):
    email: str = Field(min_length=3)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest):
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Địa chỉ email không hợp lệ.")
    if len(payload.password) < 8:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Mật khẩu phải có ít nhất 8 ký tự.",
        )

    with get_db() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email này đã được đăng ký.",
            )

        user_id = f"u-{uuid.uuid4().hex[:10]}"
        raw_name = (payload.name or "").strip() or email.split("@")[0].replace(".", " ").replace("_", " ").title()
        initials = derive_initials(raw_name, "UV")
        pw_hash = hash_password(payload.password)
        created_at = datetime.now(timezone.utc).isoformat()

        conn.execute(
            """
            INSERT INTO users (id, email, password_hash, name, initials, account_role, role, level, streak_days, created_at)
            VALUES (?, ?, ?, ?, ?, 'candidate', 'Backend', 'Fresher', 1, ?)
            """,
            (user_id, email, pw_hash, raw_name, initials, created_at),
        )
        row = dict(conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())

    token = create_access_token(row["id"], row["email"], row["account_role"])
    return {
        "accessToken": token,
        "tokenType": "Bearer",
        "user": row_to_user_profile(row),
    }


@router.post("/login")
def login(payload: LoginRequest):
    email = payload.email.strip().lower()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not row or not verify_password(payload.password, row["password_hash"]):
            # UC01 · E2: generic error without revealing whether email or password was wrong
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email hoặc mật khẩu không đúng.",
            )
        user_dict = dict(row)

    token = create_access_token(user_dict["id"], user_dict["email"], user_dict["account_role"])
    return {
        "accessToken": token,
        "tokenType": "Bearer",
        "user": row_to_user_profile(user_dict),
    }


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=16)
    password: str = Field(min_length=8)


def _issue_session(user_row: dict) -> dict:
    token = create_access_token(user_row["id"], user_row["email"], user_row["account_role"])
    return {"accessToken": token, "tokenType": "Bearer", "user": row_to_user_profile(user_row)}


@router.get("/oauth/providers")
def oauth_providers():
    """Which OAuth providers are configured on this server (UI hides the others)."""
    return {name: bool(cfg["client_id"] and cfg["client_secret"]) for name, cfg in config.OAUTH.items()}


@router.get("/oauth/{provider}")
def oauth_start(provider: str):
    """UC01: start an OAuth2 authorization-code flow; returns the provider URL to redirect to."""
    prov = provider.strip().lower()
    cfg = config.OAUTH.get(prov)
    if cfg is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nhà cung cấp OAuth không được hỗ trợ.")
    if not (cfg["client_id"] and cfg["client_secret"]):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Đăng nhập bằng {prov.capitalize()} chưa được cấu hình trên máy chủ.",
        )
    state = secrets.token_urlsafe(24)
    with get_db() as conn:
        conn.execute("DELETE FROM oauth_states WHERE created_at < ?", (time.time() - 600,))
        conn.execute("INSERT INTO oauth_states (state, provider, created_at) VALUES (?, ?, ?)", (state, prov, time.time()))
    params = {
        "client_id": cfg["client_id"],
        "redirect_uri": _callback_url(prov),
        "scope": cfg["scope"],
        "state": state,
        "response_type": "code",
    }
    return {"authorizeUrl": f"{cfg['authorize_url']}?{urlencode(params)}"}


def _callback_url(provider: str) -> str:
    return f"{config.BACKEND_URL}/api/v1/auth/oauth/{provider}/callback"


def _fetch_oauth_identity(provider: str, code: str) -> tuple[str, str, str]:
    """Exchange the code and return (subject, email, display_name)."""
    import httpx

    cfg = config.OAUTH[provider]
    with httpx.Client(timeout=15) as client:
        tok = client.post(
            cfg["token_url"],
            data={
                "client_id": cfg["client_id"],
                "client_secret": cfg["client_secret"],
                "code": code,
                "redirect_uri": _callback_url(provider),
                "grant_type": "authorization_code",
            },
            headers={"Accept": "application/json"},
        )
        tok.raise_for_status()
        access_token = tok.json().get("access_token")
        if not access_token:
            raise ValueError("Nhà cung cấp không trả về access token.")
        headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}
        info = client.get(cfg["userinfo_url"], headers=headers)
        info.raise_for_status()
        data = info.json()
        if provider == "google":
            if not data.get("email_verified", False):
                raise ValueError("Email Google chưa được xác minh.")
            return str(data["sub"]), str(data["email"]).lower(), str(data.get("name") or data["email"])
        email = data.get("email")
        if not email:
            emails = client.get(cfg["emails_url"], headers=headers)
            emails.raise_for_status()
            primary = next((e for e in emails.json() if e.get("primary") and e.get("verified")), None)
            if not primary:
                raise ValueError("Tài khoản GitHub chưa có email chính đã xác minh.")
            email = primary["email"]
        return str(data["id"]), str(email).lower(), str(data.get("name") or data.get("login") or email)


@router.get("/oauth/{provider}/callback")
def oauth_callback(provider: str, code: str | None = None, state: str | None = None, error: str | None = None):
    prov = provider.strip().lower()
    fail = lambda msg: RedirectResponse(f"{config.FRONTEND_URL}/app/#/login?{urlencode({'oauthError': msg})}")  # noqa: E731
    if prov not in config.OAUTH:
        return fail("Nhà cung cấp OAuth không được hỗ trợ.")
    if error or not code or not state:
        return fail("Bạn đã hủy hoặc nhà cung cấp từ chối đăng nhập.")
    with get_db() as conn:
        row = conn.execute("SELECT provider, created_at FROM oauth_states WHERE state = ?", (state,)).fetchone()
        conn.execute("DELETE FROM oauth_states WHERE state = ?", (state,))
    if not row or row["provider"] != prov or row["created_at"] < time.time() - 600:
        return fail("Phiên đăng nhập OAuth không hợp lệ hoặc đã hết hạn.")
    try:
        subject, email, display_name = _fetch_oauth_identity(prov, code)
    except Exception as exc:  # network / provider errors are reported, never turned into a login
        log.warning("oauth %s failed: %s", prov, exc)
        return fail("Không xác thực được với nhà cung cấp OAuth.")

    with get_db() as conn:
        ident = conn.execute("SELECT user_id FROM auth_identities WHERE provider = ? AND subject = ?", (prov, subject)).fetchone()
        if ident:
            user_row = conn.execute("SELECT * FROM users WHERE id = ?", (ident["user_id"],)).fetchone()
        else:
            user_row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            if not user_row:
                user_id = f"u-{uuid.uuid4().hex[:10]}"
                conn.execute(
                    """
                    INSERT INTO users (id, email, password_hash, name, initials, account_role, role, level, streak_days, created_at)
                    VALUES (?, ?, ?, ?, ?, 'candidate', 'Backend', 'Fresher', 1, ?)
                    """,
                    (user_id, email, hash_password(secrets.token_hex(16)), display_name, derive_initials(display_name, "OA"),
                     datetime.now(timezone.utc).isoformat()),
                )
                user_row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            conn.execute(
                "INSERT INTO auth_identities (provider, subject, user_id, created_at) VALUES (?, ?, ?, ?)",
                (prov, subject, user_row["id"], datetime.now(timezone.utc).isoformat()),
            )
        session = _issue_session(dict(user_row))
    # Token travels in the URL fragment so it never reaches server logs.
    return RedirectResponse(f"{config.FRONTEND_URL}/app/#/login?oauthToken={session['accessToken']}")


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, background: BackgroundTasks):
    email = payload.email.strip().lower()
    if "@" not in email:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Vui lòng nhập địa chỉ email hợp lệ.")
    with get_db() as conn:
        row = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if row:
            token = secrets.token_urlsafe(32)
            conn.execute(
                "INSERT INTO password_resets (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
                (_hash_token(token), row["id"], time.time() + config.RESET_TOKEN_TTL_SEC),
            )
            link = f"{config.FRONTEND_URL}/app/#/reset-password?token={token}"
            if mailer.is_configured():
                # Sent after the response so timing does not reveal whether the account exists.
                background.add_task(mailer.send_password_reset, email, link)
            else:
                # Development without SMTP: the link goes to the server log only.
                log.warning("Password reset link for %s: %s", email, link)
    # Same response whether or not the account exists (no account enumeration).
    return {"message": f"Nếu tài khoản {email} tồn tại, hướng dẫn đặt lại mật khẩu đã được gửi."}


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest):
    now = time.time()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM password_resets WHERE token_hash = ?", (_hash_token(payload.token),)).fetchone()
        if not row or row["used_at"] is not None or row["expires_at"] < now:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Liên kết đặt lại mật khẩu không hợp lệ hoặc đã hết hạn.")
        # Mark used first: a token works exactly once even under concurrent requests.
        cur = conn.execute(
            "UPDATE password_resets SET used_at = ? WHERE token_hash = ? AND used_at IS NULL", (now, row["token_hash"])
        )
        if cur.rowcount != 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Liên kết đặt lại mật khẩu đã được sử dụng.")
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(payload.password), row["user_id"]))
    return {"message": "Đã đặt lại mật khẩu. Vui lòng đăng nhập bằng mật khẩu mới."}


@router.get("/me")
def me(user: dict = Depends(get_authenticated_user)):
    return row_to_user_profile(user)
