"""Zero-trust code execution sandbox (BR3 / NFR02).

Every submission runs inside a throw-away Docker container with:
  * no network (`--network none`), read-only root filesystem, 50 MB `/tmp` tmpfs;
  * 1 CPU, 256 MB RAM (swap disabled), 64 PIDs, all capabilities dropped, `no-new-privileges`;
  * an unprivileged user (65534:65534);
  * a per-test-case time limit (default 3 s) and a hard wall-clock limit for the container.

Compiled languages (C++, Java) are compiled in a separate network-less container so compiler
memory does not count against the 256 MB runtime limit; the runtime container then mounts the
artifacts read-only. Expected outputs never enter the container: the harness only reports the
values returned by the candidate's function and the comparison happens on the host.

There is intentionally no fallback to running code directly on the API host.
"""
from __future__ import annotations

import json
import logging
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import config

log = logging.getLogger("devordead.sandbox")

SUPPORTED_LANGUAGES = ("python", "javascript", "cpp", "java")
WORK_ROOT = config.BASE_DIR / "data" / "sandbox-work"


class SandboxUnavailable(RuntimeError):
    """Docker daemon or sandbox images are not available."""


# ---------------------------------------------------------------------------------------------
# Official test suites (Admin-approved, BR4). `sig` drives C++/Java harness generation.
# Types: int, double, bool, string, int[], int[][], double[], bool[]
# ---------------------------------------------------------------------------------------------
TEST_SUITES: dict[str, dict[str, Any]] = {
    "001": {
        "fn": "twoSum",
        "sig": {"params": [("nums", "int[]"), ("target", "int")], "ret": "int[]"},
        "compare": "set_indices",
        "sample": [
            {"name": "Test 1 (mẫu)", "args": [[2, 7, 11, 15], 9], "expected": [0, 1], "detail": "nums=[2,7,11,15], target=9"},
            {"name": "Test 2 (mẫu)", "args": [[3, 2, 4], 6], "expected": [1, 2], "detail": "nums=[3,2,4], target=6"},
        ],
        "hidden": [
            {"name": "Test 3 (trùng giá trị)", "args": [[3, 3], 6], "expected": [0, 1]},
            {"name": "Test 4 (số âm)", "args": [[-3, 4, 3, 90], 0], "expected": [0, 2]},
            {"name": "Test 5 (n = 5.000)", "args": [list(range(5000)), 9997], "expected": [4998, 4999]},
        ],
    },
    "002": {
        "fn": "isValid",
        "sig": {"params": [("s", "string")], "ret": "bool"},
        "compare": "exact",
        "sample": [
            {"name": "Test 1 (mẫu)", "args": ["()[]{}"], "expected": True, "detail": 's="()[]{}"'},
            {"name": "Test 2 (mẫu)", "args": ["(]"], "expected": False, "detail": 's="(]"'},
        ],
        "hidden": [
            {"name": "Test 3 (lồng nhau)", "args": ["({[]})"], "expected": True},
            {"name": "Test 4 (ngoặc lẻ)", "args": ["((("], "expected": False},
            {"name": "Test 5 (đóng trước mở)", "args": ["]["], "expected": False},
        ],
    },
    "003": {
        "fn": "lengthOfLongestSubstring",
        "sig": {"params": [("s", "string")], "ret": "int"},
        "compare": "exact",
        "sample": [
            {"name": "Test 1 (mẫu)", "args": ["abcabcbb"], "expected": 3, "detail": 's="abcabcbb"'},
            {"name": "Test 2 (mẫu)", "args": ["bbbbb"], "expected": 1, "detail": 's="bbbbb"'},
        ],
        "hidden": [
            {"name": "Test 3", "args": ["pwwkew"], "expected": 3},
            {"name": "Test 4 (chuỗi rỗng)", "args": [""], "expected": 0},
            {"name": "Test 5 (không lặp)", "args": ["abcdefg"], "expected": 7},
        ],
    },
    "004": {
        "fn": "merge",
        "sig": {"params": [("intervals", "int[][]")], "ret": "int[][]"},
        "compare": "exact",
        "sample": [
            {"name": "Test 1 (mẫu)", "args": [[[1, 3], [2, 6], [8, 10], [15, 18]]], "expected": [[1, 6], [8, 10], [15, 18]]},
            {"name": "Test 2 (mẫu)", "args": [[[1, 4], [4, 5]]], "expected": [[1, 5]]},
        ],
        "hidden": [
            {"name": "Test 3 (chưa sắp xếp)", "args": [[[4, 7], [1, 4]]], "expected": [[1, 7]]},
            {"name": "Test 4 (lồng hoàn toàn)", "args": [[[1, 10], [2, 5], [6, 8]]], "expected": [[1, 10]]},
            {"name": "Test 5 (1 khoảng)", "args": [[[5, 5]]], "expected": [[5, 5]]},
        ],
    },
    "005": {
        "fn": "topKFrequent",
        "sig": {"params": [("nums", "int[]"), ("k", "int")], "ret": "int[]"},
        "compare": "set_eq",
        "sample": [
            {"name": "Test 1 (mẫu)", "args": [[1, 1, 1, 2, 2, 3], 2], "expected": [1, 2]},
            {"name": "Test 2 (mẫu)", "args": [[1], 1], "expected": [1]},
        ],
        "hidden": [
            {"name": "Test 3 (số âm)", "args": [[-1, -1, 2, 2, 2, 3], 2], "expected": [2, -1]},
            {"name": "Test 4", "args": [[4, 1, -1, 2, -1, 2, 3], 2], "expected": [-1, 2]},
            {"name": "Test 5", "args": [[5, 5, 5, 6, 6, 7], 1], "expected": [5]},
        ],
    },
    "006": {
        "fn": "allowRequests",
        "sig": {"params": [("capacity", "int"), ("rate", "double"), ("timestamps", "double[]")], "ret": "bool[]"},
        "compare": "exact",
        "sample": [
            {"name": "Test 1 (mẫu)", "args": [2, 1.0, [0, 0, 0, 1]], "expected": [True, True, False, True]},
        ],
        "hidden": [
            {"name": "Test 2 (burst)", "args": [3, 1.0, [0, 0, 0, 0]], "expected": [True, True, True, False]},
            {"name": "Test 3 (refill cap)", "args": [2, 2.0, [0, 0, 5, 5, 5]], "expected": [True, True, True, True, False]},
            {"name": "Test 4 (fractional)", "args": [1, 0.5, [0, 1, 2]], "expected": [True, False, True]},
            {"name": "Test 5 (single)", "args": [1, 1.0, [0]], "expected": [True]},
        ],
    },
}


