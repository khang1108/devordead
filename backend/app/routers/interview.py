"""AI mock interview sessions (UC10–UC13, BR1, BR2).

The server is the source of truth for a session:
  * the deadline is fixed at creation (`started_at + duration`) and never extended by reconnects;
  * turns, code snapshots and sandbox runs are only accepted before the deadline;
  * finalization is idempotent and safe under concurrent callers (timer, client, sweeper);
  * code correctness is re-computed by the sandbox on the server's final snapshot (client-reported
    test results are ignored) and scored independently from spoken reasoning (BR2).
"""
from __future__ import annotations

import asyncio
import json
import logging
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from pydantic import BaseModel, Field

from .. import ai, llm
from ..config import INTERVIEW_GRACE_SEC
from ..database import get_db
from ..sandbox import SUPPORTED_LANGUAGES, SandboxUnavailable, TEST_SUITES, run_suite
from ..security import decode_access_token, get_active_user
from .profile import load_user_context

log = logging.getLogger("devordead.interview")

router = APIRouter(prefix="/interviews", tags=["AI Mock Interview (UC10–UC13, BR1, BR2)"])
ws_router = APIRouter(tags=["AI Mock Interview WebSocket"])

HR_PLAN = ["Introduction", "Project experience", "Behavioral (STAR)", "Situational", "Culture fit"]
TECH_PLAN = [
    "Giới thiệu & dự án",
    "Kiến thức chuyên môn",
    "Phân tích hệ thống",
    "Live coding trong Sandbox",
    "Độ phức tạp & edge case",
]

HR_PROMPTS = [
    "Hi, thanks for joining today. Could you briefly introduce yourself and the role you are targeting?",
    "Could you walk me through a challenging engineering project you owned recently, including your specific responsibility?",
    "Tell me about a time you disagreed with a teammate on a technical decision. What action did you take, and what was the measurable result?",
    "How do you handle tight deadlines when requirements change halfway through a sprint?",
    "Why are you interested in this role, and what kind of engineering culture helps you do your best work?",
]

TECH_PROMPTS = [
    "Chào bạn. Hãy giới thiệu ngắn gọn về dự án kỹ thuật gần nhất mà bạn tự hào nhất và vai trò của bạn trong dự án.",
    "Trong thiết kế REST API, idempotency có ý nghĩa gì và bạn đảm bảo an toàn khi client retry request thanh toán ra sao?",
    "Khi bảng PostgreSQL tăng lên 10 triệu dòng và truy vấn lọc theo 2 cột bị chậm, bạn dùng EXPLAIN ANALYZE và composite index như thế nào?",
    "Mình chuyển sang phần Live Coding ở cửa sổ bên phải. Hãy vừa viết mã vừa trình bày hướng giải và cấu trúc dữ liệu bạn chọn.",
    "Hãy phân tích độ phức tạp thời gian, bộ nhớ phụ và nêu ít nhất 2 trường hợp biên cần xử lý cho lời giải vừa rồi.",
]

PROBLEM_BY_DIFFICULTY = {"easy": ["001", "002"], "medium": ["003", "004", "005"], "hard": ["006"]}

HINTS: dict[str, list[str]] = {
    "001": [
        "Gợi ý 1: Thay vì hai vòng lặp O(n²), dùng bảng băm lưu phần tử đã duyệt để tra cứu O(1).",
        "Gợi ý 2: Tra cứu phần bù trước khi chèn phần tử hiện tại để không dùng trùng một chỉ số (vd. [3,3], target 6).",
        "Gợi ý 3: Nêu rõ độ phức tạp O(n) thời gian, O(n) bộ nhớ phụ và trường hợp số âm.",
    ],
    "002": [
        "Gợi ý 1: Dùng stack để lưu các ngoặc mở chưa được đóng.",
        "Gợi ý 2: Gặp ngoặc đóng thì đỉnh stack phải là ngoặc mở tương ứng; cuối cùng stack phải rỗng.",
    ],
    "003": [
        "Gợi ý 1: Duy trì cửa sổ trượt [left, right] không có ký tự lặp.",
        "Gợi ý 2: Lưu vị trí xuất hiện gần nhất của mỗi ký tự để nhảy left trong O(1).",
    ],
    "004": [
        "Gợi ý 1: Sắp xếp các khoảng theo điểm bắt đầu.",
        "Gợi ý 2: So sánh start của khoảng hiện tại với end của khoảng cuối trong kết quả để gộp.",
    ],
    "005": [
        "Gợi ý 1: Đếm tần suất bằng bảng băm.",
        "Gợi ý 2: Dùng min-heap kích thước k hoặc bucket sort theo tần suất để đạt dưới O(n log n).",
    ],
    "006": [
        "Gợi ý 1: Lưu số token hiện có và thời điểm refill gần nhất.",
        "Gợi ý 2: Trước mỗi request, cộng token = min(capacity, tokens + (t - last) * rate).",
    ],
}
GENERIC_HINTS = ["Gợi ý: Hãy nói rõ hướng tiếp cận, cấu trúc dữ liệu và độ phức tạp trước khi cài đặt."]


