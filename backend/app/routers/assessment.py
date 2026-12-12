from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from ..database import get_db
from ..security import get_active_user
from .interview import regrade_report

router = APIRouter(tags=["Dashboard, Reports & Roadmap (UC14–UC16)"])


class ReevaluationPayload(BaseModel):
    competencyId: str
    reason: str


def _serialize_report(row: Any, reeval_map: dict[str, str]) -> dict[str, Any]:
    competencies = json.loads(row["competencies_json"]) if row["competencies_json"] else None
    if isinstance(competencies, list):
        for comp in competencies:
            cid = comp.get("id")
            if cid and cid in reeval_map:
                comp["reevaluationStatus"] = reeval_map[cid]

    return {
        "id": row["id"],
        "type": row["type"],
        "duration": int(row["duration"]),
        "date": row["date"],
        "status": row["status"],
        "overall": float(row["overall"]) if row["overall"] is not None else None,
        "correctness": json.loads(row["correctness_json"]) if row["correctness_json"] else None,
        "reasoning": json.loads(row["reasoning_json"]) if row["reasoning_json"] else None,
        "competencies": competencies,
        "strengths": json.loads(row["strengths_json"]) if row["strengths_json"] else None,
        "weaknesses": json.loads(row["weaknesses_json"]) if row["weaknesses_json"] else None,
        "suggestions": json.loads(row["suggestions_json"]) if row["suggestions_json"] else None,
        "transcript": json.loads(row["transcript_json"]) if row["transcript_json"] else None,
        "codeSnapshot": row["code_snapshot"],
        "testResults": json.loads(row["test_results_json"]) if row["test_results_json"] else None,
        "evaluation": _public_eval_meta(row["evaluation_json"]),
    }


def _public_eval_meta(raw: str | None) -> dict[str, Any] | None:
    if not raw:
        return None
    meta = json.loads(raw)
    return {
        "source": meta.get("source"),
        "model": meta.get("model"),
        "gradedAt": meta.get("gradedAt"),
        "pendingReason": meta.get("llmError") or meta.get("sandboxError"),
    }


def _reeval_map(conn: Any, report_id: str) -> dict[str, str]:
    """Latest re-evaluation status per competency (pending / accepted / rejected)."""
    out: dict[str, str] = {}
    for rv in conn.execute(
        "SELECT competency_id, status FROM reevaluations WHERE report_id = ? ORDER BY submitted_at ASC", (report_id,)
    ).fetchall():
        out[rv["competency_id"]] = rv["status"]
    return out


DIFF_ORDER = ["easy", "medium", "hard"]