def suite_cases(problem_id: str, mode: str) -> list[dict[str, Any]] | None:
    suite = TEST_SUITES.get(problem_id)
    if suite is None:
        return None
    sample = [dict(c, hidden=False) for c in suite["sample"]]
    if mode == "run":
        return sample
    return sample + [dict(c, hidden=True) for c in suite["hidden"]]


def _check_match(actual: Any, expected: Any, compare: str) -> bool:
    if compare in ("set_indices", "set_eq"):
        return isinstance(actual, list) and sorted(actual) == sorted(expected)
    return actual == expected


# ---------------------------------------------------------------------------------------------
# Harness generation
# ---------------------------------------------------------------------------------------------
def _py_harness(code: str, fn: str, marker: str, per_case: float) -> str:
    return f"""{code}

def __dod_main():
    import json as _j, signal as _s, time as _t, sys as _sys
    class _DodTLE(BaseException):
        pass
    def _alarm(*_a):
        raise _DodTLE()
    _s.signal(_s.SIGALRM, _alarm)
    with open('/work/cases.json', encoding='utf-8') as fh:
        cases = _j.load(fh)
    g = globals()
    sol = g['Solution']() if 'Solution' in g else None
    target = getattr(sol, {fn!r}, None) if sol is not None else g.get({fn!r})
    def _emit(obj):
        _sys.stdout.write({marker!r} + _j.dumps(obj, default=lambda o: list(o) if isinstance(o, (set, frozenset, tuple)) else str(o)) + "\\n")
        _sys.stdout.flush()
    if target is None:
        _emit({{"fatal": "Không tìm thấy hàm {fn} trong mã nguồn."}})
        return
    for i, args in enumerate(cases):
        t0 = _t.perf_counter()
        _s.setitimer(_s.ITIMER_REAL, {per_case})
        try:
            value = target(*args)
            _s.setitimer(_s.ITIMER_REAL, 0)
            _emit({{"i": i, "ok": True, "value": value, "timeMs": max(1, int((_t.perf_counter() - t0) * 1000))}})
        except _DodTLE:
            _emit({{"i": i, "ok": False, "kind": "tle", "error": "Vượt giới hạn thời gian", "timeMs": int({per_case} * 1000)}})
        except MemoryError:
            _s.setitimer(_s.ITIMER_REAL, 0)
            _emit({{"i": i, "ok": False, "kind": "mle", "error": "MemoryError", "timeMs": max(1, int((_t.perf_counter() - t0) * 1000))}})
        except BaseException as exc:
            _s.setitimer(_s.ITIMER_REAL, 0)
            _emit({{"i": i, "ok": False, "kind": "re", "error": f"{{type(exc).__name__}}: {{exc}}", "timeMs": max(1, int((_t.perf_counter() - t0) * 1000))}})

__dod_main()
"""


