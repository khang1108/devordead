"""UC10–UC13 – Phiên phỏng vấn: cấu hình, hard-stop (BR1), chốt phiên idempotent, BR2."""
from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timedelta, timezone

import pytest

from app import config
from app.routers import interview as interview_mod


def _db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _expire(session_id: str, seconds_ago: int) -> None:
    conn = _db()
    past = (datetime.now(timezone.utc) - timedelta(seconds=seconds_ago)).isoformat()
    conn.execute("UPDATE interview_sessions SET deadline_at = ? WHERE id = ?", (past, session_id))
    conn.commit()
    conn.close()


@pytest.fixture
def fake_sandbox(monkeypatch):
    """Deterministic sandbox for interview tests: code containing 'CORRECT' passes all 5 tests."""
    calls = []

    def fake_run(problem_id, language, code, mode):
        calls.append(code)
        ok = "CORRECT" in code
        tests = [{"name": f"T{i}", "status": "passed" if ok else "failed", "timeMs": 1, "memMb": 10.0} for i in range(5)]
        return {"mode": mode, "verdict": "AC" if ok else "WA", "tests": tests, "summary": "", "tone": "success"}

    monkeypatch.setattr(interview_mod, "run_suite", fake_run)
    return calls


def test_session_config_is_validated_and_fixed_by_server(client, make_user):
    u = make_user()
    bad = client.post("/api/v1/interviews/sessions", json={"mode": "technical", "duration": 20}, headers=u["headers"])
    assert bad.status_code == 422
    ses = client.post("/api/v1/interviews/sessions", json={"mode": "technical", "duration": 30, "difficulty": "easy"}, headers=u["headers"]).json()
    assert ses["problemId"] in ("001", "002")
    started = datetime.fromisoformat(ses["startedAt"])
    deadline = datetime.fromisoformat(ses["deadlineAt"])
    assert deadline - started == timedelta(minutes=30)
    # only one active session at a time
    again = client.post("/api/v1/interviews/sessions", json={"mode": "hr", "duration": 15}, headers=u["headers"])
    assert again.status_code == 409
    client.post(f"/api/v1/interviews/sessions/{ses['sessionId']}/finalize", json={}, headers=u["headers"])


def test_turns_are_persisted_and_star_tracked_for_hr(client, make_user):
    u = make_user()
    sid = client.post("/api/v1/interviews/sessions", json={"mode": "hr", "duration": 15}, headers=u["headers"]).json()["sessionId"]
    r = client.post(
        f"/api/v1/interviews/sessions/{sid}/turns",
        json={"text": "In my internship project I was responsible for the API, I implemented caching and the result was 40% faster responses.", "inputSource": "speech"},
        headers=u["headers"],
    )
    assert r.status_code == 200
    body = r.json()
    assert body["reply"]["who"] == "ai" and body["starCovered"] == {"S": True, "T": True, "A": True, "R": True}
    state = client.get(f"/api/v1/interviews/sessions/{sid}", headers=u["headers"]).json()
    assert [t["who"] for t in state["turns"]] == ["ai", "you", "ai"]
    assert state["turns"][1]["source"] == "speech"
    client.post(f"/api/v1/interviews/sessions/{sid}/finalize", json={}, headers=u["headers"])


def test_hard_stop_rejects_turns_and_code_after_deadline(client, make_user, fake_sandbox):
    u = make_user()
    sid = client.post("/api/v1/interviews/sessions", json={"mode": "technical", "duration": 15, "difficulty": "easy"}, headers=u["headers"]).json()["sessionId"]
    ack = client.put(f"/api/v1/interviews/sessions/{sid}/code", json={"code": "def f(): return 'CORRECT'", "language": "python"}, headers=u["headers"])
    assert ack.status_code == 200
    _expire(sid, seconds_ago=5)
    assert client.post(f"/api/v1/interviews/sessions/{sid}/turns", json={"text": "late"}, headers=u["headers"]).status_code == 409
    assert client.put(f"/api/v1/interviews/sessions/{sid}/code", json={"code": "x", "language": "python"}, headers=u["headers"]).status_code == 409
    assert client.post(f"/api/v1/interviews/sessions/{sid}/hint", headers=u["headers"]).status_code == 409


