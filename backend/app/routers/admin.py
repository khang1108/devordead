from __future__ import annotations

import json
import re
import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from ..database import get_db
from .. import ai, llm
from ..security import require_admin
from .knowledge import _load_tree

router = APIRouter(prefix="/admin", tags=["Admin Taxonomy & Moderation (UC17, UC18, BR4)"])


class TaxonomyNodePayload(BaseModel):
    kind: str
    parentId: str | None = None
    name: str
    description: str | None = ""
    level: str | None = ""
    roles: list[str] | None = None
    disabled: bool | None = None


class TaxonomyUpdatePayload(BaseModel):
    kind: str | None = None
    name: str | None = None
    description: str | None = None
    level: str | None = None
    roles: list[str] | None = None
    disabled: bool | None = None


class ReorderPayload(BaseModel):
    parentId: str | None = None
    orderedIds: list[str]


class ModerationDecisionPayload(BaseModel):
    title: str
    content: str | None = ""
    reference: str
    criteria: list[str]
    topic: str
    competency: str
    difficulty: str


class RejectPayload(BaseModel):
    reason: str


def _append_log(conn: Any, who: str, what: str) -> None:
    conn.execute(
        "INSERT INTO taxonomy_logs (id, at, who, what) VALUES (?, ?, ?, ?)",
        (f"log-{uuid.uuid4().hex[:8]}", datetime.now().strftime("%d/%m %H:%M"), who, what),
    )


@router.get("/taxonomy")
def get_admin_taxonomy(_user: dict = Depends(require_admin)):
    with get_db() as conn:
        return _load_tree(conn, include_disabled=True)


@router.get("/taxonomy/logs")
def get_taxonomy_logs(_user: dict = Depends(require_admin)):
    with get_db() as conn:
        rows = conn.execute("SELECT id, at, who, what FROM taxonomy_logs ORDER BY rowid DESC LIMIT 50").fetchall()
        return [dict(r) for r in rows]


@router.post("/taxonomy/nodes", status_code=status.HTTP_201_CREATED)
def create_taxonomy_node(payload: TaxonomyNodePayload, user: dict = Depends(require_admin)):
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Tên nút danh mục không được để trống.")

    node_id = f"{payload.kind[:3]}-{uuid.uuid4().hex[:8]}"
    roles_json = json.dumps(payload.roles or [], ensure_ascii=False)
    actor = user.get("name") or "Quản trị viên"

    with get_db() as conn:
        if payload.kind == "domain":
            dup = conn.execute("SELECT id FROM taxonomy_domains WHERE LOWER(name) = LOWER(?)", (name,)).fetchone()
            if dup:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tên domain đã tồn tại trong cùng cấp (UC17 · E2).")
            order = conn.execute("SELECT COUNT(*) FROM taxonomy_domains").fetchone()[0]
            conn.execute(
                "INSERT INTO taxonomy_domains (id, name, description, level, roles_json, sort_order) VALUES (?, ?, ?, ?, ?, ?)",
                (node_id, name, payload.description or "", payload.level or "Fresher", roles_json, order),
            )
            _append_log(conn, actor, f"Thêm domain “{name}”")
        elif payload.kind == "topic":
            if not payload.parentId:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Thiếu domain cha (parentId).")
            dup = conn.execute(
                "SELECT id FROM taxonomy_topics WHERE domain_id = ? AND LOWER(name) = LOWER(?)",
                (payload.parentId, name),
            ).fetchone()
            if dup:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tên topic đã tồn tại trong cùng domain (UC17 · E2).")
            order = conn.execute("SELECT COUNT(*) FROM taxonomy_topics WHERE domain_id = ?", (payload.parentId,)).fetchone()[0]
            conn.execute(
                """
                INSERT INTO taxonomy_topics
                (id, domain_id, name, short, jd, description, level, roles_json, sort_order)
                VALUES (?, ?, ?, ?, 0, ?, ?, ?, ?)
                """,
                (node_id, payload.parentId, name, name[:24], payload.description or "", payload.level or "Fresher", roles_json, order),
            )
            _append_log(conn, actor, f"Thêm topic “{name}”")
        elif payload.kind == "competency":
            if not payload.parentId:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Thiếu topic cha (parentId).")
            dup = conn.execute(
                "SELECT id FROM taxonomy_competencies WHERE topic_id = ? AND LOWER(name) = LOWER(?)",
                (payload.parentId, name),
            ).fetchone()
            if dup:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tên competency đã tồn tại trong cùng topic (UC17 · E2).")
            order = conn.execute("SELECT COUNT(*) FROM taxonomy_competencies WHERE topic_id = ?", (payload.parentId,)).fetchone()[0]
            conn.execute(
                """
                INSERT INTO taxonomy_competencies
                (id, topic_id, name, mastery, description, level, roles_json, sort_order)
                VALUES (?, ?, ?, 0, ?, ?, ?, ?)
                """,
                (node_id, payload.parentId, name, payload.description or "", payload.level or "Fresher", roles_json, order),
            )
            _append_log(conn, actor, f"Thêm năng lực “{name}”")
        elif payload.kind in ("family", "role"):
            _append_log(conn, actor, f"Thêm {payload.kind} “{name}”")
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Loại nút taxonomy không hợp lệ.")

    return {"id": node_id}


