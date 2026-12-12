# DevOrDead

DevOrDead là ứng dụng luyện phỏng vấn cho ứng viên công nghệ. Ứng viên có thể đặt mục tiêu nghề nghiệp, luyện kiến thức bằng giọng nói, nộp bài lập trình, mô phỏng phỏng vấn HR hoặc kỹ thuật và xem báo cáo năng lực. Quản trị viên quản lý danh mục, kiểm duyệt nội dung và xử lý yêu cầu đánh giá lại.

## Kiến trúc

```mermaid
flowchart LR
    Browser["Trình duyệt"] --> Frontend["Vite · Landing Three.js · React"]
    Frontend -->|"REST /api/v1 · WebSocket /ws"| Backend["FastAPI"]
    Backend --> Database[("SQLite")]
    Backend --> Sandbox["Docker Sandbox · chạy và chấm mã"]
    Backend -.-> Providers["LLM và chuyển giọng nói · tùy cấu hình"]
```

Vite phục vụ landing page ở `/` và ứng dụng React ở `/app/`. Khi chạy cục bộ, Vite chuyển tiếp request REST đến FastAPI. Ứng dụng dùng WebSocket cho phiên phỏng vấn. Xem [frontend](frontend/README.md), [backend](backend/README.md) và [sơ đồ phân lớp](docs/architecture/devordead-layered-architecture.svg) để đọc thêm.

## Chạy cục bộ

Dùng Node.js 22 LTS (cùng phiên bản chính với CI), Python 3.11 trở lên và [uv](https://docs.astral.sh/uv/). Docker Engine cần cho luồng chạy và nộp bài lập trình.

### Terminal 1 · Backend

```bash
cd backend
cp .env.example .env
uv venv .venv
uv pip install --python .venv/bin/python -r pyproject.toml --extra dev
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Nếu cần chạy hoặc nộp bài lập trình, khởi động Docker rồi chạy `./sandbox/build-images.sh` trong `backend/`. Có thể kiểm tra API và trạng thái sandbox tại [health check](http://127.0.0.1:8000/health), hoặc mở [Swagger UI](http://127.0.0.1:8000/docs) để xem các endpoint.

Có thể chạy cục bộ với các khóa LLM và Gemini để trống. Chức năng AI có chế độ chấm dự phòng theo quy tắc. Chuyển giọng nói sẽ dùng Web Speech API trên trình duyệt có hỗ trợ.

### Terminal 2 · Frontend

```bash
cd frontend
cp .env.example .env
npm ci
npm run dev
```

Mở [landing page](http://localhost:5173/) hoặc [ứng dụng](http://localhost:5173/app/).

## Tài khoản demo cục bộ

| Vai trò | Cách đăng nhập |
| --- | --- |
| Ứng viên | Mở [màn hình đăng nhập](http://localhost:5173/app/#/login), chọn **Đăng ký** và tạo một tài khoản thử nghiệm, ví dụ `candidate@example.test` với mật khẩu bạn tự đặt từ 8 ký tự. |
| Quản trị viên | Đặt `DEVORDEAD_ADMIN_EMAIL` và `DEVORDEAD_ADMIN_PASSWORD` trong `backend/.env` trước lần khởi động đầu tiên với cơ sở dữ liệu mới. Đăng nhập ở cùng màn hình bằng thông tin vừa đặt. |

## Kiểm tra

```bash
# Trong frontend/
npm run typecheck
npm test
npm run build

# Trong backend/
.venv/bin/pytest -q -m "not docker"
```
