"""UC14–UC18 – Báo cáo, chấm lại, lộ trình thích ứng, quản trị taxonomy & kiểm duyệt."""
from __future__ import annotations

import threading

import pytest

from app.routers import interview as interview_mod


@pytest.fixture
def report_for(client, monkeypatch):
    def fake_run(problem_id, language, code, mode):
        return {"mode": mode, "verdict": "WA", "tests": [{"name": "T", "status": "failed", "timeMs": 1, "memMb": 1.0}] * 5}

    monkeypatch.setattr(interview_mod, "run_suite", fake_run)

    def make(user):
        sid = client.post("/api/v1/interviews/sessions", json={"mode": "technical", "duration": 15, "difficulty": "easy"}, headers=user["headers"]).json()["sessionId"]
        client.post(f"/api/v1/interviews/sessions/{sid}/turns", json={"text": "Em dùng hash map để tra cứu phần bù trong O(1), tổng O(n)."}, headers=user["headers"])
        return interview_mod.finalize_core(sid, user["id"], reason="early-end", code="def twoSum(): pass", language="python")["reportId"]

    return make


def test_reevaluation_one_open_request_per_competency_and_admin_resolution(client, make_user, admin_headers, report_for):
    u = make_user()
    rid = report_for(u)
    rep = client.get(f"/api/v1/reports/{rid}", headers=u["headers"]).json()
    assert rep["correctness"]["score"] == 0.0
    url = f"/api/v1/reports/{rid}/reevaluations"
    short = client.post(url, json={"competencyId": "c-code", "reason": "sai"}, headers=u["headers"])
    assert short.status_code == 422
    first = client.post(url, json={"competencyId": "c-code", "reason": "Test 3 của em đúng khi chạy lại, nhờ kiểm tra giúp."}, headers=u["headers"])
    assert first.status_code == 201
    dup = client.post(url, json={"competencyId": "c-code", "reason": "Gửi lại lần nữa cho chắc chắn."}, headers=u["headers"])
    assert dup.status_code == 409
    assert client.post(url, json={"competencyId": "c-unknown", "reason": "không có mục này trong báo cáo"}, headers=u["headers"]).status_code == 404

    req_id = first.json()["requestId"]
    pending = client.get("/api/v1/admin/reevaluations", headers=admin_headers).json()
    assert any(p["id"] == req_id for p in pending)

    # Two admins decide concurrently: exactly one wins.
    codes = []

    def decide(score):
        r = client.post(f"/api/v1/admin/reevaluations/{req_id}/resolve",
                        json={"decision": "accepted", "resolution": "Đã kiểm tra lại log sandbox.", "newScore": score},
                        headers=admin_headers)
        codes.append(r.status_code)

    ts = [threading.Thread(target=decide, args=(s,)) for s in (6.0, 8.0)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(codes) == [200, 409]

    rep2 = client.get(f"/api/v1/reports/{rid}", headers=u["headers"]).json()
    code_comp = next(c for c in rep2["competencies"] if c["id"] == "c-code")
    assert code_comp["score"] in (6.0, 8.0) and code_comp["previousScore"] == 0.0
    assert code_comp["reevaluationStatus"] == "accepted"
    assert rep2["correctness"]["score"] == code_comp["score"]
    # After resolution a new, different request is allowed again.
    again = client.post(url, json={"competencyId": "c-code", "reason": "Có bằng chứng mới từ lần chạy khác."}, headers=u["headers"])
    assert again.status_code == 201


def test_pending_report_can_be_regraded(client, make_user, monkeypatch):
    from app import llm

    u = make_user()

    def failing(**_kw):
        raise llm.LLMError("provider down")

    monkeypatch.setattr(interview_mod.ai, "evaluate_interview", failing)
    sid = client.post("/api/v1/interviews/sessions", json={"mode": "hr", "duration": 15}, headers=u["headers"]).json()["sessionId"]
    client.post(f"/api/v1/interviews/sessions/{sid}/turns", json={"text": "I led a team project and improved latency by 30%."}, headers=u["headers"])
    rid = interview_mod.finalize_core(sid, u["id"], reason="early-end")["reportId"]
    rep = client.get(f"/api/v1/reports/{rid}", headers=u["headers"]).json()
    assert rep["status"] == "pending" and rep["overall"] is None
    assert rep["transcript"] and len(rep["transcript"]) == 3  # evidence preserved (AT07)
    assert "provider down" in rep["evaluation"]["pendingReason"]
    monkeypatch.undo()
    done = client.post(f"/api/v1/reports/{rid}/regrade", headers=u["headers"])
    assert done.status_code == 200 and done.json()["status"] == "done"
    assert client.post(f"/api/v1/reports/{rid}/regrade", headers=u["headers"]).status_code == 409


def test_roadmap_and_dashboard_are_per_user(client, make_user):
    a, b = make_user(), make_user()
    q = client.get("/api/v1/knowledge/topics/http/voice-session", headers=a["headers"]).json()["questions"][0]
    client.post("/api/v1/knowledge/voice/evaluate", json={"topicId": "http", "question": q, "transcript": "PUT idempotent vì gửi lại cho cùng kết quả."}, headers=a["headers"])
    ra = client.get("/api/v1/roadmap", headers=a["headers"]).json()
    rb = client.get("/api/v1/roadmap", headers=b["headers"]).json()
    assert ra["items"] and rb["items"]
    da = {c["name"]: c["mastery"] for c in client.get("/api/v1/dashboard", headers=a["headers"]).json()["competencies"]}
    db = {c["name"]: c["mastery"] for c in client.get("/api/v1/dashboard", headers=b["headers"]).json()["competencies"]}
    assert da["Mạng & HTTP"] > 0 and db["Mạng & HTTP"] == 0


def test_taxonomy_rules(client, make_user, admin_headers):
    dup = client.post("/api/v1/admin/taxonomy/nodes", json={"kind": "topic", "parentId": "db", "name": "indexing trong postgresql"}, headers=admin_headers)
    assert dup.status_code == 409
    new = client.post("/api/v1/admin/taxonomy/nodes", json={"kind": "topic", "parentId": "db", "name": "Replication"}, headers=admin_headers)
    assert new.status_code == 201
    assert client.delete(f"/api/v1/admin/taxonomy/nodes/{new.json()['id']}", headers=admin_headers).status_code == 204

    u = make_user()
    q = client.get("/api/v1/knowledge/topics/acid/voice-session", headers=u["headers"]).json()["questions"][0]
    client.post("/api/v1/knowledge/voice/evaluate", json={"topicId": "acid", "question": q, "transcript": "Atomicity nghĩa là tất cả hoặc không."}, headers=u["headers"])
    blocked = client.delete("/api/v1/admin/taxonomy/nodes/acid", headers=admin_headers)
    assert blocked.status_code == 409
    assert client.delete("/api/v1/admin/taxonomy/nodes/db", headers=admin_headers).status_code == 409
    disable = client.patch("/api/v1/admin/taxonomy/nodes/acid", json={"disabled": True}, headers=admin_headers)
    assert disable.status_code == 200
    tree = client.get("/api/v1/knowledge/tree", headers=u["headers"]).json()
    assert all(t["id"] != "acid" for d in tree for t in d["topics"])
    client.patch("/api/v1/admin/taxonomy/nodes/acid", json={"disabled": False}, headers=admin_headers)


def test_moderation_requires_fields_and_is_processed_once(client, admin_headers):
    queue = client.get("/api/v1/admin/moderation/queue", headers=admin_headers).json()
    item = next(i for i in queue if i["kind"] == "question")
    base = {"title": item["title"], "reference": item["reference"], "criteria": item["criteria"],
            "topic": item["topic"], "competency": item["competency"], "difficulty": item["difficulty"]}
    missing = client.post(f"/api/v1/admin/moderation/{item['id']}/approve", json={**base, "reference": " "}, headers=admin_headers)
    assert missing.status_code == 422
    regen = client.post(f"/api/v1/admin/moderation/{item['id']}/regenerate", headers=admin_headers)
    assert regen.status_code == 200 and regen.json()["revision"] == item["revision"] + 1
    ok = client.post(f"/api/v1/admin/moderation/{item['id']}/approve", json=base, headers=admin_headers)
    assert ok.status_code == 200
    again = client.post(f"/api/v1/admin/moderation/{item['id']}/approve", json=base, headers=admin_headers)
    assert again.status_code == 404