def _js_harness(code: str, fn: str, marker: str) -> str:
    return f"""{code}

;(function __dodMain() {{
  const fs = require('fs');
  const cases = JSON.parse(fs.readFileSync('/work/cases.json', 'utf8'));
  const emit = (obj) => fs.writeSync(1, {json.dumps(marker)} + JSON.stringify(obj) + "\\n");
  let target = null;
  try {{
    if (typeof Solution === 'function') {{
      const s = new Solution();
      if (typeof s[{json.dumps(fn)}] === 'function') target = s[{json.dumps(fn)}].bind(s);
    }}
  }} catch (e) {{}}
  if (!target && typeof {fn} === 'function') target = {fn};
  if (!target) {{ emit({{ fatal: 'Không tìm thấy hàm {fn} trong mã nguồn.' }}); return; }}
  cases.forEach((args, i) => {{
    const t0 = process.hrtime.bigint();
    const ms = () => Math.max(1, Number((process.hrtime.bigint() - t0) / 1000000n));
    try {{
      const value = target(...args);
      emit({{ i, ok: true, value: value === undefined ? null : value, timeMs: ms() }});
    }} catch (err) {{
      const name = err && err.name ? err.name : 'Error';
      const kind = err instanceof RangeError && /heap|memory/i.test(String(err.message)) ? 'mle' : 're';
      emit({{ i, ok: false, kind, error: name + ': ' + (err && err.message ? err.message : String(err)), timeMs: ms() }});
    }}
  }});
}})();
"""


def _cpp_literal(value: Any, typ: str) -> str:
    if typ == "int":
        return str(int(value))
    if typ == "double":
        return repr(float(value))
    if typ == "bool":
        return "true" if value else "false"
    if typ == "string":
        return f"std::string({json.dumps(str(value))})"
    if typ == "int[]":
        return "std::vector<int>{" + ",".join(str(int(v)) for v in value) + "}"
    if typ == "double[]":
        return "std::vector<double>{" + ",".join(repr(float(v)) for v in value) + "}"
    if typ == "bool[]":
        return "std::vector<bool>{" + ",".join("true" if v else "false" for v in value) + "}"
    if typ == "int[][]":
        return "std::vector<std::vector<int>>{" + ",".join(_cpp_literal(v, "int[]") for v in value) + "}"
    raise ValueError(f"Kiểu tham số chưa hỗ trợ: {typ}")


_CPP_PRELUDE = r"""#include <bits/stdc++.h>
using namespace std;
"""

_CPP_HELPERS = r"""
namespace __dod {
static void emit(std::ostream& o, int v) { o << v; }
static void emit(std::ostream& o, long v) { o << v; }
static void emit(std::ostream& o, long long v) { o << v; }
static void emit(std::ostream& o, unsigned v) { o << v; }
static void emit(std::ostream& o, double v) { std::ostringstream s; s << std::setprecision(15) << v; o << s.str(); }
static void emit(std::ostream& o, float v) { emit(o, (double)v); }
static void emit(std::ostream& o, bool v) { o << (v ? "true" : "false"); }
static void emit(std::ostream& o, const std::string& s) {
  o << '"';
  for (unsigned char c : s) {
    if (c == '"') o << "\\\""; else if (c == '\\') o << "\\\\";
    else if (c == '\n') o << "\\n"; else if (c == '\r') o << "\\r"; else if (c == '\t') o << "\\t";
    else if (c < 0x20) { char b[8]; std::snprintf(b, sizeof b, "\\u%04x", c); o << b; }
    else o << c;
  }
  o << '"';
}
template <class T> static void emit(std::ostream& o, const std::vector<T>& v) {
  o << '[';
  for (size_t i = 0; i < v.size(); ++i) { if (i) o << ','; emit(o, (T)v[i]); }
  o << ']';
}
static long long ms_since(std::chrono::steady_clock::time_point t0) {
  long long d = std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - t0).count();
  return d < 1 ? 1 : d;
}
}  // namespace __dod
"""


def _cpp_harness(code: str, fn: str, sig: dict[str, Any], cases: list[dict[str, Any]], marker: str) -> str:
    blocks: list[str] = []
    for i, c in enumerate(cases):
        decls = "\n".join(
            f"    auto a{j} = {_cpp_literal(arg, typ)};" for j, (arg, (_n, typ)) in enumerate(zip(c["args"], sig["params"]))
        )
        call_args = ", ".join(f"a{j}" for j in range(len(sig["params"])))
        blocks.append(
            f"""  {{
{decls}
    auto t0 = std::chrono::steady_clock::now();
    try {{
      Solution sol;
      auto r = sol.{fn}({call_args});
      std::ostringstream o;
      o << "{marker}" << "{{\\"i\\":{i},\\"ok\\":true,\\"value\\":";
      __dod::emit(o, r);
      o << ",\\"timeMs\\":" << __dod::ms_since(t0) << "}}\\n";
      std::cout << o.str() << std::flush;
    }} catch (const std::bad_alloc&) {{
      std::cout << "{marker}" << "{{\\"i\\":{i},\\"ok\\":false,\\"kind\\":\\"mle\\",\\"error\\":\\"std::bad_alloc\\",\\"timeMs\\":" << __dod::ms_since(t0) << "}}\\n" << std::flush;
    }} catch (const std::exception& e) {{
      std::ostringstream o;
      o << "{marker}" << "{{\\"i\\":{i},\\"ok\\":false,\\"kind\\":\\"re\\",\\"error\\":";
      __dod::emit(o, std::string("exception: ") + e.what());
      o << ",\\"timeMs\\":" << __dod::ms_since(t0) << "}}\\n";
      std::cout << o.str() << std::flush;
    }}
  }}"""
        )
    return _CPP_PRELUDE + code + "\n" + _CPP_HELPERS + "\nint main() {\n  std::ios::sync_with_stdio(true);\n" + "\n".join(blocks) + "\n  return 0;\n}\n"


