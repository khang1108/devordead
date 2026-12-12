from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Iterator

from .config import DB_PATH

TWO_SUM_PY = "class Solution:\n    def twoSum(self, nums: list[int], target: int) -> list[int]:\n        # Viết lời giải O(n) bằng bảng băm ở đây\n        pass\n"
TWO_SUM_JS = "/**\n * @param {number[]} nums\n * @param {number} target\n * @return {number[]}\n */\nfunction twoSum(nums, target) {\n  // Viết lời giải O(n) bằng bảng băm ở đây\n}\n"


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                name TEXT NOT NULL,
                initials TEXT NOT NULL,
                account_role TEXT NOT NULL DEFAULT 'candidate',
                role TEXT NOT NULL DEFAULT 'Backend',
                level TEXT NOT NULL DEFAULT 'Fresher',
                target_company TEXT DEFAULT '',
                interview_in_days INTEGER,
                streak_days INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS user_skills (
                id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                name TEXT NOT NULL,
                status TEXT NOT NULL,
                priority TEXT NOT NULL,
                PRIMARY KEY (user_id, id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS taxonomy_domains (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                level TEXT DEFAULT '',
                roles_json TEXT NOT NULL DEFAULT '[]',
                disabled INTEGER NOT NULL DEFAULT 0,
                sort_order INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS taxonomy_topics (
                id TEXT PRIMARY KEY,
                domain_id TEXT NOT NULL,
                name TEXT NOT NULL,
                short TEXT NOT NULL,
                jd INTEGER NOT NULL DEFAULT 0,
                description TEXT NOT NULL DEFAULT '',
                practiced INTEGER NOT NULL DEFAULT 0,
                avg_score REAL NOT NULL DEFAULT 0,
                last_practiced TEXT NOT NULL DEFAULT '—',
                level TEXT DEFAULT '',
                roles_json TEXT NOT NULL DEFAULT '[]',
                disabled INTEGER NOT NULL DEFAULT 0,
                sort_order INTEGER NOT NULL DEFAULT 0,
                questions_json TEXT NOT NULL DEFAULT '[]',
                FOREIGN KEY (domain_id) REFERENCES taxonomy_domains(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS taxonomy_competencies (
                id TEXT PRIMARY KEY,
                topic_id TEXT NOT NULL,
                name TEXT NOT NULL,
                mastery REAL NOT NULL DEFAULT 0,
                description TEXT NOT NULL DEFAULT '',
                level TEXT DEFAULT '',
                roles_json TEXT NOT NULL DEFAULT '[]',
                disabled INTEGER NOT NULL DEFAULT 0,
                sort_order INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (topic_id) REFERENCES taxonomy_topics(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS taxonomy_logs (
                id TEXT PRIMARY KEY,
                at TEXT NOT NULL,
                who TEXT NOT NULL,
                what TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS problems (
                id TEXT PRIMARY KEY,
                slug TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                topic TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                role TEXT NOT NULL,
                description TEXT NOT NULL,
                constraints_json TEXT NOT NULL,
                examples_json TEXT NOT NULL,
                tests_count INTEGER NOT NULL DEFAULT 5,
                approved_at TEXT NOT NULL,
                starter_json TEXT NOT NULL DEFAULT '{}'
            );

            CREATE TABLE IF NOT EXISTS submissions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                problem_id TEXT NOT NULL,
                language TEXT NOT NULL,
                code TEXT NOT NULL,
                mode TEXT NOT NULL,
                verdict TEXT NOT NULL,
                passed INTEGER NOT NULL,
                total INTEGER NOT NULL,
                time_ms INTEGER NOT NULL,
                mem_mb REAL NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            -- Chế độ thi (Exam mode): mỗi lượt thi là một phiên có giới hạn thời gian,
            -- mọi dấu hiệu gian lận phía trình duyệt được ghi vào exam_events.
            CREATE TABLE IF NOT EXISTS exam_sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                problem_id TEXT NOT NULL,
                status TEXT NOT NULL,              -- active | submitted | abandoned | expired
                duration_sec INTEGER NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                submission_id TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS exam_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                type TEXT NOT NULL,
                client_at TEXT,
                received_at TEXT NOT NULL,
                duration_ms INTEGER NOT NULL DEFAULT 0,
                chars INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (session_id) REFERENCES exam_sessions(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_exam_events_session ON exam_events(session_id);

            CREATE TABLE IF NOT EXISTS interview_sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                mode TEXT NOT NULL,
                duration INTEGER NOT NULL,
                difficulty TEXT NOT NULL,
                use_cv INTEGER NOT NULL DEFAULT 1,
                plan_json TEXT NOT NULL,
                problem_id TEXT,
                turns_json TEXT NOT NULL,
                stage_index INTEGER NOT NULL DEFAULT 0,
                hints_used INTEGER NOT NULL DEFAULT 0,
                star_json TEXT NOT NULL DEFAULT '{}',
                started_at TEXT NOT NULL,
                ended_at TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS reports (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                session_id TEXT,
                type TEXT NOT NULL,
                duration INTEGER NOT NULL,
                date TEXT NOT NULL,
                status TEXT NOT NULL,
                overall REAL,
                correctness_json TEXT,
                reasoning_json TEXT,
                competencies_json TEXT,
                strengths_json TEXT,
                weaknesses_json TEXT,
                suggestions_json TEXT,
                transcript_json TEXT,
                code_snapshot TEXT,
                test_results_json TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS reevaluations (
                id TEXT PRIMARY KEY,
                report_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                competency_id TEXT NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                submitted_at TEXT NOT NULL,
                FOREIGN KEY (report_id) REFERENCES reports(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS moderation_queue (
                id TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                title TEXT NOT NULL,
                source TEXT NOT NULL,
                topic TEXT NOT NULL,
                competency TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                created_at TEXT NOT NULL,
                reference TEXT NOT NULL,
                criteria_json TEXT NOT NULL,
                revision INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS moderation_history (
                id TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                title TEXT NOT NULL,
                decision TEXT NOT NULL,
                reason TEXT,
                processed_at TEXT NOT NULL
            );

            -- UC01: external identities (OAuth2) linked to local accounts
            CREATE TABLE IF NOT EXISTS auth_identities (
                provider TEXT NOT NULL,
                subject TEXT NOT NULL,
                user_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (provider, subject),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS oauth_states (
                state TEXT PRIMARY KEY,
                provider TEXT NOT NULL,
                created_at REAL NOT NULL
            );

            -- UC01: one-time password reset tokens (only the SHA-256 hash is stored)
            CREATE TABLE IF NOT EXISTS password_resets (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                expires_at REAL NOT NULL,
                used_at REAL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            -- UC03: CV/JD context, encrypted at rest
            CREATE TABLE IF NOT EXISTS user_contexts (
                user_id TEXT PRIMARY KEY,
                cv_filename TEXT,
                cv_text_enc TEXT,
                jd_text_enc TEXT,
                summary TEXT,
                source TEXT,
                analyzed_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            -- UC15 / AT02: mastery and practice statistics are per user, never shared
            CREATE TABLE IF NOT EXISTS user_competencies (
                user_id TEXT NOT NULL,
                competency_id TEXT NOT NULL,
                mastery REAL NOT NULL DEFAULT 0,
                evidence_count INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (user_id, competency_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS user_topic_stats (
                user_id TEXT NOT NULL,
                topic_id TEXT NOT NULL,
                practiced INTEGER NOT NULL DEFAULT 0,
                avg_score REAL NOT NULL DEFAULT 0,
                last_practiced TEXT,
                PRIMARY KEY (user_id, topic_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            -- UC05/UC06: every voice answer and its feedback is kept as evidence
            CREATE TABLE IF NOT EXISTS voice_attempts (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                topic_id TEXT NOT NULL,
                question TEXT NOT NULL,
                transcript TEXT NOT NULL,
                input_source TEXT NOT NULL,
                score REAL,
                feedback_json TEXT NOT NULL,
                eval_source TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )

        _ensure_columns(
            conn,
            "interview_sessions",
            {
                "deadline_at": "TEXT",
                "status": "TEXT NOT NULL DEFAULT 'active'",
                "code": "TEXT",
                "language": "TEXT",
                "code_updated_at": "TEXT",
                "report_id": "TEXT",
                "end_reason": "TEXT",
            },
        )
        _ensure_columns(conn, "reports", {"evaluation_json": "TEXT"})
        _ensure_columns(
            conn,
            "reevaluations",
            {
                "resolution": "TEXT",
                "resolved_at": "TEXT",
                "resolved_by": "TEXT",
                "previous_score": "REAL",
                "new_score": "REAL",
            },
        )
        # A competency may have at most one *open* re-evaluation request; resolved ones are history.
        conn.execute("DROP INDEX IF EXISTS ux_reeval_open")
        _rebuild_reevaluations_without_unique(conn)
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS ux_reeval_open ON reevaluations(report_id, competency_id) WHERE status = 'pending'"
        )

        _seed_official_catalog(conn)
        _ensure_starters(conn)
        _seed_admin(conn)


# C++ / Java starter code for every official problem (F08: four languages).
_EXTRA_STARTERS: dict[str, dict[str, str]] = {
    "003": {
        "cpp": "class Solution {\npublic:\n    int lengthOfLongestSubstring(string s) {\n        // Viết lời giải Sliding Window ở đây\n        return 0;\n    }\n};\n",
        "java": "class Solution {\n    public int lengthOfLongestSubstring(String s) {\n        // Viết lời giải Sliding Window ở đây\n        return 0;\n    }\n}\n",
    },
    "004": {
        "cpp": "class Solution {\npublic:\n    vector<vector<int>> merge(vector<vector<int>>& intervals) {\n        // Viết lời giải ở đây\n        return {};\n    }\n};\n",
        "java": "class Solution {\n    public int[][] merge(int[][] intervals) {\n        // Viết lời giải ở đây\n        return new int[0][];\n    }\n}\n",
    },
    "005": {
        "cpp": "class Solution {\npublic:\n    vector<int> topKFrequent(vector<int>& nums, int k) {\n        // Viết lời giải ở đây\n        return {};\n    }\n};\n",
        "java": "class Solution {\n    public int[] topKFrequent(int[] nums, int k) {\n        // Viết lời giải ở đây\n        return new int[0];\n    }\n}\n",
    },
    "006": {
        "cpp": "class Solution {\npublic:\n    vector<bool> allowRequests(int capacity, double rate, vector<double>& timestamps) {\n        // Viết lời giải Token Bucket ở đây\n        return {};\n    }\n};\n",
        "java": "class Solution {\n    public boolean[] allowRequests(int capacity, double rate, double[] timestamps) {\n        // Viết lời giải Token Bucket ở đây\n        return new boolean[0];\n    }\n}\n",
    },
}


def _ensure_starters(conn: sqlite3.Connection) -> None:
    # Older databases shipped a complete Two Sum solution as starter code; replace it.
    row = conn.execute("SELECT starter_json FROM problems WHERE id = '001'").fetchone()
    if row:
        starter = json.loads(row["starter_json"] or "{}")
        if "seen" in starter.get("python", "") or "seen" in starter.get("javascript", ""):
            starter["python"] = TWO_SUM_PY
            starter["javascript"] = TWO_SUM_JS
            conn.execute("UPDATE problems SET starter_json = ? WHERE id = '001'", (json.dumps(starter, ensure_ascii=False),))
    for pid, extra in _EXTRA_STARTERS.items():
        row = conn.execute("SELECT starter_json FROM problems WHERE id = ?", (pid,)).fetchone()
        if not row:
            continue
        starter = json.loads(row["starter_json"] or "{}")
        changed = False
        for lang, code in extra.items():
            if lang not in starter:
                starter[lang] = code
                changed = True
        if changed:
            conn.execute("UPDATE problems SET starter_json = ? WHERE id = ?", (json.dumps(starter, ensure_ascii=False), pid))


def _ensure_columns(conn: sqlite3.Connection, table: str, columns: dict[str, str]) -> None:
    existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    for name, ddl in columns.items():
        if name not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")


def _rebuild_reevaluations_without_unique(conn: sqlite3.Connection) -> None:
    """Older databases declared UNIQUE(report_id, competency_id), which blocks a second request
    after the first one is resolved. Rebuild the table once without that constraint."""
    sql_row = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'reevaluations'").fetchone()
    if not sql_row or "UNIQUE (report_id, competency_id)" not in (sql_row["sql"] or ""):
        return
    conn.executescript(
        """
        CREATE TABLE reevaluations_new (
            id TEXT PRIMARY KEY,
            report_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            competency_id TEXT NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            submitted_at TEXT NOT NULL,
            resolution TEXT,
            resolved_at TEXT,
            resolved_by TEXT,
            previous_score REAL,
            new_score REAL,
            FOREIGN KEY (report_id) REFERENCES reports(id) ON DELETE CASCADE
        );
        INSERT INTO reevaluations_new
            (id, report_id, user_id, competency_id, reason, status, submitted_at, resolution, resolved_at, resolved_by, previous_score, new_score)
            SELECT id, report_id, user_id, competency_id, reason, status, submitted_at, resolution, resolved_at, resolved_by, previous_score, new_score
            FROM reevaluations;
        DROP TABLE reevaluations;
        ALTER TABLE reevaluations_new RENAME TO reevaluations;
        """
    )


def _seed_admin(conn: sqlite3.Connection) -> None:
    from .config import ADMIN_EMAIL, ADMIN_PASSWORD
    from .security import derive_initials, hash_password

    if not ADMIN_EMAIL or not ADMIN_PASSWORD:
        return
    row = conn.execute("SELECT id, account_role FROM users WHERE email = ?", (ADMIN_EMAIL,)).fetchone()
    if row:
        if row["account_role"] != "admin":
            conn.execute("UPDATE users SET account_role = 'admin' WHERE id = ?", (row["id"],))
        return
    name = "Quản trị viên"
    conn.execute(
        """
        INSERT INTO users (id, email, password_hash, name, initials, account_role, role, level, streak_days, created_at)
        VALUES (?, ?, ?, ?, ?, 'admin', 'Backend', 'Junior', 0, ?)
        """,
        (
            "u-admin",
            ADMIN_EMAIL,
            hash_password(ADMIN_PASSWORD),
            name,
            derive_initials(name, "QT"),
            datetime.now().astimezone().isoformat(),
        ),
    )


def _seed_official_catalog(conn: sqlite3.Connection) -> None:
    """Seed official Admin-approved (BR4) curriculum, coding problems, and moderation queue once on empty DB."""
    domain_count = conn.execute("SELECT COUNT(*) FROM taxonomy_domains").fetchone()[0]
    if domain_count == 0:
        domains = [
            ("db", "Cơ sở dữ liệu", "PostgreSQL, Indexing, ACID, Transaction & Query Optimization", "Fresher", ["Backend", "Fullstack", "Data Engineer"]),
            ("net", "Mạng & HTTP", "Giao thức HTTP/REST, Idempotency, TCP/UDP và bảo mật truyền tải", "Fresher", ["Backend", "Frontend", "Fullstack"]),
            ("os", "Hệ điều hành", "Process, Thread, đồng bộ hóa và quản lý bộ nhớ", "Fresher", ["Backend", "Mobile"]),
            ("dsa", "Cấu trúc dữ liệu & Giải thuật", "Phân tích Big-O, Hash map, Sliding Window, Graph và Heap", "Intern", ["Backend", "Frontend", "Fullstack", "AI Engineer"]),
            ("sd", "System Design", "Caching, Redis, Rate Limiting và mở rộng dịch vụ web", "Junior", ["Backend", "Fullstack"]),
        ]
        for idx, (did, name, desc, level, roles) in enumerate(domains):
            conn.execute(
                "INSERT INTO taxonomy_domains (id, name, description, level, roles_json, sort_order) VALUES (?, ?, ?, ?, ?, ?)",
                (did, name, desc, level, json.dumps(roles, ensure_ascii=False), idx),
            )

        topics = [
            (
                "indexing",
                "db",
                "Indexing trong PostgreSQL",
                "Indexing",
                1,
                "B-Tree index, composite index, đọc EXPLAIN ANALYZE và các trường hợp PostgreSQL bỏ qua index.",
                "Fresher",
                ["Backend", "Data Engineer"],
                [
                    "Index B-Tree trong PostgreSQL được tổ chức thế nào và vì sao tìm kiếm nhanh?",
                    "Khi nào PostgreSQL không dùng index B-Tree dù cột đã được đánh index?",
                    "Composite index (a, b) có dùng được cho truy vấn chỉ lọc theo b không? Vì sao?",
                    "Bạn đọc kết quả EXPLAIN ANALYZE thế nào để biết truy vấn chậm ở đâu?",
                    "Khi nào việc thêm nhiều index lại làm hệ thống chậm đi?",
                ],
                [
                    ("c-idx-1", "Hiểu cấu trúc B-Tree index"),
                    ("c-idx-2", "Composite index & thứ tự cột"),
                    ("c-idx-3", "Đọc EXPLAIN ANALYZE"),
                    ("c-idx-4", "Khi nào index không được dùng"),
                ],
            ),
            (
                "acid",
                "db",
                "Transaction & ACID",
                "Transaction",
                0,
                "Tính chất ACID, mức cô lập (Isolation Levels), MVCC và xử lý deadlock trong CSDL quan hệ.",
                "Fresher",
                ["Backend", "Fullstack"],
                [
                    "Trình bày 4 tính chất ACID trong giao dịch cơ sở dữ liệu.",
                    "Phân biệt Read Committed và Repeatable Read trong PostgreSQL.",
                    "Deadlock xảy ra khi nào và bạn xử lý thế nào ở tầng ứng dụng?",
                ],
                [
                    ("c-acid-1", "4 tính chất ACID"),
                    ("c-acid-2", "Isolation level & MVCC"),
                ],
            ),
            (
                "http",
                "net",
                "HTTP & REST API",
                "HTTP & REST",
                1,
                "Phương thức HTTP, mã trạng thái, idempotency, xác thực JWT và OAuth2.",
                "Fresher",
                ["Backend", "Frontend", "Fullstack"],
                [
                    "Idempotency trong REST API là gì? Vì sao PUT và DELETE mang tính idempotent còn POST thì không?",
                    "Phân biệt mã lỗi 401 Unauthorized và 403 Forbidden.",
                    "So sánh xác thực bằng Session Cookie và JWT Bearer Token.",
                ],
                [
                    ("c-http-1", "Idempotency & REST semantics"),
                    ("c-http-2", "JWT & OAuth2 authentication"),
                ],
            ),
            (
                "proc",
                "os",
                "Process & Thread",
                "Concurrency",
                0,
                "Khác biệt giữa tiến trình, luồng, race condition, mutex và event loop.",
                "Fresher",
                ["Backend", "Mobile"],
                [
                    "Khác biệt cốt lõi giữa Process và Thread về vùng nhớ và chi phí chuyển ngữ cảnh?",
                    "Race condition xảy ra khi nào và làm sao phòng tránh?",
                ],
                [
                    ("c-os-1", "Process vs Thread"),
                    ("c-os-2", "Race condition & Lock"),
                ],
            ),
            (
                "complexity",
                "dsa",
                "Độ phức tạp & Big-O",
                "Big-O",
                1,
                "Phân tích độ phức tạp thời gian, bộ nhớ phụ và đánh đổi thời gian/không gian bằng Hash Map.",
                "Intern",
                ["Backend", "Frontend", "Fullstack"],
                [
                    "Phân tích sự đánh đổi giữa thời gian và bộ nhớ phụ khi dùng Hash Map cho bài Two Sum.",
                    "Khi nào độ phức tạp trung bình O(1) của Hash Table bị suy biến thành O(n)?",
                ],
                [
                    ("c-dsa-1", "Phân tích độ phức tạp thời gian"),
                    ("c-dsa-2", "Phân tích bộ nhớ phụ"),
                ],
            ),
            (
                "cache",
                "sd",
                "Caching với Redis",
                "Caching",
                1,
                "Chiến lược Cache-Aside, TTL, Cache Stampede và vô hiệu hóa cache nhất quán.",
                "Junior",
                ["Backend", "Fullstack"],
                [
                    "Trình bày luồng hoạt động của mẫu Cache-Aside với Redis và PostgreSQL.",
                    "Cache Stampede (Thundering Herd) là gì và cách giảm thiểu?",
                ],
                [
                    ("c-sd-1", "Chiến lược Cache-Aside & TTL"),
                    ("c-sd-2", "Xử lý Cache Invalidation"),
                ],
            ),
        ]

        for idx, (tid, did, name, short, jd, desc, level, roles, questions, comps) in enumerate(topics):
            conn.execute(
                """
                INSERT INTO taxonomy_topics
                (id, domain_id, name, short, jd, description, level, roles_json, sort_order, questions_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tid,
                    did,
                    name,
                    short,
                    jd,
                    desc,
                    level,
                    json.dumps(roles, ensure_ascii=False),
                    idx,
                    json.dumps(questions, ensure_ascii=False),
                ),
            )
            for c_idx, (cid, cname) in enumerate(comps):
                conn.execute(
                    """
                    INSERT INTO taxonomy_competencies
                    (id, topic_id, name, mastery, level, roles_json, sort_order)
                    VALUES (?, ?, ?, 0, ?, ?, ?)
                    """,
                    (cid, tid, cname, level, json.dumps(roles, ensure_ascii=False), c_idx),
                )

        conn.execute(
            "INSERT INTO taxonomy_logs (id, at, who, what) VALUES (?, ?, ?, ?)",
            ("log-init-1", datetime.now().strftime("%d/%m %H:%M"), "Hệ thống", "Khởi tạo cây tri thức chuẩn (BR4 đã phê duyệt)"),
        )

    prob_count = conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0]
    if prob_count == 0:
        official_problems = [
            (
                "001",
                "two-sum",
                "Two Sum",
                "Hash map",
                "easy",
                "Backend",
                "Cho mảng số nguyên nums và số nguyên target, trả về chỉ số của hai phần tử có tổng bằng target. Mỗi đầu vào có đúng một đáp án và không được dùng cùng một phần tử hai lần.",
                ["2 ≤ nums.length ≤ 10⁴", "−10⁹ ≤ nums[i], target ≤ 10⁹", "Yêu cầu: O(n) thời gian"],
                [
                    {"input": "nums = [2, 7, 11, 15], target = 9", "output": "[0, 1]"},
                    {"input": "nums = [3, 2, 4], target = 6", "output": "[1, 2]"},
                ],
                5,
                "12/11/2026",
                {
                    "python": TWO_SUM_PY,
                    "javascript": TWO_SUM_JS,
                    "cpp": "class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        // Viết lời giải của bạn ở đây\n        return {};\n    }\n};\n",
                    "java": "class Solution {\n    public int[] twoSum(int[] nums, int target) {\n        // Viết lời giải của bạn ở đây\n        return new int[]{};\n    }\n}\n",
                },
            ),
            (
                "002",
                "valid-parentheses",
                "Valid Parentheses",
                "Stack",
                "easy",
                "Chung",
                "Cho chuỗi s chỉ gồm các ký tự '(', ')', '{', '}', '[' và ']'. Xác định chuỗi đầu vào có đóng mở ngoặc đúng thứ tự và hợp lệ hay không.",
                ["1 ≤ s.length ≤ 10⁴", "s chỉ gồm các ký tự ngoặc ()[]{}"],
                [
                    {"input": 's = "()[]{}"', "output": "true"},
                    {"input": 's = "(]"', "output": "false"},
                ],
                5,
                "10/11/2026",
                {
                    "python": "class Solution:\n    def isValid(self, s: str) -> bool:\n        # Viết lời giải dùng Stack ở đây\n        pass\n",
                    "javascript": "function isValid(s) {\n  // Viết lời giải dùng Stack ở đây\n}\n",
                    "cpp": "class Solution {\npublic:\n    bool isValid(string s) {\n        return false;\n    }\n};\n",
                    "java": "class Solution {\n    public boolean isValid(String s) {\n        return false;\n    }\n}\n",
                },
            ),
            (
                "003",
                "longest-substring",
                "Longest Substring Without Repeating Characters",
                "Sliding window",
                "medium",
                "Backend",
                "Cho chuỗi s, tìm độ dài chuỗi con liên tiếp dài nhất không chứa ký tự lặp lại.",
                ["0 ≤ s.length ≤ 5·10⁴", "s gồm ký tự ASCII thông dụng"],
                [
                    {"input": 's = "abcabcbb"', "output": "3"},
                    {"input": 's = "bbbbb"', "output": "1"},
                ],
                5,
                "10/11/2026",
                {
                    "python": "class Solution:\n    def lengthOfLongestSubstring(self, s: str) -> int:\n        # Viết lời giải Sliding Window ở đây\n        pass\n",
                    "javascript": "function lengthOfLongestSubstring(s) {\n  // Viết lời giải Sliding Window ở đây\n}\n",
                },
            ),
            (
                "004",
                "merge-intervals",
                "Merge Intervals",
                "Sorting",
                "medium",
                "Chung",
                "Cho mảng các khoảng intervals[i] = [start_i, end_i], gộp tất cả các khoảng chồng lấn và trả về danh sách các khoảng không chồng lấn phủ toàn bộ đầu vào.",
                ["1 ≤ intervals.length ≤ 10⁴", "0 ≤ start_i ≤ end_i ≤ 10⁴"],
                [
                    {"input": "intervals = [[1,3],[2,6],[8,10],[15,18]]", "output": "[[1,6],[8,10],[15,18]]"},
                    {"input": "intervals = [[1,4],[4,5]]", "output": "[[1,5]]"},
                ],
                5,
                "08/11/2026",
                {
                    "python": "class Solution:\n    def merge(self, intervals: list[list[int]]) -> list[list[int]]:\n        # Viết lời giải ở đây\n        pass\n",
                    "javascript": "function merge(intervals) {\n  // Viết lời giải ở đây\n}\n",
                },
            ),
            (
                "005",
                "top-k-frequent",
                "Top K Frequent Elements",
                "Heap",
                "medium",
                "Data",
                "Cho mảng số nguyên nums và số nguyên k, trả về k phần tử xuất hiện nhiều nhất theo bất kỳ thứ tự nào.",
                ["1 ≤ nums.length ≤ 10⁵", "1 ≤ k ≤ số phần tử phân biệt"],
                [
                    {"input": "nums = [1,1,1,2,2,3], k = 2", "output": "[1, 2]"},
                    {"input": "nums = [1], k = 1", "output": "[1]"},
                ],
                5,
                "05/11/2026",
                {
                    "python": "class Solution:\n    def topKFrequent(self, nums: list[int], k: int) -> list[int]:\n        # Viết lời giải ở đây\n        pass\n",
                    "javascript": "function topKFrequent(nums, k) {\n  // Viết lời giải ở đây\n}\n",
                },
            ),
            (
                "006",
                "rate-limiter",
                "Rate Limiter (Token Bucket)",
                "System Design",
                "hard",
                "Backend",
                "Cài đặt hàm kiểm tra giới hạn tốc độ theo thuật toán Token Bucket: cho capacity, refill_per_sec và danh sách timestamp (giây) của các request, trả về mảng boolean cho biết mỗi request có được phép đi qua hay không.",
                ["1 ≤ capacity ≤ 1000", "Tối đa 10⁵ request theo thứ tự thời gian tăng dần"],
                [
                    {"input": "capacity = 2, rate = 1, timestamps = [0, 0, 0, 1]", "output": "[true, true, false, true]"},
                ],
                5,
                "05/11/2026",
                {
                    "python": "class Solution:\n    def allowRequests(self, capacity: int, rate: float, timestamps: list[float]) -> list[bool]:\n        # Viết lời giải Token Bucket ở đây\n        pass\n",
                    "javascript": "function allowRequests(capacity, rate, timestamps) {\n  // Viết lời giải Token Bucket ở đây\n}\n",
                },
            ),
        ]
        for row in official_problems:
            conn.execute(
                """
                INSERT INTO problems
                (id, slug, title, topic, difficulty, role, description, constraints_json, examples_json, tests_count, approved_at, starter_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row[0],
                    row[1],
                    row[2],
                    row[3],
                    row[4],
                    row[5],
                    row[6],
                    json.dumps(row[7], ensure_ascii=False),
                    json.dumps(row[8], ensure_ascii=False),
                    row[9],
                    row[10],
                    json.dumps(row[11], ensure_ascii=False),
                ),
            )

    mod_count = conn.execute("SELECT COUNT(*) FROM moderation_queue").fetchone()[0]
    mod_hist_count = conn.execute("SELECT COUNT(*) FROM moderation_history").fetchone()[0]
    if mod_count == 0 and mod_hist_count == 0:
        queue = [
            (
                "q-101",
                "question",
                "Khi nào partial index hữu ích hơn B-Tree index toàn bảng?",
                "AI đề xuất theo JD Backend",
                "Indexing trong PostgreSQL",
                "Khi nào index không được dùng",
                "medium",
                "22/11 14:05",
                "Dùng partial index (CREATE INDEX ... WHERE condition) khi truy vấn thường xuyên chỉ lọc một tập con nhỏ dòng dữ liệu (vd. status = 'active'), giúp index nhỏ hơn và giảm chi phí ghi.",
                ["Nêu đúng điều kiện WHERE của partial index", "So sánh dung lượng index & chi phí INSERT/UPDATE"],
            ),
            (
                "q-102",
                "problem",
                "Kth Largest Element in a Stream",
                "AI đề xuất theo lộ trình Heap",
                "Heap",
                "Phân tích độ phức tạp thời gian",
                "medium",
                "22/11 11:40",
                "Duy trì min-heap kích thước k; mỗi lần thêm phần tử mất O(log k) và đỉnh heap luôn là phần tử lớn thứ k.",
                ["Đảm bảo O(log k) mỗi thao tác add", "Xử lý đúng trường hợp k = 1 và phần tử trùng"],
            ),
        ]
        for item in queue:
            conn.execute(
                """
                INSERT INTO moderation_queue
                (id, kind, title, source, topic, competency, difficulty, created_at, reference, criteria_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (*item[:9], json.dumps(item[9], ensure_ascii=False)),
            )
