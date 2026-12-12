"""UC01 password reset email over SMTP, against a fake SMTP server (no network)."""
from __future__ import annotations

import logging
import re
import smtplib

import pytest

from app import config, mailer


class FakeSMTP:
    """Records what the app does with an SMTP connection."""

    instances: list["FakeSMTP"] = []
    fail_on_send = False

    def __init__(self, host, port, timeout=None, context=None):
        self.host, self.port, self.timeout = host, port, timeout
        self.ssl_context = context
        self.started_tls = False
        self.login_args = None
        self.sent: list = []
        FakeSMTP.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self, context=None):
        self.started_tls = True

    def login(self, user, password):
        self.login_args = (user, password)

    def send_message(self, msg):
        if FakeSMTP.fail_on_send:
            raise smtplib.SMTPServerDisconnected("connection lost")
        self.sent.append(msg)


@pytest.fixture
def smtp(monkeypatch):
    FakeSMTP.instances = []
    FakeSMTP.fail_on_send = False
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeSMTP)
    monkeypatch.setattr(config, "SMTP_HOST", "smtp.test.local")
    monkeypatch.setattr(config, "SMTP_PORT", 587)
    monkeypatch.setattr(config, "SMTP_SECURITY", "starttls")
    monkeypatch.setattr(config, "SMTP_USERNAME", "mailer@test.local")
    monkeypatch.setattr(config, "SMTP_PASSWORD", "app-password")
    monkeypatch.setattr(config, "SMTP_FROM", "DevOrDead <no-reply@test.local>")
    return FakeSMTP


def _sent(smtp_cls):
    return [m for inst in smtp_cls.instances for m in inst.sent]


def test_forgot_password_emails_working_link(client, make_user, smtp, caplog):
    u = make_user("mail")
    with caplog.at_level(logging.WARNING, logger="devordead.auth"):
        r = client.post("/api/v1/auth/forgot-password", json={"email": u["email"]})
    assert r.status_code == 200
    assert "token" not in r.text
    # With SMTP configured the token must not be written to the log.
    assert "token=" not in caplog.text

    msgs = _sent(smtp)
    assert len(msgs) == 1
    msg = msgs[0]
    assert msg["To"] == u["email"]
    assert msg["From"] == "DevOrDead <no-reply@test.local>"
    inst = smtp.instances[0]
    assert (inst.host, inst.port) == ("smtp.test.local", 587)
    assert inst.started_tls
    assert inst.login_args == ("mailer@test.local", "app-password")

    body = msg.get_content()
    m = re.search(r"/app/#/reset-password\?token=([\w\-]+)", body)
    assert m, body
    ok = client.post("/api/v1/auth/reset-password", json={"token": m.group(1), "password": "emailed-password-1"})
    assert ok.status_code == 200
    login = client.post("/api/v1/auth/login", json={"email": u["email"], "password": "emailed-password-1"})
    assert login.status_code == 200


def test_forgot_password_unknown_email_sends_nothing(client, smtp):
    r = client.post("/api/v1/auth/forgot-password", json={"email": "ghost-mail@test.local"})
    assert r.status_code == 200
    assert _sent(smtp) == []


def test_smtp_failure_keeps_same_response_and_hides_token(client, make_user, smtp, caplog):
    u = make_user("mailfail")
    smtp.fail_on_send = True
    expected = client.post("/api/v1/auth/forgot-password", json={"email": "ghost-fail@test.local"}).json()
    with caplog.at_level(logging.INFO):
        r = client.post("/api/v1/auth/forgot-password", json={"email": u["email"]})
    assert r.status_code == 200
    assert r.json()["message"] == expected["message"].replace("ghost-fail@test.local", u["email"])
    assert "Could not send password reset email" in caplog.text
    assert "token=" not in caplog.text


def test_ssl_mode_uses_implicit_tls(smtp, monkeypatch):
    monkeypatch.setattr(config, "SMTP_SECURITY", "ssl")
    monkeypatch.setattr(config, "SMTP_PORT", 465)
    monkeypatch.setattr(config, "SMTP_USERNAME", "")
    mailer.send_email("a@test.local", "Hi", "body")
    inst = smtp.instances[0]
    assert inst.ssl_context is not None
    assert not inst.started_tls
    assert inst.login_args is None
    assert len(inst.sent) == 1


def test_not_configured_without_host(monkeypatch):
    monkeypatch.setattr(config, "SMTP_HOST", "")
    assert not mailer.is_configured()
