from __future__ import annotations

import io
import re
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel

from .. import ai, llm
from ..database import get_db
from ..security import decrypt_text, encrypt_text, get_active_user

router = APIRouter(prefix="/profile", tags=["Profile & CV/JD (UC02, UC03)"])


class TargetProfilePayload(BaseModel):
    role: str
    level: str
    targetCompany: str | None = ""


class SkillItemPayload(BaseModel):
    id: str
    name: str
    status: str
    priority: str


class SaveSkillsPayload(BaseModel):
    skills: list[SkillItemPayload]


@router.get("/target")
def get_target_profile(user: dict = Depends(get_active_user)):
    return {
        "role": user["role"] or "Backend",
        "level": user["level"] or "Fresher",
        "targetCompany": user["target_company"] or "",
    }


@router.put("/target")
def save_target_profile(payload: TargetProfilePayload, user: dict = Depends(get_active_user)):
    with get_db() as conn:
        conn.execute(
            "UPDATE users SET role = ?, level = ?, target_company = ? WHERE id = ?",
            (payload.role.strip() or "Backend", payload.level.strip() or "Fresher", (payload.targetCompany or "").strip(), user["id"]),
        )
    return {
        "role": payload.role.strip() or "Backend",
        "level": payload.level.strip() or "Fresher",
        "targetCompany": (payload.targetCompany or "").strip(),
    }


MAX_CV_BYTES = 5 * 1024 * 1024


def extract_cv_text(filename: str, raw: bytes) -> str:
    """Extract plain text from a PDF / DOCX / TXT CV. Raises ValueError for unreadable files."""
    name = filename.lower()
    if name.endswith(".pdf"):
        if not raw.startswith(b"%PDF"):
            raise ValueError("Tệp không phải PDF hợp lệ.")
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(raw))
        if reader.is_encrypted:
            raise ValueError("CV PDF đang được đặt mật khẩu, vui lòng gỡ mật khẩu trước khi tải lên.")
        text = "\n".join((page.extract_text() or "") for page in reader.pages[:20])
    elif name.endswith(".docx"):
        if not raw.startswith(b"PK"):
            raise ValueError("Tệp không phải DOCX hợp lệ.")
        import docx

        document = docx.Document(io.BytesIO(raw))
        parts = [p.text for p in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        text = "\n".join(parts)
    elif name.endswith(".txt"):
        text = raw.decode("utf-8", errors="replace")
    else:
        raise ValueError("Định dạng CV không hợp lệ. Chỉ chấp nhận tệp .pdf, .docx hoặc .txt (UC03 · E1).")
    text = re.sub(r"[ \t]+", " ", text).strip()
    if len(text) < 20:
        raise ValueError("Không đọc được nội dung văn bản trong CV (có thể là ảnh scan).")
    return text


@router.post("/cv-jd/analyze")
async def analyze_cv_jd(
    cv: UploadFile | None = File(default=None),
    jd: str | None = Form(default=None),
    jdText: str | None = Form(default=None),
    role: str | None = Form(default=None),
    level: str | None = Form(default=None),
    user: dict = Depends(get_active_user),
):
    raw_jd = (jd or jdText or "").strip()
    cv_text = ""
    cv_name = None

    if cv is not None and cv.filename:
        cv_name = cv.filename
        raw_bytes = await cv.read(MAX_CV_BYTES + 1)
        if len(raw_bytes) > MAX_CV_BYTES:
            raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail="Dung lượng tệp CV vượt quá giới hạn 5 MB (UC03 · E1).")
        try:
            cv_text = extract_cv_text(cv.filename, raw_bytes)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Không đọc được tệp CV (tệp hỏng hoặc không đúng định dạng).") from exc

    if not raw_jd and not cv_text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Dán nội dung JD hoặc tải tệp CV trước khi phân tích.")
    if len(raw_jd) > 20000:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nội dung JD quá dài (tối đa 20.000 ký tự).")

    active_role = (role or user["role"] or "Backend").strip()
    active_level = (level or user["level"] or "Fresher").strip()

    try:
        result, meta = ai.analyze_context(cv_text, raw_jd, active_role, active_level)
    except llm.LLMError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Không phân tích được CV/JD: {exc}") from exc

    skills = [
        {"id": f"sk-{uuid.uuid4().hex[:8]}", "name": s["name"], "status": s["status"], "priority": s["priority"]}
        for s in result["skills"]
    ]
    analyzed_at = datetime.now(timezone.utc).isoformat()
    with get_db() as conn:
        conn.execute("DELETE FROM user_skills WHERE user_id = ?", (user["id"],))
        for sk in skills:
            conn.execute(
                "INSERT INTO user_skills (id, user_id, name, status, priority) VALUES (?, ?, ?, ?, ?)",
                (sk["id"], user["id"], sk["name"], sk["status"], sk["priority"]),
            )
        existing = conn.execute("SELECT * FROM user_contexts WHERE user_id = ?", (user["id"],)).fetchone()
        cv_enc = encrypt_text(cv_text) if cv_text else (existing["cv_text_enc"] if existing else None)
        cv_fn = cv_name or (existing["cv_filename"] if existing else None)
        jd_enc = encrypt_text(raw_jd) if raw_jd else (existing["jd_text_enc"] if existing else None)
        conn.execute(
            """
            INSERT INTO user_contexts (user_id, cv_filename, cv_text_enc, jd_text_enc, summary, source, analyzed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET cv_filename = excluded.cv_filename, cv_text_enc = excluded.cv_text_enc,
                jd_text_enc = excluded.jd_text_enc, summary = excluded.summary, source = excluded.source, analyzed_at = excluded.analyzed_at
            """,
            (user["id"], cv_fn, cv_enc, jd_enc, result["summary"], meta.get("source"), analyzed_at),
        )

    return {"skills": skills, "summary": result["summary"], "analyzedAt": analyzed_at, "source": meta.get("source")}


