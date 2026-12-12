"""LLM adapter used by every AI-backed feature (F03, F05–F06, F11–F14, F18).

All calls go through `structured()`, which asks the model for a JSON object validated against a
Pydantic model. Two providers are supported (``DEVORDEAD_LLM_PROVIDER``):

* ``openai``    – any OpenAI-compatible endpoint speaking the Responses API (``OPENAI_BASE_URL``).
* ``anthropic`` – Claude via the Anthropic SDK.

Callers decide what to do when the model is unavailable:

* `LLMUnavailable`  – no credentials configured (local development). Callers fall back to a
  clearly labelled rule-based result (`source = "heuristic"`).
* `LLMError`        – credentials exist but the call failed or was declined. Callers must not
  invent a score; they keep the evidence and mark the result as pending (design AT07).
"""
from __future__ import annotations

import logging
import time
from typing import TypeVar

from pydantic import BaseModel

from . import config

log = logging.getLogger("devordead.llm")

T = TypeVar("T", bound=BaseModel)

_FALLBACK_BETA = "server-side-fallback-2026-07-01"


class LLMUnavailable(RuntimeError):
    """Raised when no LLM provider is configured."""


class LLMError(RuntimeError):
    """Raised when the provider call fails, is refused, or returns unusable output."""


_client = None


def is_enabled() -> bool:
    return config.LLM_ENABLED


def _model_for(effort: str) -> str:
    """Latency-sensitive calls (effort="low") use the fast model; grading uses the main model."""
    return config.LLM_FAST_MODEL if effort == "low" else config.LLM_MODEL


def _get_client():
    global _client
    if _client is None:
        if config.LLM_PROVIDER == "openai":
            import openai

            # API key is read from OPENAI_API_KEY by the SDK.
            _client = openai.OpenAI(base_url=config.OPENAI_BASE_URL, timeout=config.LLM_TIMEOUT_SEC, max_retries=2)
        else:
            import anthropic

            _client = anthropic.Anthropic(timeout=config.LLM_TIMEOUT_SEC, max_retries=2)
    return _client


def structured(
    *,
    system: str,
    prompt: str,
    schema: type[T],
    effort: str = "low",
    max_tokens: int = 4000,
) -> tuple[T, dict]:
    """Return (parsed_output, meta). `meta` records model, latency and token usage for audit."""
    if not config.LLM_ENABLED:
        raise LLMUnavailable("Chưa cấu hình nhà cung cấp LLM (OPENAI_API_KEY hoặc ANTHROPIC_API_KEY).")
    if config.LLM_PROVIDER == "openai":
        return _openai_structured(system=system, prompt=prompt, schema=schema, effort=effort, max_tokens=max_tokens)
    return _anthropic_structured(system=system, prompt=prompt, schema=schema, effort=effort, max_tokens=max_tokens)


def _meta(model: str, latency_ms: int, usage) -> dict:
    log.info("llm call provider=%s model=%s latency_ms=%d", config.LLM_PROVIDER, model, latency_ms)
    return {
        "source": "llm",
        "model": model,
        "latencyMs": latency_ms,
        "inputTokens": getattr(usage, "input_tokens", None),
        "outputTokens": getattr(usage, "output_tokens", None),
    }