def _build_roadmap(conn: Any, user_id: str) -> dict[str, Any]:
    """F15: evidence-based adaptive roadmap computed only from this user's own evidence."""
    topics = conn.execute(
        """
        SELECT t.id, t.name, t.jd, COALESCE(s.practiced, 0) AS practiced, COALESCE(s.avg_score, 0) AS avg_score
        FROM taxonomy_topics t
        JOIN taxonomy_domains d ON d.id = t.domain_id AND d.disabled = 0
        LEFT JOIN user_topic_stats s ON s.topic_id = t.id AND s.user_id = ?
        WHERE t.disabled = 0
        """,
        (user_id,),
    ).fetchall()
    jd_skills = {r["name"].lower() for r in conn.execute(
        "SELECT name FROM user_skills WHERE user_id = ? AND priority = 'required'", (user_id,)
    ).fetchall()}

    def topic_priority(t: Any) -> tuple[int, float]:
        jd_hit = bool(t["jd"]) or any(k in t["name"].lower() for k in jd_skills)
        if t["practiced"] == 0:
            return (0 if jd_hit else 2, 0.0)
        return (1 if t["avg_score"] < 6.5 else 3, float(t["avg_score"]))

    items: list[dict[str, Any]] = []
    for t in sorted(topics, key=topic_priority)[:3]:
        group, _ = topic_priority(t)
        if t["practiced"] == 0:
            reason = "Chủ đề trọng tâm JD, chưa có bằng chứng luyện tập." if group == 0 else "Chưa có bằng chứng luyện tập."
        else:
            reason = f"Điểm trung bình của bạn {t['avg_score']:.1f}/10 qua {t['practiced']} lượt luyện."
        items.append({
            "id": f"rm-topic-{t['id']}",
            "type": "voice",
            "title": f"Luyện giọng nói: {t['name']}",
            "priority": "high" if group in (0, 1) else ("medium" if group == 2 else "low"),
            "difficulty": "medium",
            "reason": reason,
            "to": f"/practice/voice?topic={t['id']}",
        })

    # Adaptive difficulty: step up after an Accepted, stay when recent attempts fail.
    subs = conn.execute(
        "SELECT problem_id, verdict FROM submissions WHERE user_id = ? AND mode = 'submit' ORDER BY created_at ASC", (user_id,)
    ).fetchall()
    solved = {r["problem_id"] for r in subs if r["verdict"] == "Accepted"}
    attempted = {r["problem_id"] for r in subs} - solved
    problems = conn.execute("SELECT id, title, topic, difficulty FROM problems ORDER BY id").fetchall()
    solved_levels = [DIFF_ORDER.index(p["difficulty"]) for p in problems if p["id"] in solved and p["difficulty"] in DIFF_ORDER]
    target_level = min(len(DIFF_ORDER) - 1, (max(solved_levels) + 1) if solved_levels else 0)
    unsolved = [p for p in problems if p["id"] not in solved]
    unsolved.sort(key=lambda p: (0 if p["id"] in attempted else 1, abs(DIFF_ORDER.index(p["difficulty"]) - target_level) if p["difficulty"] in DIFF_ORDER else 9))
    for p in unsolved[:3]:
        items.append({
            "id": f"rm-prob-{p['id']}",
            "type": "problem",
            "title": p["title"],
            "priority": "high" if p["id"] in attempted else "medium",
            "difficulty": p["difficulty"],
            "reason": (f"Đã nộp nhưng chưa Accepted · Chủ đề {p['topic']}." if p["id"] in attempted
                       else f"Phù hợp mức độ hiện tại ({DIFF_ORDER[target_level]}) · Chủ đề {p['topic']}."),
            "to": f"/problems/{p['id']}",
        })

    latest = conn.execute(
        "SELECT competencies_json FROM reports WHERE user_id = ? AND status = 'done' ORDER BY created_at DESC LIMIT 1", (user_id,)
    ).fetchone()
    weakest = None
    if latest and latest["competencies_json"]:
        scored = [c for c in json.loads(latest["competencies_json"]) if c.get("score") is not None]
        if scored:
            weakest = min(scored, key=lambda c: c["score"])
    items.append({
        "id": "rm-interview-1",
        "type": "interview",
        "title": "Phỏng vấn mô phỏng Technical & Live Coding (30 phút)",
        "priority": "high" if weakest and weakest["score"] < 6 else "medium",
        "difficulty": DIFF_ORDER[target_level],
        "reason": (f"Năng lực yếu nhất ở báo cáo gần nhất: {weakest['name']} ({weakest['score']}/10)." if weakest
                   else "Kiểm chứng đồng thời kỹ năng viết mã và lập luận bằng giọng nói (BR2)."),
        "to": "/interview/setup",
    })

    practiced_topics = sum(1 for t in topics if t["practiced"] > 0)
    hubs = [
        {"name": "Nền tảng", "state": "done" if practiced_topics >= 2 else ("current" if practiced_topics else "todo")},
        {"name": "Cấu trúc dữ liệu", "state": "done" if len(solved) >= 2 else ("current" if solved or practiced_topics >= 2 else "todo")},
        {"name": "Thuật toán", "state": "done" if len(solved) >= 4 else ("current" if len(solved) >= 2 else "todo")},
        {"name": "System Design", "state": "done" if len(solved) >= 6 else ("current" if len(solved) >= 4 else "todo")},
    ]
    return {"updatedAt": datetime.now().strftime("%d/%m/%Y"), "hubs": hubs, "items": items}