@router.get("/context")
def get_context(user: dict = Depends(get_active_user)):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM user_contexts WHERE user_id = ?", (user["id"],)).fetchone()
    if not row:
        return {"hasCv": False, "hasJd": False, "cvFilename": None, "summary": None, "analyzedAt": None}
    return {
        "hasCv": bool(row["cv_text_enc"]),
        "hasJd": bool(row["jd_text_enc"]),
        "cvFilename": row["cv_filename"],
        "summary": row["summary"],
        "analyzedAt": row["analyzed_at"],
    }


@router.delete("/context", status_code=status.HTTP_204_NO_CONTENT)
def delete_context(user: dict = Depends(get_active_user)):
    """Privacy: permanently remove stored CV/JD text and extracted skills."""
    with get_db() as conn:
        conn.execute("DELETE FROM user_contexts WHERE user_id = ?", (user["id"],))
        conn.execute("DELETE FROM user_skills WHERE user_id = ?", (user["id"],))


def load_user_context(user_id: str) -> str:
    """Decrypted CV/JD text for interview personalisation (never returned to clients)."""
    with get_db() as conn:
        row = conn.execute("SELECT cv_text_enc, jd_text_enc FROM user_contexts WHERE user_id = ?", (user_id,)).fetchone()
        skills = conn.execute("SELECT name, status, priority FROM user_skills WHERE user_id = ?", (user_id,)).fetchall()
    parts = []
    if skills:
        parts.append("Kỹ năng: " + "; ".join(f"{s['name']} ({s['status']}, {s['priority']})" for s in skills))
    if row:
        jd = decrypt_text(row["jd_text_enc"])
        cv = decrypt_text(row["cv_text_enc"])
        if jd:
            parts.append("JD:\n" + jd[:3000])
        if cv:
            parts.append("CV:\n" + cv[:3000])
    return "\n\n".join(parts)


@router.put("/skills")
def save_skills(payload: SaveSkillsPayload, user: dict = Depends(get_active_user)):
    with get_db() as conn:
        conn.execute("DELETE FROM user_skills WHERE user_id = ?", (user["id"],))
        for sk in payload.skills:
            conn.execute(
                "INSERT INTO user_skills (id, user_id, name, status, priority) VALUES (?, ?, ?, ?, ?)",
                (sk.id, user["id"], sk.name.strip(), sk.status, sk.priority),
            )
    return {"skills": [sk.model_dump() for sk in payload.skills]}