@router.patch("/taxonomy/nodes/{node_id}")
def update_taxonomy_node(node_id: str, payload: TaxonomyUpdatePayload, user: dict = Depends(require_admin)):
    actor = user.get("name") or "Quản trị viên"
    with get_db() as conn:
        for table in ("taxonomy_domains", "taxonomy_topics", "taxonomy_competencies"):
            row = conn.execute(f"SELECT * FROM {table} WHERE id = ?", (node_id,)).fetchone()
            if not row:
                continue
            new_name = (payload.name if payload.name is not None else row["name"]).strip()
            new_desc = payload.description if payload.description is not None else row["description"]
            new_level = payload.level if payload.level is not None else row["level"]
            new_roles = json.dumps(payload.roles, ensure_ascii=False) if payload.roles is not None else row["roles_json"]
            new_disabled = int(payload.disabled) if payload.disabled is not None else int(row["disabled"])
            conn.execute(
                f"UPDATE {table} SET name = ?, description = ?, level = ?, roles_json = ?, disabled = ? WHERE id = ?",
                (new_name, new_desc, new_level, new_roles, new_disabled, node_id),
            )
            action = "Vô hiệu hóa" if payload.disabled is True else ("Kích hoạt lại" if payload.disabled is False else "Cập nhật")
            _append_log(conn, actor, f"{action} “{new_name}”")
            return {"id": node_id}

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy nút danh mục.")


def _topic_has_history(conn: Any, topic_id: str) -> bool:
    return bool(
        conn.execute("SELECT 1 FROM voice_attempts WHERE topic_id = ? LIMIT 1", (topic_id,)).fetchone()
        or conn.execute("SELECT 1 FROM user_topic_stats WHERE topic_id = ? LIMIT 1", (topic_id,)).fetchone()
    )


def _competency_has_history(conn: Any, comp_id: str) -> bool:
    return bool(conn.execute("SELECT 1 FROM user_competencies WHERE competency_id = ? LIMIT 1", (comp_id,)).fetchone())


_IN_USE = "Nút đang được tham chiếu bởi lịch sử luyện tập — hãy vô hiệu hóa thay vì xóa (UC17 · E1)."


