# DevOrDead — Backend (FastAPI + SQLite + JWT + Docker Sandbox + LLM)

> Nhánh làm việc riêng của đội **Backend** (`backend` → PR → `main`).
> Quy ước repo: trên nhánh `backend` chỉ chỉnh sửa các file nằm bên trong thư mục `backend/` để tránh xung đột với nhánh `frontend` khi merge lên `main`.

## Chạy cục bộ

Yêu cầu: Python 3.11+, [uv](https://docs.astral.sh/uv/), Docker Engine (bắt buộc cho chạy/chấm mã — BR3).

```bash
cd backend
cp .env.example .env                     # đặt DEVORDEAD_JWT_SECRET, DEVORDEAD_ADMIN_PASSWORD
uv venv .venv
uv pip install --python .venv/bin/python -e ".[dev]"
./sandbox/build-images.sh                # build 4 image sandbox: python, node, cpp, java
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- Health check: `http://127.0.0.1:8000/health` — báo trạng thái LLM, Docker và từng image sandbox.
- OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`
- REST base URL: `http://127.0.0.1:8000/api/v1`; WebSocket: `/ws/interviews/sessions/{id}?token=<JWT>`
  (Vite dev proxy chuyển `/api/*` và `/ws/*` về cổng `8000`).

### Tài khoản quản trị

Khi khởi động, backend tạo (nếu chưa có) tài khoản admin từ `DEVORDEAD_ADMIN_EMAIL` / `DEVORDEAD_ADMIN_PASSWORD`.
Các endpoint `/api/v1/admin/*` yêu cầu tài khoản này (403 với tài khoản thường).

### AI (LLM)

Hai nhà cung cấp, chọn bằng `DEVORDEAD_LLM_PROVIDER`:

- `openai` (mặc định khi có `OPENAI_API_KEY`): endpoint tương thích OpenAI Responses API — đặt `OPENAI_BASE_URL`,
  `OPENAI_API_KEY` trong `.env`. Mô hình chính `DEVORDEAD_LLM_MODEL` (mặc định `gpt-6.2-astra`, dùng chấm báo cáo,
  phân tích CV/JD) và mô hình nhanh `DEVORDEAD_LLM_FAST_MODEL` (mặc định `gpt-6-luna`, dùng cho lượt hỏi của AI
  Interviewer và chấm câu trả lời voice).
- `anthropic`: Claude qua `ANTHROPIC_API_KEY` (hoặc `ant auth login`), mô hình `claude-opus-5-5`.

Mọi lời gọi LLM dùng structured output (Pydantic). Khi **không** có thông tin xác thực, các chức năng AI dùng heuristic dự
phòng và kết quả được gắn nhãn `source: "heuristic"`; lỗi gọi LLM khi đã cấu hình trả về 502 hoặc giữ báo cáo ở
trạng thái `pending` (không âm thầm hạ cấp). `/health` cho biết provider và mô hình đang dùng.
**Không** đưa khóa API vào `.env.example` hay commit `.env`.

### Chuyển giọng nói thành văn bản (STT)

Đặt `DEVORDEAD_GEMINI_API_KEY` để bật transcribe phía máy chủ bằng Gemini (`DEVORDEAD_TRANSCRIBE_MODEL`, mặc định
`gemini-3.5-transcribe`). Trình duyệt ghi âm (MediaRecorder, Opus ~32 kbps) và gửi tới `POST /api/v1/speech/transcribe`
(`file`, `lang` = `vi-VN` | `en-US`). Âm thanh chỉ nằm trong bộ nhớ trong lúc xử lý, **không** được lưu.
Giới hạn 10 MB/đoạn và 20 lần/phút/người dùng. `GET /api/v1/speech/status` cho frontend biết chế độ đang dùng;
khi không có khóa, frontend quay về Web Speech API của trình duyệt (Chrome/Edge).

### Docker Sandbox (BR3)

Mã người dùng **chỉ** chạy trong container: `--network none`, 1 CPU, 256 MB RAM (không swap), `--pids-limit 64`,
root filesystem chỉ-đọc, `/tmp` tmpfs 50 MB, `--cap-drop ALL`, `no-new-privileges`, user `65534`, timeout 3 s/test.
Kết quả kỳ vọng không bao giờ được đưa vào container; dữ liệu test ẩn không trả về client.
Nếu Docker hoặc image chưa sẵn sàng, `/run` và `/submit` trả 503 — không có chế độ chạy ngoài sandbox.

### Đặt lại mật khẩu

`POST /auth/forgot-password` tạo liên kết dùng một lần (TTL `DEVORDEAD_RESET_TOKEN_TTL`) và **gửi qua email**
bằng SMTP khi đặt `DEVORDEAD_SMTP_HOST` (xem các biến `DEVORDEAD_SMTP_*` trong `.env.example`). Email được gửi
sau khi trả response, nên thời gian phản hồi không lộ tài khoản có tồn tại hay không. Khi để trống
`DEVORDEAD_SMTP_HOST` (môi trường dev), liên kết được ghi vào **log máy chủ**. Chỉ hash SHA-256 của token được lưu.

## Kiểm thử

```bash
.venv/bin/pytest -q                  # toàn bộ; test Docker tự bỏ qua nếu thiếu Docker/image
.venv/bin/pytest -q -m "not docker"  # chỉ unit/API test
.venv/bin/pytest -q -m docker        # kiểm thử cô lập sandbox thật (AC/WA/TLE/MLE/RE/CE, mạng, fork bomb…)
```

## Kiến trúc

```text
backend/
├── pyproject.toml
├── .env.example
├── sandbox/                    # Dockerfile.{python,node,cpp,java} + build-images.sh
├── tests/                      # pytest (DB tạm, LLM tắt, sandbox giả lập hoặc Docker thật)
└── app/
    ├── main.py                 # FastAPI app, CORS, lifespan (init DB, sweeper BR1), /health
    ├── config.py               # Biến môi trường (JWT, DB, admin, LLM, sandbox, OAuth)
    ├── database.py             # Lược đồ SQLite + migration nhẹ + dữ liệu danh mục đã duyệt (BR4)
    ├── security.py             # PBKDF2 password, JWT HS256, require_admin, mã hóa Fernet CV/JD
    ├── llm.py                  # Adapter LLM (OpenAI Responses API / Claude): structured output, lỗi có kiểu
    ├── stt.py                  # Speech-to-text qua Gemini API (âm thanh không lưu)
    ├── ai.py                   # Chức năng AI miền: chấm voice, interviewer, đánh giá phỏng vấn, CV/JD
    ├── sandbox.py              # Docker runner: harness 4 ngôn ngữ, verdict AC/WA/TLE/MLE/RE/CE
    └── routers/
        ├── auth.py             # UC01: register, login, OAuth2 (Google/GitHub), forgot/reset password, me
        ├── profile.py          # UC02–03: target, cv-jd/analyze, context (GET/DELETE), skills
        ├── knowledge.py        # UC04–06: tree theo Role/Level, voice-session, voice/evaluate, attempts
        ├── coding.py           # UC07–09: problems, run, submit, submissions
        ├── interview.py        # UC10–13: sessions, turns, hint, code, run, finalize + WS; hard-stop BR1
        ├── assessment.py       # UC14–16: dashboard, reports (pending/done), regrade, reevaluations, roadmap
        ├── speech.py           # status, transcribe (STT phía máy chủ, rate limit theo người dùng)
        └── admin.py            # UC17–18: taxonomy, moderation, reevaluations (resolve)
```

## Sai khác so với thiết kế

- CSDL: dùng **SQLite** (đã chuẩn hóa bảng theo người dùng: `user_competencies`, `user_topic_stats`, `voice_attempts`, …)
  thay vì PostgreSQL trong tài liệu thiết kế — đủ cho phạm vi đồ án, một tiến trình.
- Speech-to-text: transcribe phía máy chủ bằng Gemini khi có khóa, nếu không thì dùng Web Speech API của trình duyệt.
  Các API chấm điểm vẫn nhận văn bản kèm `inputSource` (`speech`/`text`); không lưu tệp âm thanh.
