"""BR3 / NFR02 / AT06 – Sandbox Docker thật: 4 ngôn ngữ, TLE, MLE, RE, CE, chặn mạng, rootfs chỉ đọc.

Chạy khi Docker daemon hoạt động và đã build image (`./sandbox/build-images.sh`); nếu không, bị skip.
"""
from __future__ import annotations

import pytest

from app import sandbox

_ok, _info = sandbox.docker_available()
_images = sandbox.images_status() if _ok else {}
pytestmark = [
    pytest.mark.docker,
    pytest.mark.skipif(not (_ok and all(_images.values())), reason=f"Docker sandbox unavailable: {_info} {_images}"),
]

TWO_SUM = {
    "python": "class Solution:\n    def twoSum(self, nums, target):\n        seen = {}\n        for i, x in enumerate(nums):\n            if target - x in seen:\n                return [seen[target - x], i]\n            seen[x] = i\n        return []\n",
    "javascript": "function twoSum(nums, target) {\n  const m = new Map();\n  for (let i = 0; i < nums.length; i++) {\n    if (m.has(target - nums[i])) return [m.get(target - nums[i]), i];\n    m.set(nums[i], i);\n  }\n  return [];\n}\n",
    "cpp": "class Solution {\npublic:\n  vector<int> twoSum(vector<int>& nums, int target) {\n    unordered_map<int,int> m;\n    for (int i = 0; i < (int)nums.size(); ++i) {\n      auto it = m.find(target - nums[i]);\n      if (it != m.end()) return {it->second, i};\n      m[nums[i]] = i;\n    }\n    return {};\n  }\n};\n",
    "java": "class Solution {\n  public int[] twoSum(int[] nums, int target) {\n    Map<Integer,Integer> m = new HashMap<>();\n    for (int i = 0; i < nums.length; i++) {\n      Integer j = m.get(target - nums[i]);\n      if (j != null) return new int[]{j, i};\n      m.put(nums[i], i);\n    }\n    return new int[0];\n  }\n}\n",
}

MERGE = {
    "cpp": "class Solution {\npublic:\n  vector<vector<int>> merge(vector<vector<int>>& v) {\n    sort(v.begin(), v.end());\n    vector<vector<int>> r;\n    for (auto& x : v) { if (r.empty() || r.back()[1] < x[0]) r.push_back(x); else r.back()[1] = max(r.back()[1], x[1]); }\n    return r;\n  }\n};\n",
    "java": "class Solution {\n  public int[][] merge(int[][] v) {\n    Arrays.sort(v, (a, b) -> a[0] - b[0]);\n    List<int[]> r = new ArrayList<>();\n    for (int[] x : v) { if (r.isEmpty() || r.get(r.size()-1)[1] < x[0]) r.add(x); else r.get(r.size()-1)[1] = Math.max(r.get(r.size()-1)[1], x[1]); }\n    return r.toArray(new int[0][]);\n  }\n}\n",
}

TOKEN_BUCKET = {
    "cpp": "class Solution {\npublic:\n  vector<bool> allowRequests(int cap, double rate, vector<double>& ts) {\n    double tok = cap, last = ts.empty() ? 0 : ts[0]; vector<bool> r;\n    for (double t : ts) { tok = min((double)cap, tok + (t - last) * rate); last = t; if (tok >= 1) { tok -= 1; r.push_back(true); } else r.push_back(false); }\n    return r;\n  }\n};\n",
    "java": "class Solution {\n  public boolean[] allowRequests(int cap, double rate, double[] ts) {\n    double tok = cap, last = ts.length > 0 ? ts[0] : 0; boolean[] r = new boolean[ts.length];\n    for (int i = 0; i < ts.length; i++) { tok = Math.min(cap, tok + (ts[i] - last) * rate); last = ts[i]; if (tok >= 1) { tok -= 1; r[i] = true; } }\n    return r;\n  }\n}\n",
}


@pytest.mark.parametrize("lang", ["python", "javascript", "cpp", "java"])
def test_accepted_in_all_languages(lang):
    res = sandbox.run_suite("001", lang, TWO_SUM[lang], "submit")
    assert res["verdict"] == "AC", res
    assert len(res["tests"]) == 5 and all(t["status"] == "passed" for t in res["tests"])
    assert all("detail" not in t or "4998" not in t["detail"] for t in res["tests"] if t["hidden"])


