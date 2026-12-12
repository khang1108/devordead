from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Minimal .env loader (KEY=VALUE per line); real environment variables take precedence."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(BASE_DIR / ".env")


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


HOST = os.getenv("DEVORDEAD_HOST", "127.0.0.1")
PORT = int(os.getenv("DEVORDEAD_PORT", "8000"))
DEV_JWT_SECRET = "devordead-local-dev-secret-change-in-production"
JWT_SECRET = os.getenv("DEVORDEAD_JWT_SECRET", DEV_JWT_SECRET)
JWT_EXPIRE_SECONDS = int(os.getenv("DEVORDEAD_JWT_EXPIRE_SECONDS", str(60 * 60 * 24 * 7)))

_raw_db = os.getenv("DEVORDEAD_DB_PATH", str(BASE_DIR / "data" / "devordead.db"))
DB_PATH = Path(_raw_db) if Path(_raw_db).is_absolute() else (BASE_DIR / _raw_db).resolve()

_raw_origins = os.getenv(
    "DEVORDEAD_CORS_ORIGINS",
    "http://localhost:5173,http://localhost:5174,http://127.0.0.1:5173,http://127.0.0.1:5174",
)
CORS_ORIGINS = [o.strip() for o in _raw_origins.split(",") if o.strip()]

# Public URL of the frontend app, used for OAuth redirects and password reset links.
FRONTEND_URL = os.getenv("DEVORDEAD_FRONTEND_URL", "http://localhost:5173").rstrip("/")
# Public URL of this backend, used to build OAuth callback URLs.
BACKEND_URL = os.getenv("DEVORDEAD_BACKEND_URL", "http://localhost:5173").rstrip("/")

# Seeded administrator (UC17/UC18). Created on startup only when both values are set.
ADMIN_EMAIL = os.getenv("DEVORDEAD_ADMIN_EMAIL", "").strip().lower()
ADMIN_PASSWORD = os.getenv("DEVORDEAD_ADMIN_PASSWORD", "")

# Encryption at rest for CV/JD context (proposal 2.3). Derived from JWT secret when unset.
DATA_KEY = os.getenv("DEVORDEAD_DATA_KEY", "")

# --- LLM ------------------------------------------------------------------------------------
# Provider "openai": any OpenAI-compatible endpoint speaking the Responses API
#   (OPENAI_BASE_URL + OPENAI_API_KEY). Provider "anthropic": Claude via the Anthropic SDK
#   (ANTHROPIC_API_KEY / ANTHROPIC_AUTH_TOKEN / `ant auth login`).
LLM_PROVIDER = os.getenv("DEVORDEAD_LLM_PROVIDER", "openai" if os.getenv("OPENAI_API_KEY") else "anthropic").strip().lower()
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "").strip() or None
if LLM_PROVIDER == "openai":
    _llm_credentials = bool(os.getenv("OPENAI_API_KEY"))
    _default_model, _default_fast = "gpt-6.2-astra", "gpt-6-luna"
else:
    _llm_credentials = bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN") or os.getenv("ANTHROPIC_PROFILE"))
    _default_model = _default_fast = "claude-opus-5-5"
LLM_ENABLED = _bool("DEVORDEAD_LLM_ENABLED", _llm_credentials)
# Main model: report grading, CV/JD analysis. Fast model: live interviewer turns and voice grading (NFR01).
LLM_MODEL = os.getenv("DEVORDEAD_LLM_MODEL", _default_model)
LLM_FAST_MODEL = os.getenv("DEVORDEAD_LLM_FAST_MODEL", _default_fast)
LLM_TIMEOUT_SEC = float(os.getenv("DEVORDEAD_LLM_TIMEOUT_SEC", "60"))

