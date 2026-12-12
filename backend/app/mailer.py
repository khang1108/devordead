"""Outgoing email over SMTP (UC01 password reset).

Settings are read from `app.config` at send time. When `DEVORDEAD_SMTP_HOST` is empty, no mail is
sent and the caller falls back to writing the link to the server log (development only).
"""
from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage

from . import config

log = logging.getLogger("devordead.mailer")


def is_configured() -> bool:
    return bool(config.SMTP_HOST)


def _connect() -> smtplib.SMTP:
    security = config.SMTP_SECURITY
    timeout = config.SMTP_TIMEOUT_SEC
    if security == "ssl":
        return smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT, timeout=timeout,
                                context=ssl.create_default_context())
    smtp = smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=timeout)
    if security == "starttls":
        smtp.starttls(context=ssl.create_default_context())
    return smtp


def send_email(to: str, subject: str, text: str) -> None:
    """Send a plain-text email. Raises on SMTP/network errors."""
    msg = EmailMessage()
    msg["From"] = config.SMTP_FROM or config.SMTP_USERNAME
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    with _connect() as smtp:
        if config.SMTP_USERNAME:
            smtp.login(config.SMTP_USERNAME, config.SMTP_PASSWORD)
        smtp.send_message(msg)


def password_reset_body(link: str, ttl_minutes: int) -> str:
    return (
        "Xin chào,\n\n"
        "Bạn (hoặc ai đó) vừa yêu cầu đặt lại mật khẩu tài khoản DevOrDead.\n"
        f"Mở liên kết sau để đặt mật khẩu mới (dùng một lần, hết hạn sau {ttl_minutes} phút):\n\n"
        f"{link}\n\n"
        "Nếu bạn không yêu cầu, hãy bỏ qua email này; mật khẩu hiện tại vẫn giữ nguyên.\n\n"
        "DevOrDead\n"
    )


def send_password_reset(to: str, link: str) -> None:
    """Background task: deliver the reset link. Failures are logged without the token."""
    try:
        send_email(to, "DevOrDead: đặt lại mật khẩu",
                   password_reset_body(link, max(1, config.RESET_TOKEN_TTL_SEC // 60)))
    except (OSError, smtplib.SMTPException) as exc:
        log.error("Could not send password reset email to %s: %s", to, exc.__class__.__name__)
