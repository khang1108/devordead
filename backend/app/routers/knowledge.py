from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status

from .. import ai, llm
from ..database import get_db
from ..security import get_active_user

router = APIRouter(prefix="/knowledge", tags=["Knowledge & Voice (UC04–UC06)"])

LEVEL_ORDER = {"Intern": 0, "Fresher": 1, "Junior": 2}
MASTERY_ALPHA = 0.4  # weight of the newest evidence in the exponential moving average


def _visible(row: Any, role: str | None, level: str | None) -> bool:
    """UC04: a node is shown for Role/Level when it lists the role (or no roles) and its level ≤ target level."""
    if role:
        roles = json.loads(row["roles_json"] or "[]")
        if roles and role not in roles:
            return False
    if level and level in LEVEL_ORDER:
        node_level = row["level"] or "Fresher"
        if LEVEL_ORDER.get(node_level, 1) > LEVEL_ORDER[level]:
            return False
    return True


def _load_tree(
    conn: Any,
    include_disabled: bool = False,
    user_id: str | None = None,
    role: str | None = None,
    level: str | None = None,
) -> list[dict[str, Any]]:
    stats: dict[str, Any] = {}
    mastery: dict[str, float] = {}
    if user_id:
        stats = {r["topic_id"]: r for r in conn.execute("SELECT * FROM user_topic_stats WHERE user_id = ?", (user_id,)).fetchall()}
        mastery = {
            r["competency_id"]: float(r["mastery"])
            for r in conn.execute("SELECT competency_id, mastery FROM user_competencies WHERE user_id = ?", (user_id,)).fetchall()
        }
    flt = "" if include_disabled else " AND disabled = 0"
    domains = conn.execute("SELECT * FROM taxonomy_domains WHERE 1=1" + flt + " ORDER BY sort_order, id").fetchall()
    result: list[dict[str, Any]] = []
    for d in domains:
        if not _visible(d, role, level):
            continue
        topics = conn.execute("SELECT * FROM taxonomy_topics WHERE domain_id = ?" + flt + " ORDER BY sort_order, id", (d["id"],)).fetchall()
        topic_list: list[dict[str, Any]] = []
        for t in topics:
            if not _visible(t, role, level):
                continue
            comps = conn.execute("SELECT * FROM taxonomy_competencies WHERE topic_id = ?" + flt + " ORDER BY sort_order, id", (t["id"],)).fetchall()
            st = stats.get(t["id"])
            topic_list.append(
                {
                    "id": t["id"],
                    "name": t["name"],
                    "short": t["short"],
                    "jd": bool(t["jd"]),
                    "description": t["description"],
                    "practiced": int(st["practiced"]) if st else 0,
                    "avgScore": float(st["avg_score"]) if st else 0.0,
                    "lastPracticed": (st["last_practiced"] if st and st["last_practiced"] else "—"),
                    "disabled": bool(t["disabled"]),
                    "level": t["level"] or "Fresher",
                    "roles": json.loads(t["roles_json"] or "[]"),
                    "competencies": [
                        {
                            "id": c["id"],
                            "name": c["name"],
                            "mastery": round(mastery.get(c["id"], 0.0), 2),
                            "description": c["description"],
                            "disabled": bool(c["disabled"]),
                            "level": c["level"] or "Fresher",
                            "roles": json.loads(c["roles_json"] or "[]"),
                        }
                        for c in comps
                        if _visible(c, role, level)
                    ],
                }
            )
        result.append(
            {
                "id": d["id"],
                "name": d["name"],
                "description": d["description"],
                "disabled": bool(d["disabled"]),
                "level": d["level"] or "Fresher",
                "roles": json.loads(d["roles_json"] or "[]"),
                "topics": topic_list,
            }
        )
    return result


@router.get("/tree")
def get_knowledge_tree(role: str | None = None, level: str | None = None, user: dict = Depends(get_active_user)):
    with get_db() as conn:
        return _load_tree(conn, include_disabled=False, user_id=user["id"], role=role or None, level=level or None)