class CreateSessionPayload(BaseModel):
    mode: str
    duration: int = 30
    difficulty: str = "medium"
    useCv: bool = True


class SendTurnPayload(BaseModel):
    text: str = Field(max_length=6000)
    inputSource: str | None = None


class CodeSnapshotPayload(BaseModel):
    code: str = Field(max_length=64 * 1024)
    language: str


class SessionRunPayload(CodeSnapshotPayload):
    mode: str = "run"


class FinalizePayload(BaseModel):
    reason: str = "early-end"
    code: str | None = Field(default=None, max_length=64 * 1024)
    language: str | None = None


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts)


def _deadline(row: Any) -> datetime:
    if row["deadline_at"]:
        return _parse(row["deadline_at"])
    return _parse(row["started_at"]) + timedelta(minutes=int(row["duration"]))


def _hm() -> str:
    return datetime.now().astimezone().strftime("%H:%M")


def _problem_brief(problem_id: str | None) -> str | None:
    if not problem_id:
        return None
    with get_db() as conn:
        row = conn.execute("SELECT title, description, constraints_json FROM problems WHERE id = ?", (problem_id,)).fetchone()
    if not row:
        return None
    return f"{row['title']}: {row['description']} Ràng buộc: {'; '.join(json.loads(row['constraints_json'] or '[]'))}"


def _load_owned(conn: Any, session_id: str, user: dict) -> Any:
    row = conn.execute("SELECT * FROM interview_sessions WHERE id = ? AND user_id = ?", (session_id, user["id"])).fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy phiên phỏng vấn.")
    return row


def _require_open(row: Any, *, grace: int = 0) -> None:
    if row["status"] != "active":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Phiên phỏng vấn đã kết thúc; mọi thay đổi sau thời điểm chốt không được ghi nhận (BR1).")
    if _now() > _deadline(row) + timedelta(seconds=grace):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Đã hết thời lượng phỏng vấn (hard-stop BR1).")


def _session_payload(row: Any) -> dict[str, Any]:
    deadline = _deadline(row)
    return {
        "sessionId": row["id"],
        "mode": row["mode"],
        "duration": int(row["duration"]),
        "difficulty": row["difficulty"],
        "useCv": bool(row["use_cv"]),
        "plan": json.loads(row["plan_json"]),
        "problemId": row["problem_id"],
        "startedAt": row["started_at"],
        "deadlineAt": deadline.isoformat(),
        "serverTime": _now().isoformat(),
        "remainingSec": max(0, int((deadline - _now()).total_seconds())),
        "status": row["status"],
        "stageIndex": int(row["stage_index"]),
        "turns": json.loads(row["turns_json"]),
        "initialTurns": json.loads(row["turns_json"])[:1],
        "code": row["code"],
        "language": row["language"],
        "reportId": row["report_id"],
        "starCovered": json.loads(row["star_json"] or "{}") if row["mode"] == "hr" else None,
    }


