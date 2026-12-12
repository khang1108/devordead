from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import asyncio
import logging
import os

from . import config, llm, sandbox, stt
from .config import CORS_ORIGINS
from .database import init_db
from .routers import admin, assessment, auth, coding, exam, interview, knowledge, profile, speech

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("devordead")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if config.JWT_SECRET == config.DEV_JWT_SECRET:
        log.warning("DEVORDEAD_JWT_SECRET is the development default; set a strong secret before deployment.")
    sweeper = None
    if os.getenv("DEVORDEAD_DISABLE_SWEEPER") != "1":
        sweeper = asyncio.create_task(interview.sweeper_loop())
    yield
    if sweeper:
        sweeper.cancel()


app = FastAPI(
    title="DevOrDead API",
    version="1.0.0",
    description="Backend FastAPI cho nền tảng luyện tập và mô phỏng phỏng vấn IT DevOrDead (UC01–UC18, BR1–BR4, NFR01–NFR10).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Health"])
def health():
    docker_ok, docker_info = sandbox.docker_available()
    return {
        "status": "ok",
        "service": "devordead-backend",
        "llm": {
            "enabled": llm.is_enabled(),
            "provider": config.LLM_PROVIDER if llm.is_enabled() else None,
            "model": config.LLM_MODEL if llm.is_enabled() else None,
            "fastModel": config.LLM_FAST_MODEL if llm.is_enabled() else None,
        },
        "stt": {
            "enabled": stt.is_enabled(),
            "provider": "gemini" if stt.is_enabled() else "browser",
            "model": config.TRANSCRIBE_MODEL if stt.is_enabled() else None,
        },
        "sandbox": {
            "docker": docker_ok,
            "detail": docker_info,
            "images": sandbox.images_status() if docker_ok else {},
        },
    }


API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(profile.router, prefix=API_PREFIX)
app.include_router(knowledge.router, prefix=API_PREFIX)
app.include_router(coding.router, prefix=API_PREFIX)
app.include_router(exam.router, prefix=API_PREFIX)
app.include_router(interview.router, prefix=API_PREFIX)
app.include_router(assessment.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)
app.include_router(speech.router, prefix=API_PREFIX)
app.include_router(interview.ws_router)