def test_late_code_after_grace_is_ignored_and_last_ack_is_graded(client, make_user, fake_sandbox):
    u = make_user()
    sid = client.post("/api/v1/interviews/sessions", json={"mode": "technical", "duration": 15, "difficulty": "easy"}, headers=u["headers"]).json()["sessionId"]
    client.put(f"/api/v1/interviews/sessions/{sid}/code", json={"code": "# CORRECT solution", "language": "python"}, headers=u["headers"])
    _expire(sid, seconds_ago=config.INTERVIEW_GRACE_SEC + 30)
    interview_mod.finalize_core(sid, u["id"], reason="early-end", code="# wrong code typed after hard-stop", language="python")
    conn = _db()
    ses = conn.execute("SELECT * FROM interview_sessions WHERE id = ?", (sid,)).fetchone()
    rep = conn.execute("SELECT * FROM reports WHERE id = ?", (ses["report_id"],)).fetchone()
    conn.close()
    assert ses["end_reason"] == "hard-stop"
    assert rep["code_snapshot"] == "# CORRECT solution"
    assert fake_sandbox[-1] == "# CORRECT solution"


def test_concurrent_finalize_produces_exactly_one_report(client, make_user, fake_sandbox):
    u = make_user()
    sid = client.post("/api/v1/interviews/sessions", json={"mode": "technical", "duration": 15, "difficulty": "easy"}, headers=u["headers"]).json()["sessionId"]
    results, errors = [], []

    def worker():
        try:
            results.append(interview_mod.finalize_core(sid, u["id"], reason="hard-stop"))
        except Exception as exc:  # pragma: no cover
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert not errors
    assert len({r["reportId"] for r in results}) == 1
    assert sum(1 for r in results if not r["alreadyFinalized"]) == 1
    conn = _db()
    n = conn.execute("SELECT COUNT(*) FROM reports WHERE session_id = ?", (sid,)).fetchone()[0]
    conn.close()
    assert n == 1
    # HTTP finalize after the fact is idempotent too
    again = client.post(f"/api/v1/interviews/sessions/{sid}/finalize", json={}, headers=u["headers"]).json()
    assert again["reportId"] == results[0]["reportId"] and again["alreadyFinalized"]


def test_correctness_and_reasoning_are_scored_independently(client, make_user, fake_sandbox):
    """BR2: correct code with no explanation keeps full correctness but no reasoning credit."""
    u = make_user()
    sid = client.post("/api/v1/interviews/sessions", json={"mode": "technical", "duration": 15, "difficulty": "easy"}, headers=u["headers"]).json()["sessionId"]
    interview_mod.finalize_core(sid, u["id"], reason="early-end", code="# CORRECT", language="python")
    rid = client.get(f"/api/v1/interviews/sessions/{sid}", headers=u["headers"]).json()["reportId"]
    rep = client.get(f"/api/v1/reports/{rid}", headers=u["headers"]).json()
    assert rep["status"] == "done"
    assert rep["correctness"]["score"] == 10.0 and rep["correctness"]["passed"] == 5
    assert rep["reasoning"]["score"] is None  # no spoken answers → "Chưa đủ dữ liệu", not 0
    assert rep["overall"] == 10.0  # only available component counts; missing evidence is not a zero


def test_client_reported_test_results_are_ignored(client, make_user, fake_sandbox):
    u = make_user()
    sid = client.post("/api/v1/interviews/sessions", json={"mode": "technical", "duration": 15, "difficulty": "easy"}, headers=u["headers"]).json()["sessionId"]
    forged = {"reason": "early-end", "code": "# wrong", "language": "python",
              "sandboxResult": {"tests": [{"status": "passed"}] * 5}}
    client.post(f"/api/v1/interviews/sessions/{sid}/finalize", json=forged, headers=u["headers"])
    rid = client.get(f"/api/v1/interviews/sessions/{sid}", headers=u["headers"]).json()["reportId"]
    import time
    for _ in range(50):
        rep = client.get(f"/api/v1/reports/{rid}", headers=u["headers"]).json()
        if rep["status"] == "done":
            break
        time.sleep(0.1)
    assert rep["correctness"]["passed"] == 0


def test_sweeper_closes_expired_sessions(client, make_user, fake_sandbox):
    u = make_user()
    sid = client.post("/api/v1/interviews/sessions", json={"mode": "hr", "duration": 15}, headers=u["headers"]).json()["sessionId"]
    _expire(sid, seconds_ago=config.INTERVIEW_GRACE_SEC + 60)
    assert interview_mod.sweep_expired_sessions() >= 1
    state = client.get(f"/api/v1/interviews/sessions/{sid}", headers=u["headers"]).json()
    assert state["status"] == "finalized" and state["reportId"]
