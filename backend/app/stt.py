"""Server-side speech-to-text via the Gemini API (``generateContent`` with inline audio).

The audio is forwarded to Gemini and discarded; only the returned text is used by callers.

* `STTUnavailable` – no Gemini key configured; the client falls back to browser Web Speech.
* `STTError`       – the key exists but the call failed or returned unusable output.
"""
from __future__ import annotations

import base64
import logging
import time

import httpx

from . import config

log = logging.getLogger("devordead.stt")

# Browser MediaRecorder / upload MIME types -> MIME types Gemini accepts for audio.
SUPPORTED_MIME = {
    "audio/webm": "audio/webm",
    "audio/ogg": "audio/ogg",
    "audio/wav": "audio/wav",
    "audio/x-wav": "audio/wav",
    "audio/wave": "audio/wav",
    "audio/mpeg": "audio/mp3",
    "audio/mp3": "audio/mp3",
    "audio/mp4": "audio/mp4",
    "audio/m4a": "audio/mp4",
    "audio/x-m4a": "audio/mp4",
    "audio/aac": "audio/aac",
    "audio/flac": "audio/flac",
    # Some browsers label an audio-only WebM recording as video/webm.
    "video/webm": "audio/webm",
}

LANGUAGES = {"vi-VN": "Vietnamese", "en-US": "English"}

_PROMPT = (
    "Transcribe this audio verbatim. It is a candidate answering a software-engineering interview question. "
    "Primary language: {language}. Keep English technical terms (frameworks, tools, acronyms) exactly as spoken, "
    "do not translate, summarise, correct grammar or add commentary. Use normal punctuation. "
    "If there is no intelligible speech, output nothing. Output only the transcript."
)


class STTUnavailable(RuntimeError):
    """Raised when server-side transcription is not configured."""


class STTError(RuntimeError):
    """Raised when the transcription call fails or returns unusable output."""


def is_enabled() -> bool:
    return config.STT_ENABLED and bool(config.GEMINI_API_KEY)


def normalize_mime(content_type: str | None) -> str | None:
    """'audio/webm;codecs=opus' -> 'audio/webm'; None when the type is not a supported audio format."""
    base = (content_type or "").split(";", 1)[0].strip().lower()
    return SUPPORTED_MIME.get(base)


def _post(url: str, *, headers: dict, payload: dict) -> httpx.Response:
    return httpx.post(url, headers=headers, json=payload, timeout=config.STT_TIMEOUT_SEC)


def transcribe(audio: bytes, mime_type: str, lang: str = "vi-VN") -> tuple[str, dict]:
    """Return (transcript, meta). `mime_type` must already be normalised via `normalize_mime`."""
    if not is_enabled():
        raise STTUnavailable("Chưa cấu hình chuyển giọng nói thành văn bản trên máy chủ (DEVORDEAD_GEMINI_API_KEY).")
    model = config.TRANSCRIBE_MODEL
    payload = {
        "contents": [{
            "role": "user",
            "parts": [
                {"inline_data": {"mime_type": mime_type, "data": base64.b64encode(audio).decode("ascii")}},
                {"text": _PROMPT.format(language=LANGUAGES.get(lang, "Vietnamese"))},
            ],
        }],
        "generationConfig": {"temperature": 0},
    }
    t0 = time.perf_counter()
    try:
        res = _post(
            f"{config.GEMINI_BASE_URL}/models/{model}:generateContent",
            headers={"x-goog-api-key": config.GEMINI_API_KEY},
            payload=payload,
        )
    except httpx.TimeoutException as exc:
        raise STTError("Dịch vụ chuyển giọng nói phản hồi quá lâu, vui lòng thử lại.") from exc
    except httpx.HTTPError as exc:
        raise STTError("Không kết nối được tới dịch vụ chuyển giọng nói.") from exc
    latency_ms = int((time.perf_counter() - t0) * 1000)

    if res.status_code != 200:
        log.warning("stt call failed model=%s status=%s body=%s", model, res.status_code, res.text[:300])
        if res.status_code in (401, 403):
            raise STTError("Khóa Gemini API không hợp lệ hoặc không có quyền dùng mô hình chuyển giọng nói.")
        if res.status_code == 404:
            raise STTError(f"Không tìm thấy mô hình chuyển giọng nói {model}.")
        if res.status_code == 429:
            raise STTError("Dịch vụ chuyển giọng nói đang giới hạn tốc độ, vui lòng thử lại sau.")
        if res.status_code == 400:
            raise STTError("Tệp âm thanh không hợp lệ hoặc không đọc được.")
        raise STTError(f"Lỗi từ dịch vụ chuyển giọng nói ({res.status_code}).")

    try:
        body = res.json()
    except ValueError as exc:
        raise STTError("Phản hồi từ dịch vụ chuyển giọng nói không hợp lệ.") from exc

    block = (body.get("promptFeedback") or {}).get("blockReason")
    if block:
        raise STTError(f"Dịch vụ chuyển giọng nói từ chối xử lý âm thanh ({block}).")
    candidates = body.get("candidates") or []
    if not candidates:
        # No candidate at all for silence is possible; treat as empty transcript.
        text = ""
    else:
        cand = candidates[0]
        reason = cand.get("finishReason")
        if reason in ("SAFETY", "RECITATION", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII"):
            raise STTError(f"Dịch vụ chuyển giọng nói từ chối xử lý âm thanh ({reason}).")
        if reason == "MAX_TOKENS":
            raise STTError("Đoạn ghi âm quá dài để chuyển thành văn bản.")
        parts = (cand.get("content") or {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    text = " ".join(text.split())

    usage = body.get("usageMetadata") or {}
    log.info("stt call model=%s latency_ms=%d bytes=%d chars=%d", model, latency_ms, len(audio), len(text))
    return text, {
        "source": "gemini",
        "model": body.get("modelVersion") or model,
        "latencyMs": latency_ms,
        "inputTokens": usage.get("promptTokenCount"),
        "outputTokens": usage.get("candidatesTokenCount"),
    }