@router.post("/sessions")
def create_session(payload: CreateSessionPayload, user: dict = Depends(get_active_user)):
    mode = "hr" if payload.mode == "hr" else "technical"
    if payload.duration not in (15, 30, 45):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Thời lượng phải là 15, 30 hoặc 45 phút (UC10).")
    difficulty = payload.difficulty if payload.difficulty in PROBLEM_BY_DIFFICULTY else "medium"
    plan = HR_PLAN if mode == "hr" else TECH_PLAN
    session_id = f"ses-{uuid.uuid4().hex[:12]}"
    started = _now()
    deadline = started + timedelta(minutes=payload.duration)
    initial_turns = [{"id": f"t-{uuid.uuid4().hex[:8]}", "who": "ai", "text": (HR_PROMPTS if mode == "hr" else TECH_PROMPTS)[0], "timestamp": _hm()}]

    problem_id = None
    with get_db() as conn:
        active = conn.execute(
            "SELECT id, started_at, duration, deadline_at FROM interview_sessions WHERE user_id = ? AND status = 'active'", (user["id"],)
        ).fetchall()
        for a in active:
            if _now() <= _deadline(a):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Bạn đang có một phiên phỏng vấn chưa kết thúc ({a['id']}). Hãy kết thúc phiên đó trước.",
                )
        if mode == "technical":
            solved = {r["problem_id"] for r in conn.execute(
                "SELECT DISTINCT problem_id FROM submissions WHERE user_id = ? AND verdict = 'Accepted'", (user["id"],)
            ).fetchall()}
            candidates = [p for p in PROBLEM_BY_DIFFICULTY[difficulty] if p in TEST_SUITES]
            problem_id = next((p for p in candidates if p not in solved), candidates[0])
        conn.execute(
            """
            INSERT INTO interview_sessions
            (id, user_id, mode, duration, difficulty, use_cv, plan_json, problem_id, turns_json, stage_index, hints_used,
             star_json, started_at, deadline_at, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, '{}', ?, ?, 'active')
            """,
            (session_id, user["id"], mode, payload.duration, difficulty, 1 if payload.useCv else 0,
             json.dumps(plan, ensure_ascii=False), problem_id, json.dumps(initial_turns, ensure_ascii=False),
             started.isoformat(), deadline.isoformat()),
        )
        row = conn.execute("SELECT * FROM interview_sessions WHERE id = ?", (session_id,)).fetchone()
    return _session_payload(row)


@router.get("/sessions/{session_id}")
def get_session(session_id: str, user: dict = Depends(get_active_user)):
    """Reconnect support (AT04): returns the server's authoritative state and deadline."""
    with get_db() as conn:
        row = _load_owned(conn, session_id, user)
    if row["status"] == "active" and _now() > _deadline(row) + timedelta(seconds=INTERVIEW_GRACE_SEC):
        finalize_core(session_id, user["id"], reason="hard-stop", background=True)
        with get_db() as conn:
            row = _load_owned(conn, session_id, user)
    return _session_payload(row)


@router.post("/sessions/{session_id}/turns")
def send_turn(session_id: str, payload: SendTurnPayload, user: dict = Depends(get_active_user)):
    t0 = time.perf_counter()
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nội dung trả lời không được để trống.")
    with get_db() as conn:
        row = _load_owned(conn, session_id, user)
        _require_open(row)

    mode = row["mode"]
    turns: list[dict[str, Any]] = json.loads(row["turns_json"])
    user_turn = {
        "id": f"t-{uuid.uuid4().hex[:8]}", "who": "you", "text": text, "timestamp": _hm(),
        "source": "speech" if payload.inputSource == "speech" else "text",
    }
    turns.append(user_turn)
    star = json.loads(row["star_json"] or "{}")
    context = load_user_context(user["id"]) if row["use_cv"] else ""
    try:
        result, meta = ai.interviewer_turn(
            mode=mode,
            difficulty=row["difficulty"],
            plan=json.loads(row["plan_json"]),
            stage_index=int(row["stage_index"]),
            turns=turns,
            context=context,
            problem=_problem_brief(row["problem_id"]),
            code=row["code"],
            fallback_prompts=HR_PROMPTS if mode == "hr" else TECH_PROMPTS,
            star=star,
        )
    except llm.LLMError as exc:
        # Keep the candidate's answer even when the interviewer cannot respond (no hard-stop, AT07/AT08).
        with get_db() as conn:
            conn.execute("UPDATE interview_sessions SET turns_json = ? WHERE id = ? AND status = 'active'",
                         (json.dumps(turns, ensure_ascii=False), session_id))
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"AI phỏng vấn tạm thời không phản hồi: {exc}. Câu trả lời của bạn đã được lưu.") from exc

    ai_turn = {"id": f"t-{uuid.uuid4().hex[:8]}", "who": "ai", "text": result["reply"], "timestamp": _hm()}
    turns.append(ai_turn)
    with get_db() as conn:
        cur = conn.execute(
            "UPDATE interview_sessions SET turns_json = ?, stage_index = ?, star_json = ? WHERE id = ? AND status = 'active'",
            (json.dumps(turns, ensure_ascii=False), result["stage"], json.dumps(result["star"]), session_id),
        )
        if cur.rowcount != 1:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Phiên đã được chốt trong lúc xử lý câu trả lời.")

    return {
        "turn": user_turn,
        "reply": ai_turn,
        "stageIndex": result["stage"],
        "latencyMs": int((time.perf_counter() - t0) * 1000),
        "aiSource": meta.get("source"),
        "starCovered": result["star"] if mode == "hr" else None,
    }


