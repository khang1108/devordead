"""AT16 – Phân quyền: API yêu cầu đăng nhập, API admin chỉ cho admin, dữ liệu theo chủ sở hữu."""
from __future__ import annotations

import pytest

PROTECTED = [
    ("get", "/api/v1/dashboard"),
    ("get", "/api/v1/problems"),
    ("get", "/api/v1/knowledge/tree"),
    ("get", "/api/v1/reports"),
    ("get", "/api/v1/roadmap"),
    ("get", "/api/v1/profile/target"),
    ("post", "/api/v1/interviews/sessions"),
]

ADMIN_ONLY = [
    ("get", "/api/v1/admin/taxonomy"),
    ("get", "/api/v1/admin/moderation/queue"),
    ("get", "/api/v1/admin/reevaluations"),
    ("delete", "/api/v1/admin/taxonomy/nodes/indexing"),
]


@pytest.mark.parametrize("method,path", PROTECTED)
def test_anonymous_requests_are_rejected(client, method, path):
    res = getattr(client, method)(path, **({"json": {"mode": "hr"}} if method == "post" else {}))
    assert res.status_code == 401


@pytest.mark.parametrize("method,path", ADMIN_ONLY)
def test_candidate_cannot_call_admin_api(client, make_user, method, path):
    u = make_user()
    assert getattr(client, method)(path, headers=u["headers"]).status_code == 403


def test_admin_can_call_admin_api(client, admin_headers):
    assert client.get("/api/v1/admin/taxonomy", headers=admin_headers).status_code == 200


def test_user_cannot_touch_another_users_session_or_report(client, make_user):
    a, b = make_user("alice"), make_user("bob")
    ses = client.post("/api/v1/interviews/sessions", json={"mode": "hr", "duration": 15}, headers=a["headers"]).json()
    sid = ses["sessionId"]
    assert client.get(f"/api/v1/interviews/sessions/{sid}", headers=b["headers"]).status_code == 404
    assert client.post(f"/api/v1/interviews/sessions/{sid}/turns", json={"text": "hi"}, headers=b["headers"]).status_code == 404
    assert client.post(f"/api/v1/interviews/sessions/{sid}/finalize", json={}, headers=b["headers"]).status_code == 404
    fin = client.post(f"/api/v1/interviews/sessions/{sid}/finalize", json={}, headers=a["headers"]).json()
    assert client.get(f"/api/v1/reports/{fin['reportId']}", headers=b["headers"]).status_code == 404
    assert client.get(f"/api/v1/reports/{fin['reportId']}", headers=a["headers"]).status_code == 200


def test_websocket_requires_owner_token(client, make_user):
    a, b = make_user(), make_user()
    sid = client.post("/api/v1/interviews/sessions", json={"mode": "hr", "duration": 15}, headers=a["headers"]).json()["sessionId"]
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/ws/interviews/sessions/{sid}") as ws:
            ws.receive_json()
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/ws/interviews/sessions/{sid}?token={b['token']}") as ws:
            ws.receive_json()
    with client.websocket_connect(f"/ws/interviews/sessions/{sid}?token={a['token']}") as ws:
        msg = ws.receive_json()
        assert msg["type"] == "tick" and 0 < msg["remainingSec"] <= 15 * 60
    client.post(f"/api/v1/interviews/sessions/{sid}/finalize", json={}, headers=a["headers"])
