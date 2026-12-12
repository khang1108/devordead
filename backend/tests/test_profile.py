"""UC02/UC03 – Hồ sơ mục tiêu, phân tích CV/JD, mã hóa dữ liệu lưu trữ."""
from __future__ import annotations

import io
import sqlite3

from app import config


def _docx_bytes(lines: list[str]) -> bytes:
    import docx

    d = docx.Document()
    for line in lines:
        d.add_paragraph(line)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


CV_LINES = [
    "Nguyen Van A - Software Engineer Intern",
    "Kinh nghiệm: xây dựng REST API bằng Python FastAPI, PostgreSQL, Docker.",
    "Dự án: hệ thống đặt vé dùng React và Redis cache.",
]
JD = "Backend Fresher: yêu cầu Python, PostgreSQL, REST API, Docker; ưu tiên Kubernetes và AWS."


def test_cv_docx_and_jd_are_parsed_into_skills(client, make_user):
    u = make_user()
    res = client.post(
        "/api/v1/profile/cv-jd/analyze",
        files={"cv": ("cv.docx", _docx_bytes(CV_LINES), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        data={"jd": JD, "role": "Backend", "level": "Fresher"},
        headers=u["headers"],
    )
    assert res.status_code == 200, res.text
    body = res.json()
    skills = {s["name"]: s for s in body["skills"]}
    assert skills["Python"]["status"] == "matched" and skills["Python"]["priority"] == "required"
    assert skills["Kubernetes"]["status"] == "missing"
    assert body["source"] == "heuristic"  # no LLM credentials in tests


def test_cv_text_is_encrypted_at_rest_and_deletable(client, make_user):
    u = make_user()
    client.post(
        "/api/v1/profile/cv-jd/analyze",
        files={"cv": ("cv.txt", "\n".join(CV_LINES).encode(), "text/plain")},
        data={"jd": JD},
        headers=u["headers"],
    )
    conn = sqlite3.connect(config.DB_PATH)
    row = conn.execute("SELECT cv_text_enc, jd_text_enc FROM user_contexts WHERE user_id = ?", (u["id"],)).fetchone()
    conn.close()
    assert row and row[0] and "FastAPI" not in row[0] and "PostgreSQL" not in row[1]
    ctx = client.get("/api/v1/profile/context", headers=u["headers"]).json()
    assert ctx["hasCv"] and ctx["hasJd"]
    assert client.delete("/api/v1/profile/context", headers=u["headers"]).status_code == 204
    assert client.get("/api/v1/profile/context", headers=u["headers"]).json()["hasCv"] is False


def test_cv_rejects_bad_format_fake_pdf_and_oversize(client, make_user):
    u = make_user()
    bad_ext = client.post("/api/v1/profile/cv-jd/analyze", files={"cv": ("cv.exe", b"MZ....", "application/octet-stream")}, headers=u["headers"])
    assert bad_ext.status_code == 400
    fake_pdf = client.post("/api/v1/profile/cv-jd/analyze", files={"cv": ("cv.pdf", b"not a pdf at all", "application/pdf")}, headers=u["headers"])
    assert fake_pdf.status_code == 400
    big = client.post(
        "/api/v1/profile/cv-jd/analyze",
        files={"cv": ("cv.txt", b"a" * (5 * 1024 * 1024 + 10), "text/plain")},
        headers=u["headers"],
    )
    assert big.status_code == 413
    empty = client.post("/api/v1/profile/cv-jd/analyze", data={}, headers=u["headers"])
    assert empty.status_code == 400


def test_target_profile_round_trip(client, make_user):
    u = make_user()
    r = client.put("/api/v1/profile/target", json={"role": "Frontend", "level": "Junior", "targetCompany": "ACME"}, headers=u["headers"])
    assert r.status_code == 200
    assert client.get("/api/v1/profile/target", headers=u["headers"]).json() == {"role": "Frontend", "level": "Junior", "targetCompany": "ACME"}