@router.post("/sessions/{session_id}/hint")
def request_hint(session_id: str, user: dict = Depends(get_active_user)):
    with get_db() as conn:
        row = _load_owned(conn, session_id, user)
        _require_open(row)
        hints = HINTS.get(row["problem_id"] or "", GENERIC_HINTS)
        used = int(row["hints_used"])
        hint_turn = {"id": f"h-{uuid.uuid4().hex[:8]}", "who": "hint", "text": hints[min(used, len(hints) - 1)], "timestamp": _hm()}
        turns = json.loads(row["turns_json"])
        turns.append(hint_turn)
        conn.execute(
            "UPDATE interview_sessions SET turns_json = ?, hints_used = ? WHERE id = ?",
            (json.dumps(turns, ensure_ascii=False), used + 1, session_id),
        )
    return {"hint": hint_turn, "hintsUsed": used + 1}


def _save_code(conn: Any, session_id: str, code: str, language: str) -> str:
    saved_at = _now().isoformat()
    conn.execute(
        "UPDATE interview_sessions SET code = ?, language = ?, code_updated_at = ? WHERE id = ? AND status = 'active'",
        (code, language, saved_at, session_id),
    )
    return saved_at


@router.put("/sessions/{session_id}/code")
def save_code_snapshot(session_id: str, payload: CodeSnapshotPayload, user: dict = Depends(get_active_user)):
    """Periodic code sync. The last snapshot ACKed before the deadline is what gets graded (AT04)."""
    if payload.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Ngôn ngữ không được hỗ trợ.")
    with get_db() as conn:
        row = _load_owned(conn, session_id, user)
        _require_open(row)
        saved_at = _save_code(conn, session_id, payload.code, payload.language)
    return {"savedAt": saved_at}


@router.post("/sessions/{session_id}/run")
def run_in_session(session_id: str, payload: SessionRunPayload, user: dict = Depends(get_active_user)):
    """Run/Submit inside an interview: saves the code snapshot, then executes in the sandbox."""
    if payload.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Ngôn ngữ không được hỗ trợ.")
    if not payload.code.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Mã nguồn không được để trống.")
    with get_db() as conn:
        row = _load_owned(conn, session_id, user)
        _require_open(row)
        _save_code(conn, session_id, payload.code, payload.language)
    if not row["problem_id"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Phiên này không có bài live coding.")
    try:
        return run_suite(row["problem_id"], payload.language, payload.code, "submit" if payload.mode == "submit" else "run")
    except SandboxUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=f"Sandbox chấm bài tạm thời không khả dụng: {exc}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


# ---------------------------------------------------------------------------------------------
# Finalization
# ---------------------------------------------------------------------------------------------
REPORT_TYPES = {"hr": "HR — Behavioral (EN)", "technical": "Technical & Live Coding"}


def finalize_core(
    session_id: str, user_id: str, *, reason: str, code: str | None = None, language: str | None = None, background: bool = False
) -> dict[str, Any]:
    """Close a session exactly once and produce its report. Safe to call concurrently.

    The session is locked ('finalized') atomically; grading then fills in the report, which stays
    in status 'pending' until both correctness and reasoning are available.
    """
    report_id = f"r-{uuid.uuid4().hex[:10]}"
    now = _now()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM interview_sessions WHERE id = ? AND user_id = ?", (session_id, user_id)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy phiên phỏng vấn.")
        deadline = _deadline(row)
        effective_reason = "hard-stop" if now >= deadline else ("hard-stop" if reason == "hard-stop" else "early-end")
        # Late code (after deadline + grace) is ignored; the last ACKed snapshot stands (BR1).
        accept_client_code = code is not None and language in SUPPORTED_LANGUAGES and now <= deadline + timedelta(seconds=INTERVIEW_GRACE_SEC)
        claim = conn.execute(
            """
            UPDATE interview_sessions
            SET status = 'finalized', report_id = ?, end_reason = ?, ended_at = ?,
                code = CASE WHEN ? THEN ? ELSE code END,
                language = CASE WHEN ? THEN ? ELSE language END
            WHERE id = ? AND status = 'active'
            """,
            (report_id, effective_reason, min(now, deadline).isoformat(),
             1 if accept_client_code else 0, code, 1 if accept_client_code else 0, language, session_id),
        )
        if claim.rowcount != 1:
            # Someone else already closed this session: return the same report. Re-read after the
            # failed claim — the pre-claim row may predate the winner's commit (report_id still NULL).
            row = conn.execute("SELECT * FROM interview_sessions WHERE id = ?", (session_id,)).fetchone()
            return {"reportId": row["report_id"], "finalizedAt": row["ended_at"], "alreadyFinalized": True, "status": row["status"]}
        row = conn.execute("SELECT * FROM interview_sessions WHERE id = ?", (session_id,)).fetchone()
        conn.execute(
            """
            INSERT INTO reports (id, user_id, session_id, type, duration, date, status, transcript_json, code_snapshot, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)
            """,
            (report_id, user_id, session_id, REPORT_TYPES[row["mode"]], int(row["duration"]),
             datetime.now().astimezone().strftime("%d/%m/%Y"), row["turns_json"], row["code"], now.isoformat()),
        )

    if background:
        threading.Thread(target=_grade_safely, args=(report_id,), daemon=True, name=f"grade-{report_id}").start()
    else:
        _grade_safely(report_id)
    return {"reportId": report_id, "finalizedAt": row["ended_at"], "alreadyFinalized": False, "status": "finalized"}