# --- Speech-to-text (UC05, UC11, UC12) ---------------------------------------------------------
# Server-side transcription via the Gemini API. Without a key the browser falls back to Web Speech.
GEMINI_API_KEY = (os.getenv("DEVORDEAD_GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY") or "").strip()
GEMINI_BASE_URL = (os.getenv("DEVORDEAD_GEMINI_BASE_URL") or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
STT_ENABLED = _bool("DEVORDEAD_STT_ENABLED", bool(GEMINI_API_KEY))
TRANSCRIBE_MODEL = (os.getenv("DEVORDEAD_TRANSCRIBE_MODEL") or "gemini-3.5-transcribe").strip()
STT_TIMEOUT_SEC = float(os.getenv("DEVORDEAD_STT_TIMEOUT_SEC") or "60")
# Gemini accepts inline requests up to 20 MB; base64 adds ~33 %, so cap raw audio at 10 MB.
STT_MAX_BYTES = int(os.getenv("DEVORDEAD_STT_MAX_BYTES") or str(10 * 1024 * 1024))
STT_RATE_PER_MINUTE = int(os.getenv("DEVORDEAD_STT_RATE_PER_MINUTE") or "20")

# --- Docker sandbox (BR3 / NFR02) -------------------------------------------------------------
DOCKER_BIN = os.getenv("DEVORDEAD_DOCKER_BIN", "docker")
SANDBOX_IMAGES = {
    "python": os.getenv("DEVORDEAD_SANDBOX_IMAGE_PYTHON", "devordead-sbx-python:1"),
    "javascript": os.getenv("DEVORDEAD_SANDBOX_IMAGE_JAVASCRIPT", "devordead-sbx-node:1"),
    "cpp": os.getenv("DEVORDEAD_SANDBOX_IMAGE_CPP", "devordead-sbx-cpp:1"),
    "java": os.getenv("DEVORDEAD_SANDBOX_IMAGE_JAVA", "devordead-sbx-java:1"),
}
SANDBOX_CPUS = os.getenv("DEVORDEAD_SANDBOX_CPUS", "1")
SANDBOX_MEMORY = os.getenv("DEVORDEAD_SANDBOX_MEMORY", "256m")
SANDBOX_TMPFS_SIZE = os.getenv("DEVORDEAD_SANDBOX_TMPFS", "50m")
SANDBOX_PIDS = int(os.getenv("DEVORDEAD_SANDBOX_PIDS", "64"))
SANDBOX_TIMEOUT_PER_CASE_SEC = float(os.getenv("DEVORDEAD_SANDBOX_TIMEOUT_PER_CASE", "3"))
SANDBOX_COMPILE_TIMEOUT_SEC = float(os.getenv("DEVORDEAD_SANDBOX_COMPILE_TIMEOUT", "20"))
SANDBOX_MAX_OUTPUT_BYTES = int(os.getenv("DEVORDEAD_SANDBOX_MAX_OUTPUT", str(64 * 1024)))
SANDBOX_MAX_CODE_BYTES = int(os.getenv("DEVORDEAD_SANDBOX_MAX_CODE", str(64 * 1024)))

# --- OAuth2 (UC01) ----------------------------------------------------------------------------
OAUTH = {
    "google": {
        "client_id": os.getenv("DEVORDEAD_GOOGLE_CLIENT_ID", ""),
        "client_secret": os.getenv("DEVORDEAD_GOOGLE_CLIENT_SECRET", ""),
        "authorize_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "token_url": "https://oauth2.googleapis.com/token",
        "userinfo_url": "https://openidconnect.googleapis.com/v1/userinfo",
        "scope": "openid email profile",
    },
    "github": {
        "client_id": os.getenv("DEVORDEAD_GITHUB_CLIENT_ID", ""),
        "client_secret": os.getenv("DEVORDEAD_GITHUB_CLIENT_SECRET", ""),
        "authorize_url": "https://github.com/login/oauth/authorize",
        "token_url": "https://github.com/login/oauth/access_token",
        "userinfo_url": "https://api.github.com/user",
        "emails_url": "https://api.github.com/user/emails",
        "scope": "read:user user:email",
    },
}

# Interview hard-stop grace window: requests arriving this many seconds after the deadline are
# still accepted for finalization (network latency), but no new code/turns are accepted.
INTERVIEW_GRACE_SEC = int(os.getenv("DEVORDEAD_INTERVIEW_GRACE_SEC", "10"))

# Password reset tokens: the link is emailed over SMTP when DEVORDEAD_SMTP_HOST is set; otherwise
# it is written to the server log (development). Never returned in the HTTP response.
RESET_TOKEN_TTL_SEC = int(os.getenv("DEVORDEAD_RESET_TOKEN_TTL", str(30 * 60)))

# SMTP (UC01 password reset email). Empty host = no mail transport.
SMTP_HOST = os.getenv("DEVORDEAD_SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("DEVORDEAD_SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("DEVORDEAD_SMTP_USERNAME", "").strip()
SMTP_PASSWORD = os.getenv("DEVORDEAD_SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("DEVORDEAD_SMTP_FROM", "").strip()
# starttls (port 587), ssl (port 465) or none (local test relay only)
SMTP_SECURITY = os.getenv("DEVORDEAD_SMTP_SECURITY", "starttls").strip().lower()
if SMTP_SECURITY not in ("starttls", "ssl", "none"):
    raise RuntimeError("DEVORDEAD_SMTP_SECURITY must be one of: starttls, ssl, none")
SMTP_TIMEOUT_SEC = float(os.getenv("DEVORDEAD_SMTP_TIMEOUT", "10"))