def _java_literal(value: Any, typ: str) -> str:
    if typ == "int":
        return str(int(value))
    if typ == "double":
        return repr(float(value))
    if typ == "bool":
        return "true" if value else "false"
    if typ == "string":
        return json.dumps(str(value))
    if typ == "int[]":
        return "new int[]{" + ",".join(str(int(v)) for v in value) + "}"
    if typ == "double[]":
        return "new double[]{" + ",".join(repr(float(v)) for v in value) + "}"
    if typ == "bool[]":
        return "new boolean[]{" + ",".join("true" if v else "false" for v in value) + "}"
    if typ == "int[][]":
        return "new int[][]{" + ",".join("{" + ",".join(str(int(x)) for x in v) + "}" for v in value) + "}"
    raise ValueError(f"Kiểu tham số chưa hỗ trợ: {typ}")


_JAVA_MAIN = r"""
public class Main {
  static String q(String s) {
    StringBuilder b = new StringBuilder("\"");
    for (char c : s.toCharArray()) {
      if (c == '"') b.append("\\\""); else if (c == '\\') b.append("\\\\");
      else if (c == '\n') b.append("\\n"); else if (c == '\r') b.append("\\r"); else if (c == '\t') b.append("\\t");
      else if (c < 0x20) b.append(String.format("\\u%04x", (int) c));
      else b.append(c);
    }
    return b.append('"').toString();
  }
  static void emit(StringBuilder b, Object v) {
    if (v == null) { b.append("null"); return; }
    if (v instanceof String) { b.append(q((String) v)); return; }
    if (v instanceof Boolean || v instanceof Integer || v instanceof Long || v instanceof Short || v instanceof Byte) { b.append(v.toString()); return; }
    if (v instanceof Double || v instanceof Float) { b.append(String.valueOf(((Number) v).doubleValue())); return; }
    if (v instanceof Character) { b.append(q(String.valueOf(v))); return; }
    if (v instanceof int[]) { int[] a = (int[]) v; b.append('['); for (int i = 0; i < a.length; i++) { if (i > 0) b.append(','); b.append(a[i]); } b.append(']'); return; }
    if (v instanceof long[]) { long[] a = (long[]) v; b.append('['); for (int i = 0; i < a.length; i++) { if (i > 0) b.append(','); b.append(a[i]); } b.append(']'); return; }
    if (v instanceof double[]) { double[] a = (double[]) v; b.append('['); for (int i = 0; i < a.length; i++) { if (i > 0) b.append(','); b.append(a[i]); } b.append(']'); return; }
    if (v instanceof boolean[]) { boolean[] a = (boolean[]) v; b.append('['); for (int i = 0; i < a.length; i++) { if (i > 0) b.append(','); b.append(a[i]); } b.append(']'); return; }
    if (v instanceof Object[]) { Object[] a = (Object[]) v; b.append('['); for (int i = 0; i < a.length; i++) { if (i > 0) b.append(','); emit(b, a[i]); } b.append(']'); return; }
    if (v instanceof Iterable) { b.append('['); boolean first = true; for (Object o : (Iterable<?>) v) { if (!first) b.append(','); first = false; emit(b, o); } b.append(']'); return; }
    b.append(q(v.toString()));
  }
  static long ms(long t0) { long d = (System.nanoTime() - t0) / 1000000L; return d < 1 ? 1 : d; }
  static void out(String s) { System.out.print(s); System.out.flush(); }
  public static void main(String[] argv) {
__CASES__
  }
}
"""


def _java_harness(code: str, fn: str, sig: dict[str, Any], cases: list[dict[str, Any]], marker: str) -> str:
    # Main.java may only contain one public class; demote a public Solution class.
    user = re.sub(r"\bpublic\s+(final\s+)?class\s+Solution\b", r"\1class Solution", code)
    blocks: list[str] = []
    for i, c in enumerate(cases):
        args = ", ".join(_java_literal(arg, typ) for arg, (_n, typ) in zip(c["args"], sig["params"]))
        blocks.append(
            f"""    {{
      long t0 = System.nanoTime();
      try {{
        Object r = new Solution().{fn}({args});
        StringBuilder b = new StringBuilder();
        b.append("{marker}{{\\"i\\":{i},\\"ok\\":true,\\"value\\":");
        emit(b, r);
        b.append(",\\"timeMs\\":").append(ms(t0)).append("}}\\n");
        out(b.toString());
      }} catch (OutOfMemoryError e) {{
        out("{marker}{{\\"i\\":{i},\\"ok\\":false,\\"kind\\":\\"mle\\",\\"error\\":\\"OutOfMemoryError\\",\\"timeMs\\":" + ms(t0) + "}}\\n");
      }} catch (Throwable e) {{
        out("{marker}{{\\"i\\":{i},\\"ok\\":false,\\"kind\\":\\"re\\",\\"error\\":" + q(e.getClass().getSimpleName() + ": " + e.getMessage()) + ",\\"timeMs\\":" + ms(t0) + "}}\\n");
      }}
    }}"""
        )
    return "import java.util.*;\nimport java.util.stream.*;\n" + user + "\n" + _JAVA_MAIN.replace("__CASES__", "\n".join(blocks))