def _grade_safely(report_id: str) -> None:
    try:
        _grade_report(report_id)
    except Exception:
        log.exception("grading failed for report %s", report_id)


def _grade_report(report_id: str) -> None:
    """Compute correctness (sandbox) and reasoning (LLM) independently, then store the report.

    Failures keep the report in status 'pending' with the evidence intact; grading can be retried.
    """
    with get_db() as conn:
        rep = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        ses = conn.execute("SELECT * FROM interview_sessions WHERE id = ?", (rep["session_id"],)).fetchone()
    mode = ses["mode"]
    turns = json.loads(rep["transcript_json"] or "[]")
    code = rep["code_snapshot"] or ""
    language = ses["language"]
    evaluation_meta: dict[str, Any] = {"gradedAt": _now().isoformat()}

    correctness: dict[str, Any] | None = None
    tests: list[dict[str, Any]] | None = None
    correctness_pending = False
    if mode == "technical":
        if code.strip() and language in SUPPORTED_LANGUAGES and ses["problem_id"]:
            try:
                result = run_suite(ses["problem_id"], language, code, "submit")
                tests = result["tests"]
                passed = sum(1 for t in tests if t["status"] == "passed")
                total = len(tests)
                correctness = {
                    "score": round(passed / total * 10, 1) if total else 0.0,
                    "passed": passed, "total": total, "verdict": result.get("verdict"),
                    "note": f"Sandbox chấm lại mã nguồn chốt: {passed}/{total} test (gồm test ẩn).",
                }
            except SandboxUnavailable as exc:
                correctness_pending = True
                evaluation_meta["sandboxError"] = str(exc)
        else:
            correctness = {"score": 0.0, "passed": 0, "total": len(TEST_SUITES.get(ses["problem_id"] or "", {}).get("hidden", [])) + 2,
                           "verdict": None, "note": "Không có mã nguồn được lưu trước thời điểm chốt."}

    reasoning_pending = False
    try:
        ev, meta = ai.evaluate_interview(
            mode=mode, difficulty=ses["difficulty"], plan=json.loads(ses["plan_json"]), turns=turns,
            code=code, problem=_problem_brief(ses["problem_id"]), end_reason=ses["end_reason"] or "hard-stop",
        )
        evaluation_meta.update(meta)
    except llm.LLMError as exc:
        reasoning_pending = True
        ev = None
        evaluation_meta["llmError"] = str(exc)

    competencies: list[dict[str, Any]] = []
    if correctness is not None:
        competencies.append({
            "id": "c-code", "name": "Cài đặt thuật toán & cấu trúc dữ liệu", "score": correctness["score"],
            "evidence": correctness["note"],
        })
    if ev:
        competencies.extend(ev["competencies"])

    reasoning = {"score": ev["reasoningScore"], "note": ev["reasoningNote"]} if ev else None
    parts = [x for x in ((correctness or {}).get("score"), (reasoning or {}).get("score")) if x is not None]
    overall = round(sum(parts) / len(parts), 1) if parts else None
    status_value = "pending" if (reasoning_pending or correctness_pending) else "done"

    with get_db() as conn:
        conn.execute(
            """
            UPDATE reports SET status = ?, overall = ?, correctness_json = ?, reasoning_json = ?, competencies_json = ?,
                strengths_json = ?, weaknesses_json = ?, suggestions_json = ?, test_results_json = ?, evaluation_json = ?
            WHERE id = ?
            """,
            (
                status_value, overall if status_value == "done" else None,
                json.dumps(correctness, ensure_ascii=False) if correctness else None,
                json.dumps(reasoning, ensure_ascii=False) if reasoning else None,
                json.dumps(competencies, ensure_ascii=False),
                json.dumps(ev["strengths"], ensure_ascii=False) if ev else None,
                json.dumps(ev["weaknesses"], ensure_ascii=False) if ev else None,
                json.dumps(ev["suggestions"], ensure_ascii=False) if ev else None,
                json.dumps(tests, ensure_ascii=False) if tests else None,
                json.dumps(evaluation_meta, ensure_ascii=False),
                report_id,
            ),
        )


