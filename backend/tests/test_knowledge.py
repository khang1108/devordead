"""UC04–UC06 – Kho tri thức, luyện trả lời bằng giọng nói, năng lực theo từng người dùng (AT02)."""
from __future__ import annotations


def _topic(tree, topic_id):
    for d in tree:
        for t in d["topics"]:
            if t["id"] == topic_id:
                return t
    return None


def test_tree_filters_by_role_and_level(client, make_user):
    u = make_user()
    full = client.get("/api/v1/knowledge/tree", headers=u["headers"]).json()
    assert _topic(full, "cache") is not None  # Junior-level System Design topic
    intern = client.get("/api/v1/knowledge/tree?level=Intern", headers=u["headers"]).json()
    assert _topic(intern, "cache") is None and _topic(intern, "complexity") is not None
    mobile = client.get("/api/v1/knowledge/tree?role=Mobile", headers=u["headers"]).json()
    assert _topic(mobile, "proc") is not None and _topic(mobile, "indexing") is None


def test_voice_answer_is_scored_and_only_updates_that_users_mastery(client, make_user):
    a, b = make_user("a"), make_user("b")
    session = client.get("/api/v1/knowledge/topics/indexing/voice-session", headers=a["headers"]).json()
    q = session["questions"][0]
    res = client.post(
        "/api/v1/knowledge/voice/evaluate",
        json={"topicId": "indexing", "question": q, "inputSource": "speech",
              "transcript": "B-Tree index giữ khóa đã sắp xếp nên tìm kiếm O(log n); composite index dùng được khi lọc theo cột đầu."},
        headers=a["headers"],
    )
    assert res.status_code == 200, res.text
    fb = res.json()["feedback"]
    assert 0 <= fb["score"] <= 10 and fb["followUp"] and fb["source"] == "heuristic"
    assert res.json()["inputSource"] == "speech"

    ta = _topic(client.get("/api/v1/knowledge/tree", headers=a["headers"]).json(), "indexing")
    tb = _topic(client.get("/api/v1/knowledge/tree", headers=b["headers"]).json(), "indexing")
    assert ta["practiced"] == 1 and any(c["mastery"] > 0 for c in ta["competencies"])
    assert tb["practiced"] == 0 and all(c["mastery"] == 0 for c in tb["competencies"])
    assert len(client.get("/api/v1/knowledge/voice/attempts", headers=b["headers"]).json()) == 0
    assert len(client.get("/api/v1/knowledge/voice/attempts", headers=a["headers"]).json()) == 1


def test_voice_rejects_empty_answer_and_unknown_topic(client, make_user):
    u = make_user()
    empty = client.post("/api/v1/knowledge/voice/evaluate", json={"topicId": "indexing", "question": "q", "transcript": "  "}, headers=u["headers"])
    assert empty.status_code == 400
    unknown = client.post("/api/v1/knowledge/voice/evaluate", json={"topicId": "nope", "question": "q", "transcript": "abc"}, headers=u["headers"])
    assert unknown.status_code == 404