# ---------------------------------------------------------------------------------------------
# Docker execution
# ---------------------------------------------------------------------------------------------
@dataclass
class ContainerResult:
    stdout: str = ""
    stderr_tail: str = ""
    rc: int | None = None
    mem_peak_bytes: int = 0
    oom_killed: bool = False
    wall_timeout: bool = False
    elapsed_ms: int = 0
    extra: dict[str, Any] = field(default_factory=dict)


def docker_available() -> tuple[bool, str]:
    if shutil.which(config.DOCKER_BIN) is None:
        return False, "Không tìm thấy Docker CLI trên máy chủ."
    try:
        proc = subprocess.run(
            [config.DOCKER_BIN, "info", "--format", "{{.ServerVersion}}"],
            capture_output=True, text=True, timeout=10,
        )
    except subprocess.TimeoutExpired:
        return False, "Docker daemon không phản hồi."
    if proc.returncode != 0:
        return False, "Docker daemon chưa chạy hoặc tài khoản dịch vụ không có quyền truy cập."
    return True, proc.stdout.strip()


def images_status() -> dict[str, bool]:
    status: dict[str, bool] = {}
    for lang, image in config.SANDBOX_IMAGES.items():
        try:
            proc = subprocess.run(
                [config.DOCKER_BIN, "image", "inspect", image], capture_output=True, text=True, timeout=10
            )
            status[lang] = proc.returncode == 0
        except Exception:
            status[lang] = False
    return status


def _base_flags(name: str, memory: str) -> list[str]:
    return [
        config.DOCKER_BIN, "run", "--name", name,
        "--network", "none",
        "--cpus", config.SANDBOX_CPUS,
        "--memory", memory, "--memory-swap", memory,
        "--pids-limit", str(config.SANDBOX_PIDS),
        "--read-only",
        "--tmpfs", f"/tmp:rw,exec,nosuid,size={config.SANDBOX_TMPFS_SIZE}",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--user", "65534:65534",
        "--ulimit", "fsize=52428800:52428800",
        "--ulimit", "nofile=256:256",
        "--env", "HOME=/tmp",
        "--env", "TMPDIR=/tmp",
        "-w", "/tmp",
    ]


def _run_container(image: str, work: Path, shell_cmd: str, *, wall_timeout: float, memory: str, work_rw: bool) -> ContainerResult:
    name = f"devordead-sbx-{secrets.token_hex(6)}"
    mount = f"{work}:/work:{'rw' if work_rw else 'ro'}"
    cmd = _base_flags(name, memory) + ["-v", mount, image, "sh", "-c", shell_cmd]
    result = ContainerResult()
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=wall_timeout)
        result.stdout = proc.stdout[: config.SANDBOX_MAX_OUTPUT_BYTES * 2].decode("utf-8", errors="replace")
        result.stderr_tail = proc.stderr[-4000:].decode("utf-8", errors="replace")
        result.rc = proc.returncode
    except subprocess.TimeoutExpired:
        result.wall_timeout = True
        subprocess.run([config.DOCKER_BIN, "kill", name], capture_output=True, timeout=15)
    finally:
        result.elapsed_ms = int((time.perf_counter() - t0) * 1000)
        try:
            insp = subprocess.run(
                [config.DOCKER_BIN, "inspect", "-f", "{{.State.OOMKilled}}", name],
                capture_output=True, text=True, timeout=15,
            )
            result.oom_killed = insp.stdout.strip() == "true"
        except Exception:
            pass
        subprocess.run([config.DOCKER_BIN, "rm", "-f", name], capture_output=True, timeout=30)
    return result


def _runtime_wrapper(run_cmd: str, timeout_s: int) -> str:
    max_out = config.SANDBOX_MAX_OUTPUT_BYTES
    return (
        "set -o pipefail 2>/dev/null; "
        f"timeout -s KILL {timeout_s} {run_cmd} 2>/tmp/err | head -c {max_out}; rc=$?; "
        "echo; echo \"__DOD_RC__$rc\"; "
        "echo \"__DOD_MEM__$(cat /sys/fs/cgroup/memory.peak 2>/dev/null || echo 0)\"; "
        "echo \"__DOD_OOM__$(grep -E '^oom_kill ' /sys/fs/cgroup/memory.events 2>/dev/null | cut -d' ' -f2)\"; "
        "echo __DOD_ERR__; head -c 2000 /tmp/err"
    )