@router.get("/dashboard")
def get_dashboard(user: dict = Depends(get_active_user)):
    with get_db() as conn:
        uid = user["id"]
        sub_total = conn.execute("SELECT COUNT(*) FROM submissions WHERE user_id = ? AND mode = 'submit'", (uid,)).fetchone()[0]
        sub_passed = conn.execute(
            "SELECT COUNT(DISTINCT problem_id) FROM submissions WHERE user_id = ? AND mode = 'submit' AND verdict = 'Accepted'",
            (uid,),
        ).fetchone()[0]
        rep_rows = conn.execute("SELECT * FROM reports WHERE user_id = ? ORDER BY created_at DESC LIMIT 5", (uid,)).fetchall()
        rep_count = conn.execute("SELECT COUNT(*) FROM reports WHERE user_id = ?", (uid,)).fetchone()[0]

        reasoning_scores = []
        for r in rep_rows:
            if r["status"] == "done" and r["reasoning_json"]:
                obj = json.loads(r["reasoning_json"])
                if isinstance(obj, dict) and obj.get("score") is not None:
                    reasoning_scores.append(float(obj["score"]))
        avg_reasoning = round(sum(reasoning_scores) / len(reasoning_scores), 1) if reasoning_scores else 0.0

        dom_rows = conn.execute(
            """
            SELECT d.name, COALESCE(AVG(COALESCE(uc.mastery, 0)), 0) as avg_mastery
            FROM taxonomy_domains d
            LEFT JOIN taxonomy_topics t ON t.domain_id = d.id AND t.disabled = 0
            LEFT JOIN taxonomy_competencies c ON c.topic_id = t.id AND c.disabled = 0
            LEFT JOIN user_competencies uc ON uc.competency_id = c.id AND uc.user_id = ?
            WHERE d.disabled = 0
            GROUP BY d.id
            ORDER BY d.sort_order
            """,
            (uid,),
        ).fetchall()

        competencies = [
            {"name": r["name"], "mastery": round(float(r["avg_mastery"] or 0), 2)}
            for r in dom_rows
        ]
        roadmap = _build_roadmap(conn, uid)

        recent_reports = []
        for r in rep_rows:
            reevals = _reeval_map(conn, r["id"])
            recent_reports.append(_serialize_report(r, reevals))

    return {
        "stats": [
            {"label": "Phiên đã luyện", "value": str(rep_count), "delta": "Ghi nhận từ CSDL", "deltaTone": "ink2"},
            {"label": "Bài code đã nộp", "value": str(sub_total), "delta": f"{sub_passed} bài Accepted", "deltaTone": "success"},
            {
                "label": "Điểm lập luận TB",
                "value": f"{avg_reasoning:.1f}" if avg_reasoning > 0 else "—",
                "delta": "Thang điểm / 10 (BR2)",
                "deltaTone": "ink2",
            },
            {"label": "Chuỗi ngày luyện", "value": f"{int(user.get('streak_days') or 1)} ngày", "delta": "Đang hoạt động", "deltaTone": "success"},
        ],
        "competencies": competencies,
        "roadmapHighlights": roadmap["items"][:3],
        "recentReports": recent_reports,
    }


@router.get("/reports")
def list_reports(user: dict = Depends(get_active_user)):
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM reports WHERE user_id = ? ORDER BY created_at DESC", (user["id"],)).fetchall()
        out = []
        for r in rows:
            reevals = _reeval_map(conn, r["id"])
            out.append(_serialize_report(r, reevals))
        return out


