"""Speech-to-text endpoint shared by voice practice (UC05) and interviews (UC11, UC12).

The uploaded audio is held in memory only for the duration of the request and is never stored.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from .. import config, stt
from ..security import get_active_user

router = APIRouter(prefix="/speech", tags=["Speech-to-text"])

_rate_lock = threading.Lock()
_recent_calls: dict[str, deque[float]] = defaultdict(deque)


def _check_rate(user_id: str) -> None:
    now = time.monotonic()
    with _rate_lock:
        calls = _recent_calls[user_id]
        while calls and now - calls[0] > 60:
            calls.popleft()
        if len(calls) >= config.STT_RATE_PER_MINUTE:
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Bạn gửi ghi âm quá nhanh, vui lòng thử lại sau ít phút.")
        calls.append(now)


@router.get("/status")
def speech_status(_user: dict = Depends(get_active_user)):
    enabled = stt.is_enabled()
    return {
        "serverTranscription": enabled,
        "model": config.TRANSCRIBE_MODEL if enabled else None,
        "maxBytes": config.STT_MAX_BYTES,
        "languages": list(stt.LANGUAGES),
    }


@router.post("/transcribe")
async def transcribe_audio(
    file: UploadFile = File(...),
    lang: str = Form("vi-VN"),
    user: dict = Depends(get_active_user),
):
    if not stt.is_enabled():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Máy chủ chưa bật chuyển giọng nói thành văn bản.")
    if lang not in stt.LANGUAGES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Ngôn ngữ không hỗ trợ: {lang}.")
    mime = stt.normalize_mime(file.content_type)
    if mime is None:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Định dạng âm thanh không được hỗ trợ.")

    audio = await file.read(config.STT_MAX_BYTES + 1)
    await file.close()
    if len(audio) > config.STT_MAX_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Đoạn ghi âm quá lớn, hãy chia thành các câu trả lời ngắn hơn.")
    if len(audio) < 512:
        # A few hundred bytes is only a container header: nothing was recorded.
        return {"text": "", "source": "gemini", "model": config.TRANSCRIBE_MODEL, "latencyMs": 0}

    _check_rate(user["id"])
    try:
        text, meta = await run_in_threadpool(stt.transcribe, audio, mime, lang)
    except stt.STTUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    except stt.STTError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc
    return {"text": text, "source": meta["source"], "model": meta["model"], "latencyMs": meta["latencyMs"]}