def _parse_runtime_output(res: ContainerResult) -> dict[str, Any]:
    out = res.stdout
    err_tail = ""
    if "__DOD_ERR__" in out:
        out, err_tail = out.rsplit("__DOD_ERR__", 1)
    rc_m = re.search(r"__DOD_RC__(\d+)", out)
    mem_m = re.search(r"__DOD_MEM__(\d+)", out)
    oom_m = re.search(r"__DOD_OOM__(\d*)", out)
    return {
        "body": re.split(r"\n?__DOD_RC__", out)[0],
        "rc": int(rc_m.group(1)) if rc_m else res.rc,
        "mem_bytes": int(mem_m.group(1)) if mem_m else 0,
        "oom": bool(oom_m and oom_m.group(1) and int(oom_m.group(1)) > 0) or res.oom_killed,
        "stderr": err_tail.strip(),
    }


def _compile(language: str, work: Path) -> tuple[bool, str]:
    image = config.SANDBOX_IMAGES[language]
    limit = int(config.SANDBOX_COMPILE_TIMEOUT_SEC)
    if language == "cpp":
        cmd = f"timeout -s KILL {limit} g++ -std=c++17 -O2 -pipe -o /work/main /work/main.cpp 2>&1 | head -c 4000"
    else:
        cmd = f"mkdir -p /work/out && timeout -s KILL {limit} javac -J-Xmx384m -encoding UTF-8 -d /work/out /work/Main.java 2>&1 | head -c 4000"
    res = _run_container(image, work, "set -o pipefail 2>/dev/null; " + cmd, wall_timeout=limit + 20, memory="768m", work_rw=True)
    if res.wall_timeout:
        return False, f"Biên dịch vượt quá {limit}s."
    if res.rc != 0:
        msg = (res.stdout or res.stderr_tail).strip()
        return False, msg[-1500:] or f"Trình biên dịch thoát với mã {res.rc}."
    return True, ""


def _prepare_workdir() -> Path:
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=WORK_ROOT))
    os.chmod(work, 0o777)  # compile container (uid 65534) writes artifacts here
    return work


def _write(work: Path, name: str, content: str) -> None:
    p = work / name
    p.write_text(content, encoding="utf-8")
    os.chmod(p, 0o644)


def _parse_cases(body: str, marker: str) -> tuple[dict[int, dict[str, Any]], str | None]:
    results: dict[int, dict[str, Any]] = {}
    fatal: str | None = None
    for line in body.splitlines():
        idx = line.find(marker)
        if idx < 0:
            continue
        try:
            obj = json.loads(line[idx + len(marker):])
        except json.JSONDecodeError:
            continue
        if "fatal" in obj:
            fatal = str(obj["fatal"])
            continue
        i = obj.get("i")
        if isinstance(i, int) and i not in results:
            results[i] = obj
    return results, fatal