@router.delete("/taxonomy/nodes/{node_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_taxonomy_node(node_id: str, user: dict = Depends(require_admin)):
    actor = user.get("name") or "Quản trị viên"
    with get_db() as conn:
        d_row = conn.execute("SELECT name FROM taxonomy_domains WHERE id = ?", (node_id,)).fetchone()
        if d_row:
            topic_ids = [r["id"] for r in conn.execute("SELECT id FROM taxonomy_topics WHERE domain_id = ?", (node_id,)).fetchall()]
            comp_ids = [r["id"] for r in conn.execute(
                "SELECT c.id FROM taxonomy_competencies c JOIN taxonomy_topics t ON t.id = c.topic_id WHERE t.domain_id = ?", (node_id,)
            ).fetchall()]
            if any(_topic_has_history(conn, t) for t in topic_ids) or any(_competency_has_history(conn, c) for c in comp_ids):
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_IN_USE)
            conn.execute("DELETE FROM taxonomy_domains WHERE id = ?", (node_id,))
            _append_log(conn, actor, f"Xóa domain “{d_row['name']}”")
            return
        t_row = conn.execute("SELECT name FROM taxonomy_topics WHERE id = ?", (node_id,)).fetchone()
        if t_row:
            comp_ids = [r["id"] for r in conn.execute("SELECT id FROM taxonomy_competencies WHERE topic_id = ?", (node_id,)).fetchall()]
            if _topic_has_history(conn, node_id) or any(_competency_has_history(conn, c) for c in comp_ids):
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_IN_USE)
            conn.execute("DELETE FROM taxonomy_topics WHERE id = ?", (node_id,))
            _append_log(conn, actor, f"Xóa topic “{t_row['name']}”")
            return
        c_row = conn.execute("SELECT name FROM taxonomy_competencies WHERE id = ?", (node_id,)).fetchone()
        if c_row:
            if _competency_has_history(conn, node_id):
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_IN_USE)
            conn.execute("DELETE FROM taxonomy_competencies WHERE id = ?", (node_id,))
            _append_log(conn, actor, f"Xóa năng lực “{c_row['name']}”")
            return

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy nút để xóa.")


@router.patch("/taxonomy/reorder", status_code=status.HTTP_204_NO_CONTENT)
def reorder_taxonomy_nodes(payload: ReorderPayload, _user: dict = Depends(require_admin)):
    with get_db() as conn:
        for idx, nid in enumerate(payload.orderedIds):
            for table in ("taxonomy_domains", "taxonomy_topics", "taxonomy_competencies"):
                conn.execute(f"UPDATE {table} SET sort_order = ? WHERE id = ?", (idx, nid))


@router.get("/moderation/queue")
def get_moderation_queue(_user: dict = Depends(require_admin)):
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM moderation_queue ORDER BY rowid ASC").fetchall()
        return [
            {
                "id": r["id"],
                "kind": r["kind"],
                "title": r["title"],
                "source": r["source"],
                "topic": r["topic"],
                "competency": r["competency"],
                "difficulty": r["difficulty"],
                "createdAt": r["created_at"],
                "reference": r["reference"],
                "criteria": json.loads(r["criteria_json"] or "[]"),
                "revision": int(r["revision"]),
            }
            for r in rows
        ]


@router.get("/moderation/history")
def get_moderation_history(_user: dict = Depends(require_admin)):
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM moderation_history ORDER BY rowid DESC LIMIT 50").fetchall()
        return [
            {
                "id": r["id"],
                "kind": r["kind"],
                "title": r["title"],
                "decision": r["decision"],
                "reason": r["reason"],
                "processedAt": r["processed_at"],
            }
            for r in rows
        ]