@router.get("/topics/{topic_id}/voice-session")
def get_voice_session(topic_id: str, _user: dict = Depends(get_active_user)):
    with get_db() as conn:
        if topic_id in ("default", "first", ""):
            row = conn.execute("SELECT * FROM taxonomy_topics WHERE disabled = 0 ORDER BY jd DESC, sort_order ASC LIMIT 1").fetchone()
        else:
            row = conn.execute("SELECT * FROM taxonomy_topics WHERE id = ? AND disabled = 0", (topic_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chủ đề không tồn tại hoặc chưa được duyệt.")
        questions = json.loads(row["questions_json"] or "[]")
        if not questions:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chủ đề này chưa có câu hỏi đã được kiểm duyệt (BR4).")
        return {"topicId": row["id"], "topicName": row["name"], "questions": questions}


def apply_mastery_evidence(conn: Any, user_id: str, competency_ids: list[str], score: float) -> None:
    """Update the user's mastery with an exponential moving average of normalised scores."""
    now = datetime.now(timezone.utc).isoformat()
    value = max(0.0, min(1.0, score / 10.0))
    for cid in competency_ids:
        row = conn.execute(
            "SELECT mastery, evidence_count FROM user_competencies WHERE user_id = ? AND competency_id = ?", (user_id, cid)
        ).fetchone()
        if row:
            new = (1 - MASTERY_ALPHA) * float(row["mastery"]) + MASTERY_ALPHA * value
            conn.execute(
                "UPDATE user_competencies SET mastery = ?, evidence_count = evidence_count + 1, updated_at = ? WHERE user_id = ? AND competency_id = ?",
                (round(new, 4), now, user_id, cid),
            )
        else:
            conn.execute(
                "INSERT INTO user_competencies (user_id, competency_id, mastery, evidence_count, updated_at) VALUES (?, ?, ?, 1, ?)",
                (user_id, cid, round(value, 4), now),
            )


@router.post("/voice/evaluate")
async def evaluate_voice_answer(request: Request, user: dict = Depends(get_active_user)):
    t0 = time.perf_counter()
    content_type = request.headers.get("content-type", "")
    if "multipart/form-data" in content_type:
        form = await request.form()
        data = {k: form.get(k) for k in ("topicId", "question", "transcript", "inputSource")}
    else:
        data = await request.json()
    topic_id = str(data.get("topicId") or "").strip()
    question = str(data.get("question") or "").strip()
    transcript = str(data.get("transcript") or "").strip()
    input_source = "speech" if str(data.get("inputSource") or "") == "speech" else "text"

    if not transcript:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Chưa có nội dung câu trả lời. Hãy nói vào micro (trình duyệt hỗ trợ nhận dạng giọng nói) hoặc nhập câu trả lời.",
        )
    if len(transcript) > 8000:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Câu trả lời quá dài (tối đa 8.000 ký tự).")

    with get_db() as conn:
        topic = conn.execute("SELECT * FROM taxonomy_topics WHERE id = ? AND disabled = 0", (topic_id,)).fetchone()
        if not topic:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chủ đề không tồn tại hoặc đã bị vô hiệu hóa.")
        official = json.loads(topic["questions_json"] or "[]")
    if not question:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Thiếu câu hỏi đang trả lời.")
    is_follow_up = question not in official

    try:
        feedback, meta = ai.evaluate_voice(topic["name"], question, transcript, input_source)
    except llm.LLMError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Không chấm được câu trả lời lúc này: {exc}") from exc

    score = float(feedback["score"])
    attempt_id = f"va-{uuid.uuid4().hex[:10]}"
    now = datetime.now(timezone.utc)
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO voice_attempts (id, user_id, topic_id, question, transcript, input_source, score, feedback_json, eval_source, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (attempt_id, user["id"], topic_id, question, transcript, input_source, score,
             json.dumps(feedback, ensure_ascii=False), meta.get("source", "llm"), now.isoformat()),
        )
        st = conn.execute("SELECT practiced, avg_score FROM user_topic_stats WHERE user_id = ? AND topic_id = ?", (user["id"], topic_id)).fetchone()
        if st:
            n = int(st["practiced"]) + 1
            avg = round((float(st["avg_score"]) * int(st["practiced"]) + score) / n, 1)
            conn.execute(
                "UPDATE user_topic_stats SET practiced = ?, avg_score = ?, last_practiced = ? WHERE user_id = ? AND topic_id = ?",
                (n, avg, now.strftime("%d/%m"), user["id"], topic_id),
            )
        else:
            conn.execute(
                "INSERT INTO user_topic_stats (user_id, topic_id, practiced, avg_score, last_practiced) VALUES (?, ?, 1, ?, ?)",
                (user["id"], topic_id, score, now.strftime("%d/%m")),
            )
        comp_ids = [r["id"] for r in conn.execute("SELECT id FROM taxonomy_competencies WHERE topic_id = ? AND disabled = 0", (topic_id,)).fetchall()]
        apply_mastery_evidence(conn, user["id"], comp_ids, score)

    latency_ms = int((time.perf_counter() - t0) * 1000)
    return {
        "attemptId": attempt_id,
        "transcript": transcript,
        "inputSource": input_source,
        "isFollowUp": is_follow_up,
        "feedback": {**feedback, "latencyMs": latency_ms, "source": meta.get("source"), "model": meta.get("model")},
    }


@router.get("/voice/attempts")
def list_voice_attempts(topicId: str | None = None, user: dict = Depends(get_active_user)):
    sql = "SELECT * FROM voice_attempts WHERE user_id = ?"
    params: list[Any] = [user["id"]]
    if topicId:
        sql += " AND topic_id = ?"
        params.append(topicId)
    sql += " ORDER BY created_at DESC LIMIT 50"
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [
        {
            "id": r["id"], "topicId": r["topic_id"], "question": r["question"], "transcript": r["transcript"],
            "inputSource": r["input_source"], "score": r["score"], "feedback": json.loads(r["feedback_json"]),
            "source": r["eval_source"], "createdAt": r["created_at"],
        }
        for r in rows
    ]