# ---------------------------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------------------------
def run_suite(problem_id: str, language: str, code: str, mode: str) -> dict[str, Any]:
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Ngôn ngữ {language} chưa được hỗ trợ.")
    if len(code.encode("utf-8")) > config.SANDBOX_MAX_CODE_BYTES:
        raise ValueError("Mã nguồn vượt quá giới hạn 64 KB.")

    ok, info = docker_available()
    if not ok:
        raise SandboxUnavailable(info)

    suite = TEST_SUITES.get(problem_id)
    if suite is None:
        return _run_standalone(language, code, mode)

    cases = suite_cases(problem_id, mode) or []
    marker = f"__DOD_{secrets.token_hex(8)}__"
    per_case = config.SANDBOX_TIMEOUT_PER_CASE_SEC
    run_timeout = int(per_case * len(cases)) + 2  # JVM/interpreter start-up allowance
    work = _prepare_workdir()
    try:
        if language == "python":
            _write(work, "main.py", _py_harness(code, suite["fn"], marker, per_case))
            _write(work, "cases.json", json.dumps([c["args"] for c in cases]))
            run_cmd = "python3 -I -S /work/main.py"
        elif language == "javascript":
            _write(work, "main.js", _js_harness(code, suite["fn"], marker))
            _write(work, "cases.json", json.dumps([c["args"] for c in cases]))
            run_cmd = "node --max-old-space-size=200 /work/main.js"
        elif language == "cpp":
            _write(work, "main.cpp", _cpp_harness(code, suite["fn"], suite["sig"], cases, marker))
            compiled, msg = _compile("cpp", work)
            if not compiled:
                return _compile_error_result(mode, cases, msg)
            run_cmd = "/work/main"
        else:
            _write(work, "Main.java", _java_harness(code, suite["fn"], suite["sig"], cases, marker))
            compiled, msg = _compile("java", work)
            if not compiled:
                return _compile_error_result(mode, cases, msg)
            run_cmd = "java -Xmx200m -Xss16m -XX:+UseSerialGC -XX:TieredStopAtLevel=1 -cp /work/out Main"

        res = _run_container(
            config.SANDBOX_IMAGES[language], work, _runtime_wrapper(run_cmd, run_timeout),
            wall_timeout=run_timeout + 15, memory=config.SANDBOX_MEMORY, work_rw=False,
        )
    finally:
        shutil.rmtree(work, ignore_errors=True)

    parsed = _parse_runtime_output(res)
    raw, fatal = _parse_cases(parsed["body"], marker)
    peak_mb = round(parsed["mem_bytes"] / (1024 * 1024), 1)
    killed = res.wall_timeout or parsed["rc"] == 137
    tests: list[dict[str, Any]] = []
    first_missing = True
    for i, c in enumerate(cases):
        r = raw.get(i)
        hidden = bool(c.get("hidden"))
        if fatal:
            tests.append(_test(c, "re", 0, peak_mb, fatal))
            continue
        if r is None:
            if first_missing:
                first_missing = False
                if parsed["oom"]:
                    tests.append(_test(c, "mle", 0, peak_mb, f"Vượt giới hạn bộ nhớ {config.SANDBOX_MEMORY}"))
                elif killed:
                    tests.append(_test(c, "tle", int(per_case * 1000), peak_mb, f"Vượt giới hạn {per_case:g}s"))
                else:
                    detail = parsed["stderr"].splitlines()[-1][:200] if parsed["stderr"] else f"Tiến trình kết thúc bất thường (exit {parsed['rc']})"
                    tests.append(_test(c, "re", 0, peak_mb, detail))
            else:
                tests.append(_test(c, "skipped", 0, 0, "Không chạy do test trước bị ngắt"))
            continue
        if not r.get("ok"):
            kind = r.get("kind") or "re"
            status = kind if kind in ("tle", "mle", "re") else "re"
            tests.append(_test(c, status, int(r.get("timeMs", 0)), peak_mb, str(r.get("error", ""))[:200]))
            continue
        value = r.get("value")
        matched = _check_match(value, c["expected"], suite["compare"])
        if matched:
            detail = c.get("detail") if not hidden else None
        elif hidden:
            detail = "Kết quả sai ở test ẩn (không hiển thị dữ liệu)."
        else:
            detail = f"Nhận {json.dumps(value, ensure_ascii=False)[:120]} · Kỳ vọng {json.dumps(c['expected'], ensure_ascii=False)[:120]}"
        tests.append(_test(c, "passed" if matched else "failed", int(r.get("timeMs", 0)), peak_mb, detail))

    return _summarize(mode, tests, res.elapsed_ms, peak_mb, parsed["rc"], parsed["oom"], killed)


def _test(case: dict[str, Any], status: str, time_ms: int, mem_mb: float, detail: str | None) -> dict[str, Any]:
    out: dict[str, Any] = {
        "name": case["name"],
        "status": status,
        "timeMs": time_ms,
        "memMb": mem_mb,
        "hidden": bool(case.get("hidden")),
    }
    if detail:
        out["detail"] = detail
    return out


def _compile_error_result(mode: str, cases: list[dict[str, Any]], message: str) -> dict[str, Any]:
    tests = [_test(c, "ce", 0, 0, "Lỗi biên dịch") for c in cases]
    return {
        "mode": mode,
        "title": "Lỗi biên dịch (Compile Error)",
        "summary": f"0 / {len(cases)} đạt · CE",
        "tone": "danger",
        "verdict": "CE",
        "totalTime": "0 ms",
        "peakMem": "0 MB",
        "exitCode": "compile error · container destroyed",
        "note": message,
        "coachTitle": "Mã nguồn chưa biên dịch được",
        "coachBody": "Đọc thông báo của trình biên dịch ở trên, sửa lỗi cú pháp hoặc kiểu dữ liệu rồi chạy lại.",
        "tests": tests,
    }