def _openai_structured(*, system: str, prompt: str, schema: type[T], effort: str, max_tokens: int) -> tuple[T, dict]:
    import openai

    client = _get_client()
    model = _model_for(effort)
    t0 = time.perf_counter()
    try:
        response = client.responses.parse(
            model=model,
            instructions=system,
            input=prompt,
            text_format=schema,
            max_output_tokens=max_tokens,
        )
    except openai.AuthenticationError as exc:
        raise LLMError("Khóa API của nhà cung cấp LLM không hợp lệ.") from exc
    except openai.PermissionDeniedError as exc:
        raise LLMError("Khóa API không có quyền gọi mô hình đã cấu hình.") from exc
    except openai.NotFoundError as exc:
        raise LLMError(f"Không tìm thấy mô hình {model}.") from exc
    except openai.RateLimitError as exc:
        raise LLMError("Nhà cung cấp LLM đang giới hạn tốc độ, vui lòng thử lại sau.") from exc
    except openai.BadRequestError as exc:
        raise LLMError(f"Yêu cầu LLM không hợp lệ: {exc.message}") from exc
    except openai.APIStatusError as exc:
        raise LLMError(f"Lỗi từ nhà cung cấp LLM ({exc.status_code}).") from exc
    except openai.APIConnectionError as exc:
        raise LLMError("Không kết nối được tới nhà cung cấp LLM.") from exc
    except openai.APIError as exc:  # e.g. invalid JSON that fails schema validation
        raise LLMError(f"Phản hồi LLM không dùng được: {exc}") from exc

    latency_ms = int((time.perf_counter() - t0) * 1000)

    if getattr(response, "status", "completed") == "incomplete":
        reason = getattr(getattr(response, "incomplete_details", None), "reason", None)
        if reason == "max_output_tokens":
            raise LLMError("Phản hồi LLM bị cắt do vượt giới hạn token.")
        raise LLMError(f"Phản hồi LLM chưa hoàn tất ({reason}).")
    for item in getattr(response, "output", None) or []:
        for part in getattr(item, "content", None) or []:
            if getattr(part, "type", None) == "refusal":
                raise LLMError("Mô hình từ chối xử lý yêu cầu.")

    parsed = response.output_parsed
    if parsed is None:
        raise LLMError("Phản hồi LLM không đúng định dạng JSON yêu cầu.")
    return parsed, _meta(getattr(response, "model", None) or model, latency_ms, response.usage)


def _anthropic_structured(*, system: str, prompt: str, schema: type[T], effort: str, max_tokens: int) -> tuple[T, dict]:
    import anthropic

    client = _get_client()
    model = _model_for(effort)
    t0 = time.perf_counter()
    try:
        response = client.beta.messages.parse(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": prompt}],
            thinking={"type": "adaptive"},
            output_config={"effort": effort},
            output_format=schema,
            betas=[_FALLBACK_BETA],
            fallbacks="default",
        )
    except anthropic.AuthenticationError as exc:
        raise LLMError("Khóa API của nhà cung cấp LLM không hợp lệ.") from exc
    except anthropic.PermissionDeniedError as exc:
        raise LLMError("Khóa API không có quyền gọi mô hình đã cấu hình.") from exc
    except anthropic.NotFoundError as exc:
        raise LLMError(f"Không tìm thấy mô hình {model}.") from exc
    except anthropic.RateLimitError as exc:
        raise LLMError("Nhà cung cấp LLM đang giới hạn tốc độ, vui lòng thử lại sau.") from exc
    except anthropic.BadRequestError as exc:
        raise LLMError(f"Yêu cầu LLM không hợp lệ: {exc.message}") from exc
    except anthropic.APIStatusError as exc:
        raise LLMError(f"Lỗi từ nhà cung cấp LLM ({exc.status_code}).") from exc
    except anthropic.APIConnectionError as exc:
        raise LLMError("Không kết nối được tới nhà cung cấp LLM.") from exc

    latency_ms = int((time.perf_counter() - t0) * 1000)

    if response.stop_reason == "refusal":
        category = getattr(response.stop_details, "category", None) if response.stop_details else None
        raise LLMError(f"Mô hình từ chối xử lý yêu cầu (category={category}).")
    if response.stop_reason == "max_tokens":
        raise LLMError("Phản hồi LLM bị cắt do vượt giới hạn token.")

    parsed = response.parsed_output
    if parsed is None:
        raise LLMError("Phản hồi LLM không đúng định dạng JSON yêu cầu.")
    return parsed, _meta(response.model, latency_ms, response.usage)