def regrade_report(report_id: str) -> None:
    _grade_report(report_id)


@router.post("/sessions/{session_id}/finalize")
def finalize_session(session_id: str, payload: FinalizePayload | None = None, user: dict = Depends(get_active_user)):
    body = payload or FinalizePayload()
    with get_db() as conn:
        _load_owned(conn, session_id, user)
    result = finalize_core(session_id, user["id"], reason=body.reason, code=body.code, language=body.language, background=True)
    return {"snapshotId": f"snap-{session_id}", **result}


# ---------------------------------------------------------------------------------------------
# Background sweeper: closes sessions whose deadline passed while the client was offline.
# ---------------------------------------------------------------------------------------------
def sweep_expired_sessions() -> int:
    cutoff = _now() - timedelta(seconds=INTERVIEW_GRACE_SEC)
    with get_db() as conn:
        rows = conn.execute("SELECT id, user_id, started_at, duration, deadline_at FROM interview_sessions WHERE status = 'active'").fetchall()
    closed = 0
    for r in rows:
        if _deadline(r) < cutoff:
            try:
                finalize_core(r["id"], r["user_id"], reason="hard-stop")
                closed += 1
            except Exception:  # keep sweeping other sessions
                log.exception("failed to finalize expired session %s", r["id"])
    return closed


async def sweeper_loop(interval_sec: float = 15.0) -> None:
    while True:
        try:
            await asyncio.to_thread(sweep_expired_sessions)
        except Exception:
            log.exception("session sweeper error")
        await asyncio.sleep(interval_sec)


# ---------------------------------------------------------------------------------------------
# WebSocket: authoritative countdown + end-of-session notification
# ---------------------------------------------------------------------------------------------
@ws_router.websocket("/ws/interviews/sessions/{session_id}")
async def interview_ws(websocket: WebSocket, session_id: str):
    token = websocket.query_params.get("token", "")
    payload = decode_access_token(token) if token else None
    if not payload:
        await websocket.close(code=4401)
        return
    user_id = payload["sub"]
    with get_db() as conn:
        row = conn.execute("SELECT * FROM interview_sessions WHERE id = ? AND user_id = ?", (session_id, user_id)).fetchone()
    if not row:
        await websocket.close(code=4404)
        return
    await websocket.accept()
    deadline = _deadline(row)
    try:
        while True:
            with get_db() as conn:
                row = conn.execute("SELECT status, report_id FROM interview_sessions WHERE id = ?", (session_id,)).fetchone()
            remaining = int((deadline - _now()).total_seconds())
            if row["status"] != "active":
                await websocket.send_json({"type": "ended", "reportId": row["report_id"], "status": row["status"]})
                break
            if remaining <= 0:
                result = await asyncio.to_thread(finalize_core, session_id, user_id, reason="hard-stop", background=True)
                await websocket.send_json({"type": "ended", "reportId": result["reportId"], "status": "finalized"})
                break
            await websocket.send_json({"type": "tick", "remainingSec": remaining, "deadlineAt": deadline.isoformat()})
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        return
    await websocket.close()