@pytest.mark.parametrize("lang", ["cpp", "java"])
def test_nested_and_bool_array_types(lang):
    assert sandbox.run_suite("004", lang, MERGE[lang], "submit")["verdict"] == "AC"
    assert sandbox.run_suite("006", lang, TOKEN_BUCKET[lang], "submit")["verdict"] == "AC"


def test_wrong_answer_hides_hidden_test_data():
    code = "class Solution:\n    def twoSum(self, nums, target):\n        return [0, 1]\n"
    res = sandbox.run_suite("001", "python", code, "submit")
    assert res["verdict"] == "WA"
    hidden_failed = [t for t in res["tests"] if t["hidden"] and t["status"] == "failed"]
    assert hidden_failed and all("Kỳ vọng" not in t.get("detail", "") for t in hidden_failed)


@pytest.mark.parametrize("lang,code", [
    ("python", "class Solution:\n    def twoSum(self, nums, target):\n        while True:\n            pass\n"),
    ("javascript", "function twoSum(nums, target) { while (true) {} }\n"),
    ("cpp", "class Solution { public: vector<int> twoSum(vector<int>& n, int t) { volatile long x = 0; while (true) { x++; } } };\n"),
])
def test_infinite_loop_is_time_limited(lang, code):
    res = sandbox.run_suite("001", lang, code, "run")
    assert res["verdict"] == "TLE", res
    assert res["tests"][0]["status"] == "tle"


def test_memory_bomb_is_memory_limited():
    code = "class Solution:\n    def twoSum(self, nums, target):\n        a = []\n        while True:\n            a.append(bytearray(10 * 1024 * 1024))\n"
    res = sandbox.run_suite("001", "python", code, "run")
    assert res["verdict"] == "MLE", res


def test_runtime_error_and_compile_error():
    re_res = sandbox.run_suite("001", "python", "class Solution:\n    def twoSum(self, nums, target):\n        return nums[100]\n", "run")
    assert re_res["verdict"] == "RE" and "IndexError" in re_res["tests"][0]["detail"]
    ce = sandbox.run_suite("001", "cpp", "class Solution { public: vector<int> twoSum(vector<int>& n, int t) { return n } };", "run")
    assert ce["verdict"] == "CE" and "error" in ce["note"].lower()


def test_network_is_blocked():
    code = (
        "import socket\n"
        "print('connecting')\n"
        "s = socket.create_connection(('1.1.1.1', 80), timeout=2)\n"
        "print('NETWORK_OK')\n"
    )
    res = sandbox.run_suite("sandbox", "python", code, "run")
    assert res["tests"][0]["status"] == "re"
    assert "NETWORK_OK" not in res["tests"][0].get("detail", "")


def test_root_filesystem_is_read_only_and_tmp_is_capped():
    code = (
        "import os\n"
        "try:\n    open('/etc/pwned', 'w').write('x'); print('ROOT_WRITE_OK')\nexcept OSError as e:\n    print('root denied', e.errno)\n"
        "try:\n    open('/tmp/big', 'wb').write(b'0' * (80 * 1024 * 1024)); print('TMP_BIG_OK')\nexcept OSError as e:\n    print('tmp denied', e.errno)\n"
        "print('uid', os.getuid())\n"
    )
    res = sandbox.run_suite("sandbox", "python", code, "run")
    out = res["tests"][0].get("detail", "")
    assert "ROOT_WRITE_OK" not in out and "TMP_BIG_OK" not in out
    assert "uid 65534" in out


def test_fork_bomb_is_contained():
    code = "import os\nwhile True:\n    try:\n        os.fork()\n    except OSError:\n        pass\n"
    res = sandbox.run_suite("sandbox", "python", code, "run")
    assert res["tests"][0]["status"] in ("tle", "re", "mle")
    # API host is still healthy afterwards: a normal run works.
    assert sandbox.run_suite("001", "python", TWO_SUM["python"], "run")["verdict"] == "AC"
