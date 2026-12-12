"""LLM adapter: định dạng có cấu trúc, xử lý từ chối/lỗi, không bịa điểm khi lỗi."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from app import ai, config, llm


class FakeMessages:
    def __init__(self, response=None, exc=None):
        self.response, self.exc, self.calls = response, exc, []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        if self.exc:
            raise self.exc
        return self.response


@pytest.fixture
def fake_llm(monkeypatch):
    def install(response=None, exc=None):
        msgs = FakeMessages(response, exc)
        monkeypatch.setattr(config, "LLM_ENABLED", True)
        monkeypatch.setattr(llm, "_client", SimpleNamespace(beta=SimpleNamespace(messages=msgs)))
        return msgs

    return install


def _resp(parsed, stop="end_turn"):
    return SimpleNamespace(parsed_output=parsed, stop_reason=stop, stop_details=None, model="claude-opus-5-5",
                           usage=SimpleNamespace(input_tokens=10, output_tokens=5))


def test_disabled_provider_raises_unavailable_and_ai_falls_back_with_label(monkeypatch):
    monkeypatch.setattr(config, "LLM_ENABLED", False)
    with pytest.raises(llm.LLMUnavailable):
        llm.structured(system="s", prompt="p", schema=ai.VoiceFeedback)
    fb, meta = ai.evaluate_voice("Indexing", "Q?", "B-Tree index O(log n)", "text")
    assert meta["source"] == "heuristic" and 0 <= fb["score"] <= 10


def test_structured_call_uses_schema_adaptive_thinking_and_fallbacks(fake_llm):
    parsed = ai.VoiceFeedback(score=12.5, correct=["a"], missing=["b"], wrong=[], follow_up="Vì sao?")
    msgs = fake_llm(_resp(parsed))
    fb, meta = ai.evaluate_voice("Indexing", "Q?", "answer", "speech")
    call = msgs.calls[0]
    assert call["output_format"] is ai.VoiceFeedback
    assert call["thinking"] == {"type": "adaptive"}
    assert call["fallbacks"] == "default" and "server-side-fallback-2026-07-01" in call["betas"]
    assert "temperature" not in call
    assert fb["score"] == 10.0  # clamped to rubric range
    assert meta["source"] == "llm" and meta["model"] == "claude-opus-5-5"


def test_refusal_and_truncation_become_llm_errors(fake_llm):
    fake_llm(_resp(None, stop="refusal"))
    with pytest.raises(llm.LLMError):
        ai.evaluate_voice("T", "Q", "A", "text")
    fake_llm(_resp(None, stop="max_tokens"))
    with pytest.raises(llm.LLMError):
        ai.evaluate_voice("T", "Q", "A", "text")


def test_api_errors_are_wrapped(fake_llm):
    import anthropic
    import httpx

    req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    fake_llm(exc=anthropic.APIConnectionError(request=req))
    with pytest.raises(llm.LLMError):
        ai.analyze_context("cv", "jd", "Backend", "Fresher")


def test_voice_endpoint_returns_502_instead_of_inventing_a_score(client, make_user, fake_llm):
    import anthropic
    import httpx

    fake_llm(exc=anthropic.APIConnectionError(request=httpx.Request("POST", "https://x")))
    u = make_user()
    q = client.get("/api/v1/knowledge/topics/indexing/voice-session", headers=u["headers"]).json()["questions"][0]
    r = client.post("/api/v1/knowledge/voice/evaluate", json={"topicId": "indexing", "question": q, "transcript": "abc def"}, headers=u["headers"])
    assert r.status_code == 502
    assert client.get("/api/v1/knowledge/voice/attempts", headers=u["headers"]).json() == []


def test_interviewer_star_coverage_is_cumulative(fake_llm):
    parsed = ai.InterviewerTurn(reply="Tell me more.", advance_stage=True, star_situation=False, star_task=False, star_action=True, star_result=False)
    fake_llm(_resp(parsed))
    out, _ = ai.interviewer_turn(mode="hr", difficulty="medium", plan=["a", "b"], stage_index=0, turns=[{"who": "you", "text": "x"}],
                                 context="", problem=None, code=None, fallback_prompts=["p0", "p1"], star={"S": True})
    assert out["star"] == {"S": True, "T": False, "A": True, "R": False}
    assert out["stage"] == 1


# ---- OpenAI-compatible provider (Responses API) ------------------------------------------------

class FakeResponses:
    def __init__(self, response=None, exc=None):
        self.response, self.exc, self.calls = response, exc, []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        if self.exc:
            raise self.exc
        return self.response


@pytest.fixture
def fake_openai(monkeypatch):
    def install(response=None, exc=None):
        resp = FakeResponses(response, exc)
        monkeypatch.setattr(config, "LLM_ENABLED", True)
        monkeypatch.setattr(config, "LLM_PROVIDER", "openai")
        monkeypatch.setattr(config, "LLM_MODEL", "main-model")
        monkeypatch.setattr(config, "LLM_FAST_MODEL", "fast-model")
        monkeypatch.setattr(llm, "_client", SimpleNamespace(responses=resp))
        return resp

    return install


def _oresp(parsed, status="completed", reason=None, output=None, model=None):
    return SimpleNamespace(
        output_parsed=parsed, status=status, output=output or [],
        incomplete_details=SimpleNamespace(reason=reason) if reason else None,
        model=model, usage=SimpleNamespace(input_tokens=11, output_tokens=7),
    )


def test_openai_provider_uses_responses_parse_and_model_tiers(fake_openai):
    parsed = ai.VoiceFeedback(score=-3, correct=["a"], missing=[], wrong=[], follow_up="Vì sao?")
    resp = fake_openai(_oresp(parsed, model="fast-model"))
    fb, meta = ai.evaluate_voice("Indexing", "Q?", "answer", "text")
    call = resp.calls[0]
    assert call["text_format"] is ai.VoiceFeedback
    assert call["model"] == "fast-model"  # voice grading is latency-sensitive
    assert "instructions" in call and "input" in call
    assert fb["score"] == 0.0 and meta == {**meta, "source": "llm", "model": "fast-model", "inputTokens": 11}

    resp.calls.clear()
    llm.structured(system="s", prompt="p", schema=ai.VoiceFeedback, effort="medium")
    assert resp.calls[0]["model"] == "main-model"  # grading uses the main model


def test_openai_incomplete_refusal_and_errors_become_llm_errors(fake_openai):
    import httpx
    import openai

    fake_openai(_oresp(None, status="incomplete", reason="max_output_tokens"))
    with pytest.raises(llm.LLMError, match="token"):
        llm.structured(system="s", prompt="p", schema=ai.VoiceFeedback)

    refusal = [SimpleNamespace(content=[SimpleNamespace(type="refusal", refusal="no")])]
    fake_openai(_oresp(None, output=refusal))
    with pytest.raises(llm.LLMError, match="từ chối"):
        llm.structured(system="s", prompt="p", schema=ai.VoiceFeedback)

    fake_openai(_oresp(None))
    with pytest.raises(llm.LLMError, match="JSON"):
        llm.structured(system="s", prompt="p", schema=ai.VoiceFeedback)

    req = httpx.Request("POST", "https://example.invalid/v1/responses")
    fake_openai(exc=openai.AuthenticationError("bad key", response=httpx.Response(401, request=req), body=None))
    with pytest.raises(llm.LLMError, match="không hợp lệ"):
        llm.structured(system="s", prompt="p", schema=ai.VoiceFeedback)

    fake_openai(exc=openai.APIConnectionError(request=req))
    with pytest.raises(llm.LLMError, match="kết nối"):
        llm.structured(system="s", prompt="p", schema=ai.VoiceFeedback)