@router.get("/reports/{report_id}")
def get_report(report_id: str, user: dict = Depends(get_active_user)):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM reports WHERE id = ? AND user_id = ?", (report_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy báo cáo đánh giá.")
        reevals = _reeval_map(conn, row["id"])
        return _serialize_report(row, reevals)


@router.post("/reports/{report_id}/reevaluations", status_code=status.HTTP_201_CREATED)
def request_reevaluation(report_id: str, payload: ReevaluationPayload, user: dict = Depends(get_active_user)):
    reason = payload.reason.strip()
    if not reason:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Vui lòng nhập lý do yêu cầu đánh giá lại (UC16 · E1).")

    with get_db() as conn:
        row = conn.execute("SELECT id FROM reports WHERE id = ? AND user_id = ?", (report_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy báo cáo.")
        rep = conn.execute("SELECT status, competencies_json FROM reports WHERE id = ?", (report_id,)).fetchone()
        if rep["status"] != "done":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Báo cáo chưa chấm xong, chưa thể yêu cầu đánh giá lại.")
        comp_ids = {c.get("id") for c in json.loads(rep["competencies_json"] or "[]")}
        if payload.competencyId not in comp_ids:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mục năng lực không thuộc báo cáo này.")
        if len(reason) < 10:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Lý do cần cụ thể (ít nhất 10 ký tự) để quản trị viên xem xét.")
        existing = conn.execute(
            "SELECT id FROM reevaluations WHERE report_id = ? AND competency_id = ? AND status = 'pending'",
            (report_id, payload.competencyId),
        ).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Mục năng lực này đã có yêu cầu đánh giá lại đang xử lý (UC16 · E2).",
            )
        req_id = f"rev-{uuid.uuid4().hex[:8]}"
        submitted_at = datetime.now(timezone.utc).isoformat()
        try:
            conn.execute(
                """
                INSERT INTO reevaluations (id, report_id, user_id, competency_id, reason, status, submitted_at)
                VALUES (?, ?, ?, ?, ?, 'pending', ?)
                """,
                (req_id, report_id, user["id"], payload.competencyId, reason, submitted_at),
            )
        except sqlite3.IntegrityError as exc:  # concurrent duplicate request (partial unique index)
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Mục năng lực này đã có yêu cầu đánh giá lại đang xử lý (UC16 · E2).") from exc

    return {
        "requestId": req_id,
        "competencyId": payload.competencyId,
        "status": "pending",
        "submittedAt": submitted_at,
    }


@router.post("/reports/{report_id}/regrade")
def regrade(report_id: str, user: dict = Depends(get_active_user)):
    """AT07: retry grading of a report that is still pending (LLM/sandbox failed earlier)."""
    with get_db() as conn:
        row = conn.execute("SELECT status FROM reports WHERE id = ? AND user_id = ?", (report_id, user["id"])).fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy báo cáo.")
    if row["status"] != "pending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Báo cáo đã được chấm xong.")
    regrade_report(report_id)
    with get_db() as conn:
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        return _serialize_report(row, _reeval_map(conn, report_id))


@router.get("/reevaluations")
def my_reevaluations(user: dict = Depends(get_active_user)):
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM reevaluations WHERE user_id = ? ORDER BY submitted_at DESC", (user["id"],)).fetchall()
    return [_serialize_reeval(r) for r in rows]


def _serialize_reeval(r: Any) -> dict[str, Any]:
    return {
        "id": r["id"], "reportId": r["report_id"], "competencyId": r["competency_id"], "reason": r["reason"],
        "status": r["status"], "submittedAt": r["submitted_at"], "resolution": r["resolution"],
        "resolvedAt": r["resolved_at"], "previousScore": r["previous_score"], "newScore": r["new_score"],
    }


@router.get("/roadmap")
def get_roadmap(user: dict = Depends(get_active_user)):
    with get_db() as conn:
        return _build_roadmap(conn, user["id"])
