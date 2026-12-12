<div align="center">

# DevOrDead

**Nền tảng luyện phỏng vấn IT với AI: phỏng vấn kỹ thuật và HR, luyện kiến thức bằng giọng nói, chấm code trong Docker sandbox.**

[![CI](https://github.com/khang1108/devordead/actions/workflows/ci.yml/badge.svg)](https://github.com/khang1108/devordead/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-20%2B-5FA04E?logo=nodedotjs&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)

[Tính năng](#tính-năng) · [Ảnh chụp](#ảnh-chụp-màn-hình) · [Kiến trúc](#kiến-trúc) · [Bắt đầu nhanh](#bắt-đầu-nhanh) · [Kiểm thử](#kiểm-thử) · [Tài liệu](#tài-liệu)

<img src="docs/assets/readme/interview-technical.webp" alt="Phòng phỏng vấn Technical: AI Interviewer, transcript, Monaco editor và kết quả Docker sandbox" width="100%">

</div>

DevOrDead là đồ án môn Nhập môn Công nghệ Phần mềm của một nhóm 4 sinh viên. Ứng viên đặt mục tiêu nghề nghiệp, luyện kiến thức bằng giọng nói, giải bài lập trình trong sandbox, phỏng vấn mô phỏng với AI và nhận báo cáo năng lực. Quản trị viên quản lý danh mục tri thức, kiểm duyệt nội dung và xử lý yêu cầu chấm lại.

## Tính năng

- **Phỏng vấn Technical (live coding).** AI Interviewer hỏi theo lượt qua WebSocket. Ứng viên viết code trên Monaco và chạy thử trong sandbox. Phiên dừng cứng ở hạn chót phía máy chủ (**BR1**).
- **Phỏng vấn HR bằng tiếng Anh.** Câu hỏi hành vi theo STAR, có phụ đề trực tiếp và theo dõi tiến độ STAR.
- **Luyện kiến thức bằng giọng nói.** Kho tri thức theo Role/Level. Câu trả lời được chấm theo rubric và có câu hỏi đào sâu. STT dùng Gemini, hoặc Web Speech API của trình duyệt khi không có khóa.
- **Luyện code và Exam mode.** Ngân hàng bài tập dùng 4 ngôn ngữ (Python, JavaScript, C++, Java). Exam mode chạy toàn màn hình, có đồng hồ đếm ngược và ghi nhận sự kiện rời tab, thoát fullscreen, dán mã từ ngoài. Máy chủ tự tính lại mức nghi vấn.
- **Docker sandbox cô lập (BR3).** Container chạy với `--network none`, 1 CPU, 256 MB RAM, root filesystem chỉ đọc, `--cap-drop ALL` và timeout từng test. Hệ thống không có chế độ chạy ngoài sandbox.
- **Báo cáo năng lực (BR2).** Sandbox chấm tính đúng của code. LLM chấm lập luận riêng từ transcript. Ứng viên có thể gửi yêu cầu đánh giá lại cho từng tiêu chí. Hệ thống còn có lộ trình học và dashboard.
- **Hồ sơ và CV/JD.** Tải CV (`.pdf`, `.docx`) và JD lên để AI phân tích kỹ năng. Nội dung được mã hóa khi lưu.
- **Quản trị (BR4).** Quản trị viên quản lý danh mục tri thức, kiểm duyệt câu hỏi và bài tập do AI đề xuất, và xử lý yêu cầu chấm lại. Chỉ nội dung đã duyệt mới vào ngân hàng chính thức.
- **Tài khoản.** Đăng ký và đăng nhập bằng JWT, có OAuth2 Google/GitHub (tùy chọn) và đặt lại mật khẩu qua email SMTP.

## Ảnh chụp màn hình

| | |
|:---:|:---:|
| <img src="docs/assets/readme/landing.webp" alt="Landing page Three.js"> | <img src="docs/assets/readme/dashboard.webp" alt="Dashboard ứng viên"> |
| Landing page 3D (Three.js + GSAP) | Dashboard: chỉ số luyện tập, mức nắm năng lực, ưu tiên tuần |
| <img src="docs/assets/readme/coding-workbench.webp" alt="Coding workbench với kết quả Accepted"> | <img src="docs/assets/readme/coding-exam-mode.webp" alt="Exam mode"> |
| Coding workbench: bài nộp được chấm trong Docker sandbox | Exam mode: đếm ngược và ghi nhận sự kiện |
| <img src="docs/assets/readme/voice-practice.webp" alt="Luyện giọng nói với phản hồi rubric"> | <img src="docs/assets/readme/interview-hr.webp" alt="Phòng phỏng vấn HR"> |
| Luyện giọng nói: chấm rubric và câu hỏi đào sâu | Phỏng vấn HR bằng tiếng Anh với phụ đề trực tiếp |
| <img src="docs/assets/readme/report.webp" alt="Báo cáo năng lực"> | <img src="docs/assets/readme/admin-moderation.webp" alt="Admin kiểm duyệt nội dung"> |
| Báo cáo: tính đúng của code và lập luận được chấm độc lập (BR2) | Admin: kiểm duyệt nội dung trước khi xuất bản (BR4) |

## Kiến trúc

<p align="center">
  <img src="docs/assets/readme/architecture.png" alt="Sơ đồ kiến trúc DevOrDead" width="100%">
</p>

- **Frontend.** Vite multipage gồm landing page Three.js ở `/` và ứng dụng React 19 ở `/app/` (hash routes như `#/login`, `#/dashboard`). Khi chạy dev, Vite proxy `/api` và `/ws` về cổng `8000`.
- **Backend.** FastAPI expose REST tại `/api/v1` và WebSocket phỏng vấn tại `/ws/interviews/sessions/{id}`. Dữ liệu lưu trong SQLite, xác thực bằng JWT HS256. Mỗi router ứng với một nhóm use case.
- **BR1: dừng cứng.** Hạn chót được chốt khi tạo phiên. Mọi lượt trả lời, snapshot code hay lần chạy sau hạn đều bị từ chối. Một sweeper chạy nền tự kết thúc các phiên quá hạn.
- **BR2: chấm độc lập.** LLM tương thích OpenAI chấm lập luận chỉ từ transcript. Tính đúng của code do sandbox chấm lại trên mã nguồn đã chốt. Khi không có khóa LLM, hệ thống dùng heuristic dự phòng và gắn nhãn `source: "heuristic"`.
- **BR3: sandbox cô lập.** Mã người dùng chỉ chạy trong container Docker. Nếu thiếu Docker hoặc image, `/run` và `/submit` trả về 503.

Nguồn sơ đồ: [`docs/assets/readme/architecture.html`](docs/assets/readme/architecture.html). Xem thêm [sơ đồ phân lớp](docs/architecture/devordead-layered-architecture.svg) và [sơ đồ workflow](docs/architecture/devordead-workflow-architecture.svg).

## Tech stack

| Lớp | Công nghệ |
| --- | --- |
| Frontend | TypeScript (strict), React 19, React Router 7, Vite, Monaco Editor, Three.js, GSAP, Lenis, Web Audio API |
| Backend | Python 3.11+, FastAPI, Uvicorn, SQLite, PBKDF2 + JWT, Fernet (cryptography), pypdf, python-docx |
| AI | Endpoint tương thích OpenAI (Responses API, structured output), tùy chọn Anthropic. STT bằng Gemini |
| Sandbox | Docker, các image `devordead-sbx-{python,node,cpp,java}` |
| Kiểm thử | pytest, Vitest + happy-dom, Playwright, GitHub Actions |

## Bắt đầu nhanh

### Yêu cầu

- Python 3.11+ và [uv](https://docs.astral.sh/uv/)
- Node.js 20+ (CI dùng Node 22)
- Docker Engine, cần cho chạy và nộp bài lập trình

### 1. Backend

```bash
cd backend
cp .env.example .env
uv venv .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Kiểm tra tại [`/health`](http://127.0.0.1:8000/health) (trạng thái LLM, STT, Docker và từng image sandbox) và [`/docs`](http://127.0.0.1:8000/docs) (Swagger UI).

Có thể để trống khóa LLM và Gemini khi chạy cục bộ. Chức năng AI sẽ dùng heuristic dự phòng, còn chuyển giọng nói dùng Web Speech API trên Chrome hoặc Edge.

### 2. Sandbox images

```bash
cd backend
./sandbox/build-images.sh   # build 4 image: python, node, cpp, java
```

### 3. Frontend

```bash
cd frontend
cp .env.example .env
npm ci
npm run dev
```

Mở [landing page](http://localhost:5173/) hoặc [ứng dụng](http://localhost:5173/app/).

### Tài khoản demo

Repo không seed sẵn tài khoản demo.

| Vai trò | Cách đăng nhập |
| --- | --- |
| Ứng viên | Mở [`/app/#/login`](http://localhost:5173/app/#/login), chọn **Đăng ký** và tạo một tài khoản thử nghiệm (mật khẩu từ 8 ký tự). |
| Quản trị viên | Đặt `DEVORDEAD_ADMIN_EMAIL` và `DEVORDEAD_ADMIN_PASSWORD` trong `backend/.env`. Backend tạo tài khoản này khi khởi động nếu nó chưa tồn tại. |

## Cấu hình

Các biến chính trong `backend/.env.example`. Không commit `.env`.

| Biến | Mục đích |
| --- | --- |
| `DEVORDEAD_JWT_SECRET` | Khóa ký JWT, bắt buộc thay khi triển khai |
| `DEVORDEAD_DB_PATH` | Đường dẫn file SQLite |
| `DEVORDEAD_CORS_ORIGINS`, `DEVORDEAD_FRONTEND_URL`, `DEVORDEAD_BACKEND_URL` | Origin được phép và URL công khai |
| `DEVORDEAD_ADMIN_EMAIL`, `DEVORDEAD_ADMIN_PASSWORD` | Tài khoản quản trị tạo lúc khởi động |
| `DEVORDEAD_DATA_KEY` | Khóa Fernet mã hóa CV/JD. Để trống thì suy ra từ JWT secret |
| `DEVORDEAD_LLM_PROVIDER` | `openai` hoặc `anthropic` |
| `OPENAI_BASE_URL`, `OPENAI_API_KEY` | Endpoint và khóa tương thích OpenAI |
| `DEVORDEAD_LLM_MODEL`, `DEVORDEAD_LLM_FAST_MODEL` | Mô hình chính (chấm báo cáo, CV/JD) và mô hình nhanh (lượt hỏi, chấm voice) |
| `ANTHROPIC_API_KEY` | Khóa khi dùng provider `anthropic` |
| `DEVORDEAD_GEMINI_API_KEY`, `DEVORDEAD_TRANSCRIBE_MODEL` | STT phía máy chủ. Để trống thì frontend dùng Web Speech API |
| `DEVORDEAD_SMTP_*` | Gửi email đặt lại mật khẩu. Để trống host thì liên kết được ghi vào log |
| `DEVORDEAD_SANDBOX_TIMEOUT_PER_CASE` | Timeout mỗi test case trong sandbox (giây) |
| `DEVORDEAD_GOOGLE_*`, `DEVORDEAD_GITHUB_*` | OAuth2 (tùy chọn) |

Frontend (`frontend/.env.example`): `VITE_API_BASE_URL` và `VITE_WS_BASE_URL`.

## Kiểm thử

```bash
# backend/
.venv/bin/pytest -q -m "not docker"   # unit và API test (không gọi LLM/STT thật)
.venv/bin/pytest -q -m docker         # cô lập sandbox với container thật, cần build image trước

# frontend/
npm run typecheck
npm test                              # Vitest
npx playwright install chromium       # chỉ chạy lần đầu
npm run test:e2e                      # Playwright E2E, tự khởi động backend và Vite
npm run build
```

- **Backend:** 110 test pytest, trong đó 15 test mang marker `docker` (AC/WA/TLE/MLE/RE/CE, chặn mạng, fork bomb...). Test patch `app.llm` và `app.stt` thay vì gọi dịch vụ thật.
- **Frontend:** 22 test Vitest (apiClient, STT, audio engine, đếm ngược BR1, LoginScreen, ReportScreen), cùng Playwright E2E cho 3 luồng: nộp bài coding, phỏng vấn Technical và luyện giọng nói.
- **CI:** [`.github/workflows/ci.yml`](.github/workflows/ci.yml) chạy 3 job cho mỗi push và PR vào `main`: backend unit/API, sandbox Docker (BR3) và frontend typecheck/test/build.

## Cấu trúc dự án

```text
devordead/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI app, lifespan (DB, sweeper BR1), /health
│   │   ├── routers/         # auth, profile, knowledge, coding, exam, interview, assessment, admin, speech
│   │   ├── llm.py · ai.py   # adapter LLM và chức năng AI miền
│   │   ├── stt.py           # Gemini speech-to-text
│   │   └── sandbox.py       # Docker runner, verdict AC/WA/TLE/MLE/RE/CE
│   ├── sandbox/             # Dockerfile.{python,node,cpp,java} + build-images.sh
│   └── tests/               # pytest
├── frontend/
│   ├── index.html           # landing page (src/landing)
│   ├── app/index.html       # React SPA (src/app)
│   ├── src/features/        # auth, profile, knowledge, coding, interview, assessment, admin
│   ├── src/shared/          # types, UI, services (apiClient, audio), styles
│   └── e2e/                 # Playwright
├── docs/                    # thiết kế, kiểm thử, hướng dẫn sử dụng, demo, quy trình
└── .github/workflows/ci.yml
```

Chi tiết từng phần: [backend/README.md](backend/README.md) và [frontend/README.md](frontend/README.md).

## Tài liệu

| Tài liệu | Đường dẫn |
| --- | --- |
| Đề xuất dự án | [docs/proposal/Project_Proposal_Final.md](docs/proposal/Project_Proposal_Final.md) |
| Tài liệu thiết kế | [docs/design/24120068_24120151_24120103_24120110.md](docs/design/24120068_24120151_24120103_24120110.md) |
| Báo cáo kiểm thử | [docs/submission/003/](docs/submission/003/) (`.docx`) |
| Hướng dẫn sử dụng | [docs/user-manual/README.md](docs/user-manual/README.md) |
| Kịch bản demo | [docs/demo/DEMO_SCRIPT.md](docs/demo/DEMO_SCRIPT.md) |
| Sơ đồ kiến trúc | [docs/architecture/](docs/architecture/) |
| Ảnh minh chứng | [docs/evidence/](docs/evidence/) |

## Đóng góp

Quy trình nhánh, issue, review và PR của nhóm nằm trong [docs/process/KE_HOACH_GIT_NHOM.md](docs/process/KE_HOACH_GIT_NHOM.md). Quy ước mã nguồn, lệnh build/test và cách đặt tên commit (`feat(backend): ...`, `fix(frontend): ...`, `docs: ...`) nằm trong [AGENTS.md](AGENTS.md). Trước khi mở PR, chạy test của phần bạn sửa và đính kèm ảnh chụp nếu thay đổi giao diện.

## Nhóm phát triển

| Thành viên | MSSV |
| --- | --- |
| Nguyễn Phúc Khang | 24120068 |
| Phạm Minh Trọng | 24120151 |
| Hoàng Trọng Nghĩa | 24120103 |
| Nguyễn Hoàng Nhật | 24120110 |
