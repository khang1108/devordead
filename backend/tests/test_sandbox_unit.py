"""Sandbox – sinh harness và phân tích kết quả (không cần Docker)."""
from __future__ import annotations

import json

import pytest

from app import sandbox


def test_hidden_tests_only_in_submit_mode():
    run = sandbox.suite_cases("001", "run")
    sub = sandbox.suite_cases("001", "submit")
    assert all(not c["hidden"] for c in run) and len(run) == 2
    assert len(sub) == 5 and sum(c["hidden"] for c in sub) == 3


def test_cpp_and_java_literals():
    assert sandbox._cpp_literal([[1, 3], [2, 6]], "int[][]") == "std::vector<std::vector<int>>{std::vector<int>{1,3},std::vector<int>{2,6}}"
    assert sandbox._cpp_literal('a"b', "string") == 'std::string("a\\"b")'
    assert sandbox._java_literal([True, False], "bool[]") == "new boolean[]{true,false}"
    assert sandbox._java_literal([0, 1], "double[]") == "new double[]{0.0,1.0}"
    with pytest.raises(ValueError):
        sandbox._cpp_literal(1, "map")


def test_expected_outputs_never_enter_the_harness():
    cases = sandbox.suite_cases("001", "submit")
    marker = "__DOD_x__"
    for src in (
        sandbox._cpp_harness("class Solution{};", "twoSum", sandbox.TEST_SUITES["001"]["sig"], cases, marker),
        sandbox._java_harness("class Solution{}", "twoSum", sandbox.TEST_SUITES["001"]["sig"], cases, marker),
    ):
        assert "4998, 4999" not in src and "{4998,4999}" not in src


def test_java_public_solution_class_is_demoted():
    src = sandbox._java_harness("public class Solution { }", "isValid", sandbox.TEST_SUITES["002"]["sig"], sandbox.suite_cases("002", "run"), "M")
    assert "public class Solution" not in src and "public class Main" in src


def test_parse_cases_ignores_spoofed_or_garbage_lines():
    marker = "__DOD_abc__"
    body = "\n".join([
        "random user print",
        marker + json.dumps({"i": 0, "ok": True, "value": [0, 1], "timeMs": 2}),
        marker + "{not json",
        marker + json.dumps({"i": 0, "ok": True, "value": [9, 9], "timeMs": 2}),  # duplicate index ignored
        "__DOD_other__" + json.dumps({"i": 1, "ok": True, "value": [1, 2]}),      # wrong nonce ignored
    ])
    res, fatal = sandbox._parse_cases(body, marker)
    assert fatal is None and list(res) == [0] and res[0]["value"] == [0, 1]


def test_unavailable_docker_raises(monkeypatch):
    monkeypatch.setattr(sandbox, "docker_available", lambda: (False, "Docker daemon chưa chạy"))
    with pytest.raises(sandbox.SandboxUnavailable):
        sandbox.run_suite("001", "python", "x", "run")


def test_rejects_unknown_language_and_huge_code():
    with pytest.raises(ValueError):
        sandbox.run_suite("001", "ruby", "x", "run")
    with pytest.raises(ValueError):
        sandbox.run_suite("001", "python", "x" * (70 * 1024), "run")


def test_coding_api_returns_503_when_sandbox_is_down(client, make_user, monkeypatch):
    monkeypatch.setattr(sandbox, "docker_available", lambda: (False, "Docker daemon chưa chạy"))
    u = make_user()
    r = client.post("/api/v1/problems/001/run", json={"language": "python", "code": "print(1)"}, headers=u["headers"])
    assert r.status_code == 503
