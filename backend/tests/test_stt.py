"""Server-side speech-to-text (Gemini) — the HTTP call is faked; no real audio leaves the test."""
from __future__ import annotations

import base64

import httpx
import pytest

from app import config, stt
from app.routers import speech

AUDIO = b"\x1aE\xdf\xa3" + b"\x00" * 4000  # WebM magic + padding; content is irrelevant to the fake


class FakeGemini:
    def __init__(self, status: int = 200, body: dict | None = None, exc: Exception | None = None):
        self.status, self.exc, self.calls = status, exc, []
        self.body = body if body is not None else {
            "candidates": [{"content": {"parts": [{"text": "Em sẽ dùng  Redis để cache\nkết quả."}]}, "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 265, "candidatesTokenCount": 20},
            "modelVersion": "gemini-3.5-transcribe",
        }

    def __call__(self, url, *, headers, payload):
        self.calls.append({"url": url, "headers": headers, "payload": payload})
        if self.exc:
            raise self.exc
        return httpx.Response(self.status, json=self.body, request=httpx.Request("POST", url))


@pytest.fixture
def gemini(monkeypatch):
    monkeypatch.setattr(config, "STT_ENABLED", True)
    monkeypatch.setattr(config, "GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setattr(config, "TRANSCRIBE_MODEL", "gemini-3.5-transcribe")
    speech._recent_calls.clear()
    fake = FakeGemini()
    monkeypatch.setattr(stt, "_post", fake)
    return fake


def _upload(client, headers, *, audio=AUDIO, mime="audio/webm;codecs=opus", lang="vi-VN"):
    return client.post("/api/v1/speech/transcribe", headers=headers,
                       files={"file": ("answer.webm", audio, mime)}, data={"lang": lang})


def test_disabled_by_default_reports_browser_fallback(client, make_user):
    user = make_user()
    status = client.get("/api/v1/speech/status", headers=user["headers"]).json()
    assert status["serverTranscription"] is False and status["model"] is None
    assert client.get("/health").json()["stt"] == {"enabled": False, "provider": "browser", "model": None}
    assert _upload(client, user["headers"]).status_code == 503


def test_requires_authentication(client):
    assert client.post("/api/v1/speech/transcribe", files={"file": ("a.webm", AUDIO, "audio/webm")}).status_code == 401


def test_transcribe_forwards_inline_audio_and_normalises_text(client, make_user, gemini):
    user = make_user()
    res = _upload(client, user["headers"])
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["text"] == "Em sẽ dùng Redis để cache kết quả."
    assert body["source"] == "gemini" and body["model"] == "gemini-3.5-transcribe"

    call = gemini.calls[0]
    assert call["url"].endswith("/models/gemini-3.5-transcribe:generateContent")
    assert call["headers"] == {"x-goog-api-key": "test-gemini-key"}
    parts = call["payload"]["contents"][0]["parts"]
    assert parts[0]["inline_data"]["mime_type"] == "audio/webm"  # codecs parameter stripped
    assert base64.b64decode(parts[0]["inline_data"]["data"]) == AUDIO
    assert "Vietnamese" in parts[1]["text"]

    _upload(client, user["headers"], lang="en-US")
    assert "English" in gemini.calls[1]["payload"]["contents"][0]["parts"][1]["text"]
    status = client.get("/api/v1/speech/status", headers=user["headers"]).json()
    assert status["serverTranscription"] is True and status["model"] == "gemini-3.5-transcribe"


def test_rejects_bad_input_without_calling_gemini(client, make_user, gemini, monkeypatch):
    user = make_user()
    assert _upload(client, user["headers"], mime="text/plain").status_code == 415
    assert _upload(client, user["headers"], lang="fr-FR").status_code == 422
    monkeypatch.setattr(config, "STT_MAX_BYTES", 1000)
    assert _upload(client, user["headers"]).status_code == 413
    monkeypatch.setattr(config, "STT_MAX_BYTES", 10 * 1024 * 1024)
    empty = _upload(client, user["headers"], audio=b"\x1aE\xdf\xa3")
    assert empty.status_code == 200 and empty.json()["text"] == ""
    assert gemini.calls == []


@pytest.mark.parametrize(
    ("fake", "fragment"),
    [
        (FakeGemini(status=403, body={"error": {"message": "denied"}}), "Khóa Gemini"),
        (FakeGemini(status=404, body={"error": {"message": "nope"}}), "Không tìm thấy mô hình"),
        (FakeGemini(status=429, body={"error": {"message": "slow"}}), "giới hạn tốc độ"),
        (FakeGemini(body={"promptFeedback": {"blockReason": "SAFETY"}}), "từ chối"),
        (FakeGemini(body={"candidates": [{"finishReason": "MAX_TOKENS", "content": {"parts": []}}]}), "quá dài"),
        (FakeGemini(exc=httpx.ConnectError("boom")), "Không kết nối"),
        (FakeGemini(exc=httpx.ReadTimeout("slow")), "quá lâu"),
    ],
)
def test_upstream_failures_become_502(client, make_user, gemini, monkeypatch, fake, fragment):
    monkeypatch.setattr(stt, "_post", fake)
    res = _upload(client, make_user()["headers"])
    assert res.status_code == 502
    assert fragment in res.json()["detail"]


def test_silence_returns_empty_text(client, make_user, gemini, monkeypatch):
    monkeypatch.setattr(stt, "_post", FakeGemini(body={"candidates": [{"content": {"parts": []}, "finishReason": "STOP"}]}))
    res = _upload(client, make_user()["headers"])
    assert res.status_code == 200 and res.json()["text"] == ""


def test_per_user_rate_limit(client, make_user, gemini, monkeypatch):
    monkeypatch.setattr(config, "STT_RATE_PER_MINUTE", 2)
    user, other = make_user(), make_user()
    assert _upload(client, user["headers"]).status_code == 200
    assert _upload(client, user["headers"]).status_code == 200
    assert _upload(client, user["headers"]).status_code == 429
    assert _upload(client, other["headers"]).status_code == 200
