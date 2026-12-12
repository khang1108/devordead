"""UC07 – problem bank: approved items only (BR4), per-user status, hidden tests never exposed (BR3)."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from app import sandbox
from app.database import get_db


def _add_submission(user_id: str, problem_id: str, verdict: str) -> None:
    with get_db() as conn:
        conn.execute(
            "INSERT INTO submissions (id, user_id, problem_id, language, code, mode, verdict, passed, total, time_ms, mem_mb,"
            " result_json, created_at) VALUES (?, ?, ?, 'python', 'pass', 'submit', ?, 0, 5, 1, 1.0, '{}', ?)",
            (uuid.uuid4().hex, user_id, problem_id, verdict, datetime.now(timezone.utc).isoformat()),
        )


def test_catalog_lists_only_approved_runnable_problems_without_hidden_tests(client, make_user):
    user = make_user()
    problems = client.get("/api/v1/problems", headers=user["headers"]).json()
    assert len(problems) >= 6

    raw = json.dumps(problems, ensure_ascii=False)
    for p in problems:
        assert p["approvedAt"], p["id"]  # BR4: only the admin-approved official bank
        suite = sandbox.TEST_SUITES[p["id"]]  # every listed problem can actually be graded
        assert p["tests"] == len(suite["sample"]) + len(suite["hidden"])
        assert p["status"] == "todo"
        for hidden in suite["hidden"]:
            assert hidden["name"] not in raw  # BR3: hidden cases stay on the server


def test_status_is_tracked_per_user(client, make_user):
    a, b = make_user("a"), make_user("b")
    _add_submission(a["id"], "001", "Wrong Answer")
    _add_submission(a["id"], "002", "Wrong Answer")
    _add_submission(a["id"], "002", "Accepted")
    _add_submission(a["id"], "002", "Time Limit Exceeded")  # a later failure does not undo "solved"

    status_a = {p["id"]: p["status"] for p in client.get("/api/v1/problems", headers=a["headers"]).json()}
    status_b = {p["id"]: p["status"] for p in client.get("/api/v1/problems", headers=b["headers"]).json()}
    assert status_a["001"] == "attempted" and status_a["002"] == "solved"
    assert status_b["001"] == "todo" and status_b["002"] == "todo"


def test_problem_detail_by_id_or_slug(client, make_user):
    user = make_user()
    by_id = client.get("/api/v1/problems/001", headers=user["headers"]).json()
    by_slug = client.get(f"/api/v1/problems/{by_id['slug']}", headers=user["headers"]).json()
    assert by_id == by_slug
    assert set(by_id["starter"]) >= {"python", "javascript", "cpp", "java"}
    assert client.get("/api/v1/problems/999", headers=user["headers"]).status_code == 404