@router.post("/moderation/{item_id}/approve")
def approve_moderation_item(item_id: str, payload: ModerationDecisionPayload, _user: dict = Depends(require_admin)):
    missing = [f for f, v in (("Tiêu đề", payload.title), ("Đáp án tham chiếu", payload.reference), ("Topic", payload.topic), ("Competency", payload.competency)) if not v.strip()]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Thiếu thông tin bắt buộc trước khi phê duyệt (UC18 · E1): {', '.join(missing)}.",
        )

    processed_at = datetime.now().strftime("%d/%m %H:%M")
    with get_db() as conn:
        row = conn.execute("SELECT * FROM moderation_queue WHERE id = ?", (item_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mục này không còn trong hàng chờ (UC18 · E2).")
        kind = row["kind"]

        # BR4: Approved coding problem actually enters the official problems bank!
        if kind == "problem":
            next_num = conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0] + 1
            pid = f"{next_num:03d}"
            slug = re.sub(r"[^a-z0-9]+", "-", payload.title.lower()).strip("-") or f"problem-{pid}"
            conn.execute(
                """
                INSERT OR IGNORE INTO problems
                (id, slug, title, topic, difficulty, role, description, constraints_json, examples_json, tests_count, approved_at, starter_json)
                VALUES (?, ?, ?, ?, ?, 'Backend', ?, '["Được kiểm duyệt theo BR4"]', '[]', 5, ?, '{}')
                """,
                (pid, f"{slug}-{pid}", payload.title.strip(), payload.topic.strip(), payload.difficulty, payload.reference.strip(), datetime.now().strftime("%d/%m/%Y")),
            )

        conn.execute("DELETE FROM moderation_queue WHERE id = ?", (item_id,))
        conn.execute(
            "INSERT INTO moderation_history (id, kind, title, decision, reason, processed_at) VALUES (?, ?, ?, 'approved', ?, ?)",
            (item_id, kind, payload.title.strip(), f"Gán {payload.topic} · {payload.competency} (BR4)", processed_at),
        )

    return {
        "id": item_id,
        "kind": kind,
        "title": payload.title.strip(),
        "decision": "approved",
        "reason": f"Gán {payload.topic} · {payload.competency} (BR4)",
        "processedAt": processed_at,
    }


@router.post("/moderation/{item_id}/reject")
def reject_moderation_item(item_id: str, payload: RejectPayload, _user: dict = Depends(require_admin)):
    reason = payload.reason.strip()
    if not reason:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Vui lòng nhập lý do từ chối (UC18 · A2).")

    processed_at = datetime.now().strftime("%d/%m %H:%M")
    with get_db() as conn:
        row = conn.execute("SELECT * FROM moderation_queue WHERE id = ?", (item_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mục này không còn trong hàng chờ.")
        conn.execute("DELETE FROM moderation_queue WHERE id = ?", (item_id,))
        conn.execute(
            "INSERT INTO moderation_history (id, kind, title, decision, reason, processed_at) VALUES (?, ?, ?, 'rejected', ?, ?)",
            (item_id, row["kind"], row["title"], reason, processed_at),
        )

    return {
        "id": item_id,
        "kind": row["kind"],
        "title": row["title"],
        "decision": "rejected",
        "reason": reason,
        "processedAt": processed_at,
    }


@router.post("/moderation/{item_id}/regenerate")
def regenerate_moderation_item(item_id: str, _user: dict = Depends(require_admin)):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM moderation_queue WHERE id = ?", (item_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy mục trong hàng chờ.")
    item = dict(row)
    item["criteria"] = json.loads(row["criteria_json"] or "[]")
    try:
        refined, meta = ai.refine_moderation_item(item)
    except llm.LLMError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Không sinh lại được nội dung: {exc}") from exc
    next_rev = int(row["revision"]) + 1
    with get_db() as conn:
        cur = conn.execute(
            "UPDATE moderation_queue SET reference = ?, criteria_json = ?, revision = ? WHERE id = ? AND revision = ?",
            (refined["reference"], json.dumps(refined["criteria"], ensure_ascii=False), next_rev, item_id, row["revision"]),
        )
        if cur.rowcount != 1:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Mục đã được cập nhật bởi thao tác khác, hãy tải lại.")
    return {
        "id": row["id"],
        "kind": row["kind"],
        "title": row["title"],
        "source": f"{row['source']} · bản #{next_rev}" + (" (AI)" if meta.get("source") == "llm" else ""),
        "topic": row["topic"],
        "competency": row["competency"],
        "difficulty": row["difficulty"],
        "createdAt": row["created_at"],
        "reference": refined["reference"],
        "criteria": refined["criteria"],
        "revision": next_rev,
    }


# ---------------------------------------------------------------------------------------------
# UC16: re-evaluation requests handled by an administrator
# ---------------------------------------------------------------------------------------------
class ReevaluationDecisionPayload(BaseModel):
    decision: str  # "accepted" | "rejected"
    resolution: str
    newScore: float | None = None


@router.get("/reevaluations")
def list_reevaluations(status_filter: str = "pending", _user: dict = Depends(require_admin)):
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT r.*, rep.type AS report_type, rep.competencies_json, u.name AS user_name
            FROM reevaluations r
            JOIN reports rep ON rep.id = r.report_id
            JOIN users u ON u.id = r.user_id
            WHERE (? = 'all' OR r.status = ?)
            ORDER BY r.submitted_at ASC
            """,
            (status_filter, status_filter),
        ).fetchall()
    out = []
    for r in rows:
        comp = next((c for c in json.loads(r["competencies_json"] or "[]") if c.get("id") == r["competency_id"]), {})
        out.append({
            "id": r["id"], "reportId": r["report_id"], "reportType": r["report_type"], "candidate": r["user_name"],
            "competencyId": r["competency_id"], "competencyName": comp.get("name"), "currentScore": comp.get("score"),
            "evidence": comp.get("evidence"), "reason": r["reason"], "status": r["status"], "submittedAt": r["submitted_at"],
            "resolution": r["resolution"], "resolvedAt": r["resolved_at"], "newScore": r["new_score"],
        })
    return out


@router.post("/reevaluations/{request_id}/resolve")
def resolve_reevaluation(request_id: str, payload: ReevaluationDecisionPayload, user: dict = Depends(require_admin)):
    if payload.decision not in ("accepted", "rejected"):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Quyết định phải là accepted hoặc rejected.")
    if not payload.resolution.strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Vui lòng ghi rõ lý do quyết định.")
    if payload.decision == "accepted" and (payload.newScore is None or not 0 <= payload.newScore <= 10):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Chấp nhận yêu cầu cần điểm mới trong khoảng 0–10.")
    now = datetime.now().astimezone().isoformat()
    with get_db() as conn:
        req = conn.execute("SELECT * FROM reevaluations WHERE id = ?", (request_id,)).fetchone()
        if not req:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy yêu cầu đánh giá lại.")
        rep = conn.execute("SELECT * FROM reports WHERE id = ?", (req["report_id"],)).fetchone()
        comps = json.loads(rep["competencies_json"] or "[]")
        target = next((c for c in comps if c.get("id") == req["competency_id"]), None)
        previous = target.get("score") if target else None
        # Atomic state transition: only one admin decision wins (AT09).
        cur = conn.execute(
            """
            UPDATE reevaluations SET status = ?, resolution = ?, resolved_at = ?, resolved_by = ?, previous_score = ?, new_score = ?
            WHERE id = ? AND status = 'pending'
            """,
            (payload.decision, payload.resolution.strip(), now, user["id"], previous,
             payload.newScore if payload.decision == "accepted" else None, request_id),
        )
        if cur.rowcount != 1:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Yêu cầu này đã được xử lý.")
        if payload.decision == "accepted" and target is not None:
            target["previousScore"] = previous
            target["score"] = round(float(payload.newScore), 1)
            target["evidence"] = f"{target.get('evidence', '')} [Đã chấm lại bởi quản trị viên: {payload.resolution.strip()}]"
            overall = rep["overall"]
            correctness = json.loads(rep["correctness_json"]) if rep["correctness_json"] else None
            reasoning = json.loads(rep["reasoning_json"]) if rep["reasoning_json"] else None
            if target["id"] == "c-code" and correctness is not None:
                correctness["score"] = target["score"]
            elif reasoning is not None:
                # BR2: reasoning stays separate from correctness; recompute it from reasoning competencies.
                rs = [c["score"] for c in comps if c.get("id") != "c-code" and c.get("score") is not None]
                if rs:
                    reasoning["score"] = round(sum(rs) / len(rs), 1)
            parts = [x for x in ((correctness or {}).get("score"), (reasoning or {}).get("score")) if x is not None]
            if parts:
                overall = round(sum(parts) / len(parts), 1)
            conn.execute(
                "UPDATE reports SET competencies_json = ?, correctness_json = ?, reasoning_json = ?, overall = ? WHERE id = ?",
                (json.dumps(comps, ensure_ascii=False), json.dumps(correctness, ensure_ascii=False) if correctness else None,
                 json.dumps(reasoning, ensure_ascii=False) if reasoning else None, overall, rep["id"]),
            )
        _append_log(conn, user.get("name") or "Quản trị viên",
                    f"{'Chấp nhận' if payload.decision == 'accepted' else 'Từ chối'} yêu cầu chấm lại {request_id}")
    return {"id": request_id, "status": payload.decision, "resolvedAt": now, "previousScore": previous,
            "newScore": payload.newScore if payload.decision == "accepted" else None}