def _summarize(mode: str, tests: list[dict[str, Any]], elapsed_ms: int, peak_mb: float, rc: int | None, oom: bool, killed: bool) -> dict[str, Any]:
    passed = sum(1 for t in tests if t["status"] == "passed")
    total = len(tests)
    statuses = {t["status"] for t in tests}
    if total and passed == total:
        verdict, tone = "AC", "success"
        label = "Accepted" if mode == "submit" else f"{passed} / {total} đạt"
        coach = ("Vượt qua toàn bộ bộ kiểm thử", f"Đạt {passed}/{total} test case, bộ nhớ đỉnh {peak_mb} MB trong giới hạn {config.SANDBOX_MEMORY}.")
    elif "mle" in statuses:
        verdict, tone = "MLE", "danger"
        label = f"{passed} / {total} đạt · MLE"
        coach = ("Vượt giới hạn bộ nhớ (MLE)", "Giảm cấu trúc dữ liệu phụ hoặc tránh sao chép mảng lớn trong vòng lặp.")
    elif "tle" in statuses:
        verdict, tone = "TLE", "warning"
        label = f"{passed} / {total} đạt · TLE"
        coach = ("Vượt giới hạn thời gian (TLE)", "Kiểm tra vòng lặp vô hạn hoặc giảm độ phức tạp thuật toán (vd. O(n²) → O(n)).")
    elif "re" in statuses:
        verdict, tone = "RE", "danger"
        label = f"{passed} / {total} đạt · RE"
        coach = ("Lỗi thực thi (Runtime Error)", "Kiểm tra tên hàm, kiểu tham số, chỉ số mảng và trường hợp đầu vào rỗng.")
    else:
        verdict, tone = "WA", "danger"
        label = f"{passed} / {total} đạt · WA"
        coach = ("Kết quả chưa khớp ở một số test", "Đối chiếu giá trị trả về và các trường hợp biên (rỗng, số âm, phần tử trùng).")

    exit_desc = "SIGKILL (137) · container destroyed" if killed else f"exit {rc} · container destroyed"
    return {
        "mode": mode,
        "title": "Kết quả Run · test mẫu" if mode == "run" else f"Kết quả Submit · {label}",
        "summary": label,
        "tone": tone,
        "verdict": verdict,
        "totalTime": f"{elapsed_ms} ms",
        "peakMem": f"{peak_mb:.1f} MB",
        "exitCode": exit_desc,
        "note": (
            "Chế độ Run chỉ chạy bộ test mẫu và không ghi nhận điểm chính thức (UC09 · A1)."
            if mode == "run"
            else "Đã chấm toàn bộ test (gồm test ẩn) trong Docker container cô lập: không mạng, 1 CPU, 256 MB RAM, rootfs chỉ đọc."
        ),
        "coachTitle": coach[0],
        "coachBody": coach[1],
        "tests": tests,
    }


def _run_standalone(language: str, code: str, mode: str) -> dict[str, Any]:
    """Free-form scratchpad: run the program and show stdout (no official tests)."""
    per_case = config.SANDBOX_TIMEOUT_PER_CASE_SEC
    timeout_s = int(per_case) + 2
    work = _prepare_workdir()
    try:
        if language == "python":
            _write(work, "main.py", code)
            run_cmd = "python3 -I -S /work/main.py"
        elif language == "javascript":
            _write(work, "main.js", code)
            run_cmd = "node --max-old-space-size=200 /work/main.js"
        elif language == "cpp":
            _write(work, "main.cpp", code if "#include" in code else _CPP_PRELUDE + code)
            compiled, msg = _compile("cpp", work)
            if not compiled:
                return _compile_error_result(mode, [{"name": "Thực thi trực tiếp"}], msg)
            run_cmd = "/work/main"
        else:
            _write(work, "Main.java", code)
            compiled, msg = _compile("java", work)
            if not compiled:
                return _compile_error_result(mode, [{"name": "Thực thi trực tiếp"}], msg)
            run_cmd = "java -Xmx200m -XX:+UseSerialGC -XX:TieredStopAtLevel=1 -cp /work/out Main"
        res = _run_container(
            config.SANDBOX_IMAGES[language], work, _runtime_wrapper(run_cmd, timeout_s),
            wall_timeout=timeout_s + 15, memory=config.SANDBOX_MEMORY, work_rw=False,
        )
    finally:
        shutil.rmtree(work, ignore_errors=True)

    parsed = _parse_runtime_output(res)
    peak_mb = round(parsed["mem_bytes"] / (1024 * 1024), 1)
    rc = parsed["rc"]
    killed = res.wall_timeout or rc == 137
    if parsed["oom"]:
        status, detail = "mle", f"Vượt giới hạn bộ nhớ {config.SANDBOX_MEMORY}"
    elif killed:
        status, detail = "tle", f"Vượt giới hạn {per_case:g}s"
    elif rc == 0:
        status, detail = "passed", parsed["body"].strip()[:400] or "(không có stdout)"
    else:
        status, detail = "re", (parsed["stderr"] or parsed["body"]).strip()[-400:] or f"exit {rc}"
    test = {"name": "Thực thi trực tiếp (stdout)", "status": status, "timeMs": res.elapsed_ms, "memMb": peak_mb, "detail": detail}
    return {
        "mode": mode,
        "title": "Kết quả thực thi Sandbox tự do",
        "summary": {"passed": "Thực thi thành công", "tle": "TLE", "mle": "MLE"}.get(status, "Lỗi thực thi"),
        "tone": "success" if status == "passed" else ("warning" if status == "tle" else "danger"),
        "verdict": {"passed": "OK", "tle": "TLE", "mle": "MLE"}.get(status, "RE"),
        "totalTime": f"{res.elapsed_ms} ms",
        "peakMem": f"{peak_mb:.1f} MB",
        "exitCode": "SIGKILL (137) · container destroyed" if killed else f"exit {rc} · container destroyed",
        "note": "Chạy trong Docker container cô lập; không có bộ test chính thức cho chế độ này.",
        "tests": [test],
    }
