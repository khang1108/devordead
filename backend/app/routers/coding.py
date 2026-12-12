from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from ..database import get_db
from ..sandbox import SUPPORTED_LANGUAGES, SandboxUnavailable, run_suite
from ..security import get_active_user
from .exam import finalize_session, require_active_session

router = APIRouter(prefix="/problems", tags=["Coding & Sandbox (UC07–UC09, BR3)"])


class ExecuteCodePayload(BaseModel):
    language: str
    code: str


class SubmitCodePayload(ExecuteCodePayload):
    # Có giá trị khi nộp trong Chế độ thi: bài chỉ được nhận khi phiên còn hiệu lực.
    examSessionId: str | None = None


def _problem_status_map(conn: Any, user_id: str) -> dict[str, str]:
    rows = conn.execute(
        "SELECT problem_id, verdict FROM submissions WHERE user_id = ? AND mode = 'submit' ORDER BY created_at ASC",
        (user_id,),
    ).fetchall()
    status_map: dict[str, str] = {}
    for r in rows:
        pid = r["problem_id"]
        if r["verdict"] == "Accepted":
            status_map[pid] = "solved"
        elif status_map.get(pid) != "solved":
            status_map[pid] = "attempted"
    return status_map


def _serialize_problem(row: Any, status_value: str) -> dict[str, Any]:
    return {
        "id": row["id"],
        "slug": row["slug"],
        "title": row["title"],
        "topic": row["topic"],
        "difficulty": row["difficulty"],
        "role": row["role"],
        "status": status_value,
        "description": row["description"],
        "constraints": json.loads(row["constraints_json"] or "[]"),
        "examples": json.loads(row["examples_json"] or "[]"),
        "tests": int(row["tests_count"]),
        "approvedAt": row["approved_at"],
        "starter": json.loads(row["starter_json"] or "{}"),
    }


@router.get("")
def list_problems(user: dict = Depends(get_active_user)):
    with get_db() as conn:
        status_map = _problem_status_map(conn, user["id"])
        rows = conn.execute("SELECT * FROM problems ORDER BY id ASC").fetchall()
        return [_serialize_problem(r, status_map.get(r["id"], "todo")) for r in rows]


@router.get("/{problem_id}")
def get_problem(problem_id: str, user: dict = Depends(get_active_user)):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM problems WHERE id = ? OR slug = ?", (problem_id, problem_id)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Không tìm thấy bài tập #{problem_id}.")
        status_map = _problem_status_map(conn, user["id"])
        return _serialize_problem(row, status_map.get(row["id"], "todo"))


def _resolve_problem_id(problem_id: str) -> str:
    with get_db() as conn:
        row = conn.execute("SELECT id FROM problems WHERE id = ? OR slug = ?", (problem_id, problem_id)).fetchone()
        return row["id"] if row else problem_id


def execute(problem_id: str, language: str, code: str, mode: str) -> dict[str, Any]:
    """Run code through the Docker sandbox, translating infrastructure errors to HTTP errors."""
    if not code.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Mã nguồn không được để trống.")
    if language not in SUPPORTED_LANGUAGES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Ngôn ngữ {language} chưa được hỗ trợ.")
    try:
        return run_suite(problem_id, language, code, mode)
    except SandboxUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Sandbox chấm bài tạm thời không khả dụng: {exc}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


def record_submission(
    user_id: str,
    problem_id: str,
    language: str,
    code: str,
    result: dict[str, Any],
    exam_session_id: str | None = None,
) -> tuple[str, dict[str, Any] | None]:
    """Store a graded submission; when it belongs to an exam session, close that session in the same transaction."""
    tests = result.get("tests", [])
    passed = sum(1 for t in tests if t.get("status") == "passed")
    total = len(tests)
    verdict = "Accepted" if result.get("verdict") == "AC" and result.get("mode") == "submit" else str(result.get("verdict") or "WA")
    time_ms = int("".join(ch for ch in str(result.get("totalTime", "0")) if ch.isdigit()) or "0")
    try:
        mem_mb = float(str(result.get("peakMem", "0")).replace("MB", "").strip())
    except ValueError:
        mem_mb = 0.0
    sub_id = f"sub-{uuid.uuid4().hex[:10]}"
    exam: dict[str, Any] | None = None
    with get_db() as conn:
        if exam_session_id:
            # Kiểm tra lại trong cùng giao dịch ghi bài: phiên có thể vừa hết hạn trong lúc chấm.
            require_active_session(conn, exam_session_id, user_id, problem_id)
        conn.execute(
            """
            INSERT INTO submissions
            (id, user_id, problem_id, language, code, mode, verdict, passed, total, time_ms, mem_mb, result_json, created_at)
            VALUES (?, ?, ?, ?, ?, 'submit', ?, ?, ?, ?, ?, ?, ?)
            """,
            (sub_id, user_id, problem_id, language, code, verdict, passed, total, time_ms, mem_mb,
             json.dumps(result, ensure_ascii=False), datetime.now(timezone.utc).isoformat()),
        )
        if exam_session_id:
            exam = finalize_session(conn, exam_session_id, sub_id)
    return sub_id, exam


@router.post("/{problem_id}/run")
def run_sample_tests(problem_id: str, payload: ExecuteCodePayload, _user: dict = Depends(get_active_user)):
    return execute(_resolve_problem_id(problem_id), payload.language, payload.code, mode="run")


@router.post("/{problem_id}/submit")
def submit_solution(problem_id: str, payload: SubmitCodePayload, user: dict = Depends(get_active_user)):
    canonical_id = _resolve_problem_id(problem_id)
    if payload.examSessionId:
        # Kiểm tra trước khi chấm để không tốn thời gian chạy Sandbox cho phiên đã hết hạn.
        with get_db() as conn:
            require_active_session(conn, payload.examSessionId, user["id"], canonical_id)
    result = execute(canonical_id, payload.language, payload.code, mode="submit")
    _, exam = record_submission(user["id"], canonical_id, payload.language, payload.code, result, payload.examSessionId)
    if exam is not None:
        result = {**result, "exam": exam}
    return result


@router.get("/{problem_id}/submissions")
def list_submissions(problem_id: str, user: dict = Depends(get_active_user)):
    canonical_id = _resolve_problem_id(problem_id)
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT id, language, verdict, passed, total, time_ms, mem_mb, created_at
            FROM submissions WHERE user_id = ? AND problem_id = ? ORDER BY created_at DESC LIMIT 50
            """,
            (user["id"], canonical_id),
        ).fetchall()
    return [
        {
            "id": r["id"], "language": r["language"], "verdict": r["verdict"], "passed": r["passed"],
            "total": r["total"], "timeMs": r["time_ms"], "memMb": r["mem_mb"], "createdAt": r["created_at"],
        }
        for r in rows
    ]
