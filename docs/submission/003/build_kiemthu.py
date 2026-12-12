"""Generate the Template #3 (Kiểm thử) document for DevOrDead from the course template.

Run from the repository root:
    backend/.venv/bin/python docs/submission/003/build_kiemthu.py
"""
from __future__ import annotations

import copy
from pathlib import Path

import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = ROOT / "docs" / "Template#3-KiemThu-Compact.docx"
OUT = Path(__file__).resolve().parent / "24120068_24120151_24120103_24120110-KiemThu.docx"
EVIDENCE = ROOT / "docs" / "evidence" / "e2e-v2"

MEMBERS = [
    ("24120068", "Nguyễn Phúc Khang", "100"),
    ("24120151", "Phạm Minh Trọng", "100"),
    ("24120103", "Hoàng Trọng Nghĩa", "100"),
    ("24120110", "Nguyễn Hoàng Nhật", "100"),
]

# STT, tên, đối tượng test, ý nghĩa
TEST_LIST = [
    ("TC01", "Xác thực & phân quyền truy cập API", "auth.py, security.py (UC01, NFR03)", "Chặn truy cập ẩn danh (401) và chặn ứng viên gọi API quản trị (403)."),
    ("TC02", "Đặt lại mật khẩu bằng token dùng một lần", "auth.py /forgot-password, /reset-password (UC01-A3)", "Token chỉ dùng được một lần, không lộ qua HTTP, không dò được email tồn tại."),
    ("TC03", "Phân tích CV/JD, mã hóa và xóa dữ liệu", "profile.py, security.py Fernet (UC02, UC03)", "Trích kỹ năng; CV/JD lưu mã hóa; người dùng xóa được; từ chối tệp sai định dạng/giả mạo/quá lớn."),
    ("TC04", "Chấm câu trả lời luyện giọng nói", "knowledge.py /voice/evaluate, ai.py (UC05, UC06)", "Chấm theo rubric, cập nhật mastery riêng từng người, từ chối câu trả lời rỗng."),
    ("TC05", "Nộp bài Accepted qua Docker Sandbox", "sandbox.py, coding.py (UC08, UC09)", "Chấm đúng ở cả 4 ngôn ngữ, gồm test ẩn."),
    ("TC06", "Wrong Answer không lộ dữ liệu test ẩn", "sandbox.py _summarize (BR3, UC09)", "Chỉ hiển thị chi tiết test mẫu; test ẩn chỉ báo đạt/sai."),
    ("TC07", "Cô lập sandbox: TLE, MLE, mạng, fork bomb, CE", "Docker runtime flags (BR3, NFR02)", "Mã độc/sai không vượt giới hạn 3 s, 256 MB, không mạng, không làm sập máy chủ."),
    ("TC08", "Hard-stop phiên phỏng vấn", "interview.py finalize_core, sweeper (BR1, UC12, UC13)", "Hết giờ thì khóa phiên; mã gửi trễ bị bỏ qua; finalize đồng thời chỉ tạo 1 báo cáo."),
    ("TC09", "Chấm độc lập mã và lập luận", "interview.py _grade_report, ReportScreen (BR2, UC14)", "Máy chủ chấm lại snapshot mã; thiếu dữ liệu hiển thị \"Chưa đủ dữ liệu\" thay vì 0."),
    ("TC10", "Yêu cầu đánh giá lại và quản trị viên xử lý", "assessment.py, admin.py (UC16)", "Mỗi tiêu chí 1 yêu cầu mở; chấp nhận cập nhật điểm, giữ điểm cũ, tính lại tổng."),
    ("TC11", "Danh mục tri thức lọc theo Role/Level", "knowledge.py _load_tree (UC04)", "Chỉ hiển thị chủ đề phù hợp vị trí và cấp độ mục tiêu."),
    ("TC12", "Phỏng vấn HR theo STAR", "interview.py turns, ai.interviewer_turn (UC11)", "Lưu lượt hội thoại, theo dõi độ phủ S-T-A-R cộng dồn."),
    ("TC13", "Cấu hình phiên do máy chủ cố định", "interview.py create_session (UC10)", "Thời lượng không hợp lệ bị từ chối (422); chỉ 1 phiên đang mở (409)."),
    ("TC14", "Bỏ qua kết quả test do client gửi lên", "interview.py finalize (BR1, BR3)", "Điểm đúng chỉ đến từ sandbox phía máy chủ."),
    ("TC15", "Cách ly dữ liệu giữa người dùng", "interview.py, assessment.py (NFR03)", "Không xem/sửa được phiên và báo cáo của người khác (404)."),
    ("TC16", "WebSocket chỉ cho chủ phiên", "interview.py /ws (UC12)", "Token sai hoặc không phải chủ phiên bị đóng kết nối (4401/4404)."),
    ("TC17", "Quy tắc danh mục & kiểm duyệt", "admin.py (UC17, UC18, BR4)", "Không xóa nút có lịch sử; nội dung kiểm duyệt chỉ xử lý một lần."),
    ("TC18", "Lớp gọi LLM (OpenAI-compatible / Claude)", "llm.py, ai.py", "Structured output đúng schema; refusal/max_tokens/lỗi API thành lỗi có kiểu; không bịa điểm (502)."),
    ("TC19", "Báo cáo chờ chấm có thể chấm lại", "assessment.py /reports/{id}/regrade", "Báo cáo 'pending' (thiếu sandbox/LLM) được chấm lại khi dịch vụ sẵn sàng."),
    ("TC20", "Sandbox ngừng hoạt động", "coding.py, sandbox.py", "Trả 503, không chạy mã ngoài container."),
    ("TC21", "Chuyển giọng nói thành văn bản (Gemini STT)", "stt.py, speech.py, audioEngine.ts, useDictation (UC05, UC11, UC12)", "Ghi âm được chuyển thành văn bản đúng thuật ngữ; không lưu âm thanh; lỗi đầu vào/dịch vụ có mã lỗi rõ; không có khóa thì dùng Web Speech."),
    ("TC22", "Ngân hàng bài tập chính thức", "coding.py /problems (UC07, BR4, BR3)", "Chỉ hiện bài đã duyệt và chấm được; trạng thái riêng từng người; không lộ test ẩn."),
    ("TC23", "Đồng hồ hard-stop phía giao diện", "useDeadlineCountdown, apiClient (BR1, NFR07)", "Đếm ngược theo giờ máy chủ, không bị đồng hồ máy người dùng kéo dài; lỗi mạng/hết giờ/401 được xử lý."),
]

SPECS = [
    {
        "name": "TC01 – Xác thực & phân quyền truy cập API",
        "uc": "UC01 Đăng nhập; NFR03 Bảo mật",
        "context": "Backend chạy cục bộ (uvicorn :8000) với CSDL tạm. Đã có tài khoản ứng viên candidate@e2e.test và tài khoản quản trị tạo từ biến môi trường.",
        "input": "1) GET /api/v1/reports không gửi token.\n2) Đăng nhập candidate@e2e.test / Candidate123, dùng token gọi GET /api/v1/admin/reevaluations.\n3) Đăng nhập admin, gọi lại cùng endpoint.",
        "expected": "1) 401 Unauthorized.\n2) 403 Forbidden.\n3) 200 OK kèm danh sách yêu cầu.",
        "steps": "1. Gửi request 1 bằng curl.\n2. Gọi POST /auth/login lấy accessToken ứng viên, gửi request 2 với header Authorization: Bearer.\n3. Lặp lại với tài khoản admin.\n4. Chạy thêm pytest tests/test_access_control.py (14 trường hợp).",
        "actual": "anon->reports: 401; candidate->admin: 403; admin: 200. pytest test_access_control.py: 14/14 passed.",
        "result": "Passed",
    },
    {
        "name": "TC02 – Đặt lại mật khẩu bằng token dùng một lần",
        "uc": "UC01 – luồng A3 Quên mật khẩu",
        "context": "Người dùng đã đăng ký với mật khẩu password-123. Chưa tích hợp email: liên kết đặt lại được ghi vào log máy chủ.",
        "input": "POST /auth/forgot-password {email}; POST /auth/reset-password {token, password: \"new-password-456\"} hai lần với cùng token; đăng nhập bằng mật khẩu mới và cũ. Thêm một lần forgot-password với email không tồn tại.",
        "expected": "Phản hồi forgot-password không chứa token; lần reset 1 thành công (200), lần 2 bị từ chối (400); mật khẩu mới đăng nhập được (200), mật khẩu cũ bị từ chối (401); thông báo với email lạ giống hệt email thật.",
        "steps": "1. Gửi forgot-password, lấy token từ log máy chủ.\n2. Gửi reset-password lần 1, rồi lần 2 với cùng token.\n3. Thử đăng nhập bằng mật khẩu mới và mật khẩu cũ.\n4. So sánh thông báo forgot-password giữa email thật và email lạ.",
        "actual": "forgot-password 200, body không có trường token; reset lần 1: 200; lần 2: 400; login mật khẩu mới 200, mật khẩu cũ 401; hai thông báo trùng nhau. (tests/test_auth.py: 7/7 passed)",
        "result": "Passed",
    },
    {
        "name": "TC03 – Phân tích CV/JD, mã hóa và xóa dữ liệu",
        "uc": "UC02 Thiết lập hồ sơ mục tiêu; UC03 Phân tích CV/JD",
        "context": "Ứng viên đã đăng nhập. Không cấu hình ANTHROPIC_API_KEY nên phân tích dùng heuristic có gắn nhãn source = \"heuristic\".",
        "input": "CV dạng .txt/.docx nhắc tới FastAPI, PostgreSQL; JD yêu cầu Python, PostgreSQL, Docker. Các tệp lỗi: cv.exe, cv.pdf có nội dung không phải PDF, tệp > 5 MB, tệp rỗng.",
        "expected": "Trả danh sách kỹ năng matched/missing; cột cv_text_enc, jd_text_enc trong CSDL không chứa văn bản gốc; DELETE /profile/context trả 204 và hasCv = false; tệp lỗi bị từ chối 400 (định dạng/giả mạo/rỗng) và 413 (quá lớn).",
        "steps": "1. POST /profile/cv-jd/analyze với CV + JD.\n2. Đọc trực tiếp bảng user_contexts.\n3. GET rồi DELETE /profile/context.\n4. Gửi lần lượt các tệp lỗi.",
        "actual": "Kỹ năng được trích (FastAPI, PostgreSQL matched; Docker missing); dữ liệu lưu là chuỗi Fernet, không chứa \"FastAPI\"/\"PostgreSQL\"; DELETE 204, hasCv = false; cv.exe 400, PDF giả 400, tệp lớn 413, rỗng 400. Giao diện Hồ sơ hiển thị trạng thái \"Đã lưu mã hóa trên máy chủ\" và nút Xóa dữ liệu CV/JD. (tests/test_profile.py: 4/4 passed)",
        "result": "Passed",
    },
    {
        "name": "TC04 – Chấm câu trả lời luyện giọng nói",
        "uc": "UC05 Luyện kiến thức bằng giọng nói; UC06 Nhận phản hồi theo rubric",
        "context": "Ứng viên mở /app/#/practice/voice, chủ đề Indexing (câu 1/5). Câu trả lời đến từ ghi âm (chuyển thành văn bản – xem TC21) hoặc nhập văn bản; API chấm điểm nhận văn bản kèm inputSource.",
        "input": "Câu trả lời: \"Index B-Tree giúp tìm kiếm theo khóa với độ phức tạp O(log n); nên đánh index cho cột hay lọc, nhưng index làm chậm ghi và tốn bộ nhớ. Composite index tuân theo quy tắc leftmost prefix.\" Thêm trường hợp transcript rỗng và topicId không tồn tại.",
        "expected": "Điểm 0–10, danh sách ý đúng/thiếu/sai, câu hỏi đào sâu; nhãn nguồn chấm (LLM/Heuristic); mastery chỉ cập nhật cho người trả lời; rỗng → 400, chủ đề sai → 404.",
        "steps": "1. Đăng nhập, mở màn hình luyện giọng nói.\n2. Nhập câu trả lời, bấm \"Gửi câu trả lời văn bản\".\n3. Quan sát khung Phản hồi & Rubric.\n4. Chạy tests/test_knowledge.py cho các trường hợp lỗi và cách ly mastery.",
        "actual": "Điểm 7.4/10, ý đúng: \"Có dùng thuật ngữ chuyên môn: index, b-tree, composite\", có câu đào sâu; badge \"Heuristic\" (chưa cấu hình LLM). Rỗng → 400, chủ đề sai → 404; mastery của người dùng khác không đổi. (Hình: 09-voice-practice-feedback.png)",
        "result": "Passed",
        "image": "09-voice-practice-feedback.png",
    },
    {
        "name": "TC05 – Nộp bài Accepted qua Docker Sandbox",
        "uc": "UC08 Viết mã; UC09 Chạy thử và nộp bài",
        "context": "Docker 29.8.2, đã build 4 image devordead-sbx-{python,node,cpp,java}:1. Bài #001 Two Sum: 2 test mẫu + 3 test ẩn.",
        "input": "Lời giải bảng băm O(n) bằng Python (giao diện) và Java (gọi run_suite), chế độ submit.",
        "expected": "Verdict Accepted, 5/5 test đạt, mỗi test trong giới hạn 3 s/256 MB, container bị hủy sau khi chạy.",
        "steps": "1. Mở /app/#/problems/001, nhập lời giải Python, bấm Submit.\n2. Xem tab Kết quả Sandbox.\n3. Gọi run_suite(\"001\", \"java\", code, \"submit\").\n4. Chạy pytest -m docker test_accepted_in_all_languages (4 ngôn ngữ).",
        "actual": "Python: Accepted, 5/5 Passed, 1055 ms tổng, RAM đỉnh 10.5 MB, \"exit 0 · container destroyed\". Java: Accepted, 412 ms, 26.1 MB. pytest: Python/JavaScript/C++/Java đều passed. (Hình: 01-problem-submit-docker.png)",
        "result": "Passed",
        "image": "01-problem-submit-docker.png",
    },
    {
        "name": "TC06 – Wrong Answer không lộ dữ liệu test ẩn",
        "uc": "UC09 Chạy thử và nộp bài; BR3",
        "context": "Như TC05. Lời giải sai cố định trả về [0, 1].",
        "input": "class Solution: def twoSum(self, nums, target): return [0, 1] — chế độ submit.",
        "expected": "Verdict WA; test mẫu sai hiển thị \"Nhận … · Kỳ vọng …\"; test ẩn sai chỉ báo sai, không hiển thị input/kỳ vọng; dữ liệu kỳ vọng không được đưa vào container.",
        "steps": "1. Gọi run_suite(\"001\", \"python\", code, \"submit\").\n2. Kiểm tra trường detail của từng test.\n3. Chạy test_wrong_answer_hides_hidden_test_data và test_expected_outputs_never_enter_the_harness.",
        "actual": "verdict=WA, \"2 / 5 đạt · WA\"; Test 2 (mẫu): \"Nhận [0, 1] · Kỳ vọng [1, 2]\"; Test 4, 5 (ẩn): \"Kết quả sai ở test ẩn (không hiển thị dữ liệu).\"; harness sinh ra không chứa giá trị kỳ vọng.",
        "result": "Passed",
    },
    {
        "name": "TC07 – Cô lập sandbox: TLE, MLE, mạng, fork bomb, CE",
        "uc": "UC09; BR3 Zero-trust; NFR02 Giới hạn tài nguyên",
        "context": "Container chạy với --network none, --cpus 1, --memory 256m (không swap), --pids-limit 64, root filesystem chỉ đọc, /tmp tmpfs 50 MB, --cap-drop ALL, user 65534, timeout 3 s/test.",
        "input": "Năm đoạn mã: vòng lặp vô hạn; cấp phát bộ nhớ vô hạn; mở socket tới 1.1.1.1:80; while True: os.fork(); mã C++ thiếu dấu chấm phẩy.",
        "expected": "Lần lượt: TLE; MLE (bị kill), test sau bị bỏ qua; lỗi mạng (RE); fork bị chặn (RE), máy chủ không bị ảnh hưởng; CE. Không trường hợp nào làm treo backend.",
        "steps": "1. Gọi run_suite(\"001\", lang, code, \"run\") cho từng đoạn mã.\n2. Ghi lại verdict, thời gian, RAM, exit.\n3. Chạy pytest -m docker (15 test, gồm read-only rootfs và uid 65534).",
        "actual": "TLE: \"0 / 2 đạt · TLE\", 6579 ms (2 × 3 s). MLE: RAM 256.0 MB, \"SIGKILL (137)\", Test 2 skipped. Mạng: RE \"OSError: [Errno 101] Network unreachable\". Fork bomb: RE \"BlockingIOError: [Errno 11] Resource temporarily unavailable\", 168.2 MB. C++: CE \"Lỗi biên dịch\". pytest -m docker: 15/15 passed (110 s).",
        "result": "Passed",
    },
    {
        "name": "TC08 – Hard-stop phiên phỏng vấn",
        "uc": "UC12 Phỏng vấn kỹ thuật; UC13 Kết thúc phiên; BR1",
        "context": "Phiên Technical 15 phút. Máy chủ cố định deadline_at, ân hạn 10 s; vòng quét tự đóng phiên quá hạn mỗi 15 s. Kiểm thử đặt deadline về quá khứ.",
        "input": "1) Sau deadline: gửi lượt hội thoại, lưu mã, xin gợi ý.\n2) Snapshot cuối được xác nhận: \"# CORRECT solution\"; sau deadline + 40 s client gửi finalize kèm \"# wrong code typed after hard-stop\".\n3) Sáu luồng gọi finalize_core đồng thời.",
        "expected": "1) Cả ba trả 409.\n2) end_reason = hard-stop; báo cáo chấm snapshot đã xác nhận, bỏ mã gửi trễ.\n3) Đúng một reportId, mọi luồng nhận cùng reportId.",
        "steps": "1. Tạo phiên, PUT /code, đặt deadline_at về quá khứ.\n2. Gửi các request ở mục 1.\n3. Gọi finalize với mã trễ, đọc bảng interview_sessions và reports.\n4. Chạy 6 thread finalize đồng thời, gom reportId; lặp 15 lần.",
        "actual": "1) turns 409, code 409, hint 409. 2) end_reason = hard-stop, code_snapshot = \"# CORRECT solution\". 3) Lần chạy đầu PHÁT HIỆN LỖI: các luồng thua trả reportId = None (đọc dòng trước khi luồng thắng commit) → tập kết quả {None, r-2eb0005e2b}. Đã sửa (đọc lại sau khi tranh chấp thất bại); chạy lại 15/15 lần đều chỉ 1 reportId. Giao diện: đồng hồ đếm theo deadline máy chủ (14:57 / 15:00).",
        "result": "Passed (sau khi sửa lỗi)",
        "image": "02-tech-interview-room.png",
    },
    {
        "name": "TC09 – Chấm độc lập mã và lập luận",
        "uc": "UC14 Xem báo cáo năng lực; BR2",
        "context": "Ứng viên hoàn thành phiên Technical bài #002 Valid Parentheses: mã đúng (đồng bộ lên máy chủ), 1 lượt lập luận ngắn; chủ động kết thúc phiên. Chưa cấu hình LLM.",
        "input": "Snapshot mã Python dùng stack; transcript 1 lượt; client không gửi kết quả test (máy chủ bỏ qua nếu có).",
        "expected": "Báo cáo chuyển từ 'pending' sang 'done'; Tính đúng do sandbox máy chủ chấm lại (gồm test ẩn); Lập luận chấm riêng; tiêu chí thiếu bằng chứng hiển thị \"Chưa đủ dữ liệu\", không tính là 0; tổng điểm là trung bình các thành phần có dữ liệu.",
        "steps": "1. Bắt đầu phiên Technical (15 phút, Dễ).\n2. Viết lời giải, Submit trong phòng, gửi một lượt lập luận.\n3. Bấm \"Kết thúc & lưu snapshot\", xác nhận.\n4. Mở báo cáo, chờ chấm xong.",
        "actual": "Báo cáo r-520cfe7555 \"Hoàn tất\": Tổng 7.3/10; Tính đúng 10.0 (\"Sandbox chấm lại mã nguồn chốt: 5/5 test (gồm test ẩn)\"); Lập luận 4.7 (\"Ước lượng theo độ dài/số lượt trả lời (chưa cấu hình LLM)\"); \"Phân tích độ phức tạp & trường hợp biên\": Chưa đủ dữ liệu. (Hình: 05-report-done.png)",
        "result": "Passed",
        "image": "05-report-done.png",
    },
    {
        "name": "TC10 – Yêu cầu đánh giá lại và quản trị viên xử lý",
        "uc": "UC16 Yêu cầu đánh giá lại",
        "context": "Báo cáo r-520cfe7555 ở trạng thái done. Ứng viên cho rằng lượt trả lời bị nhận dạng giọng nói sai.",
        "input": "Ứng viên: tiêu chí \"Lập luận thuật toán (think aloud)\", lý do \"Lượt trả lời bị nhận dạng giọng nói sai (tạp âm)…\". Quản trị viên: Chấp nhận, điểm mới 7, lý do quyết định.",
        "expected": "Yêu cầu ở trạng thái \"Đang xử lý\"; không gửi được yêu cầu thứ hai cho cùng tiêu chí (409); sau khi chấp nhận: điểm tiêu chí = 7.0, lưu previousScore = 4.7, tính lại Lập luận và Tổng; yêu cầu rời khỏi hàng chờ.",
        "steps": "1. Ứng viên bấm \"Yêu cầu đánh giá lại\", nhập lý do, gửi.\n2. Admin mở /app/#/admin/reevaluations, đối chiếu bằng chứng, nhập điểm 7, bấm \"Chấp nhận & cập nhật điểm\".\n3. Ứng viên gọi GET /reports/r-520cfe7555.",
        "actual": "Hàng tiêu chí hiển thị \"Đang xử lý · Đã gửi yêu cầu\"; hàng chờ admin hiện yêu cầu kèm điểm hiện tại 4.7 và lý do; sau khi chấp nhận hàng chờ trống. API: competency 7.0, previousScore 4.7; reasoning 7.0; overall 8.5. (tests/test_assessment_admin.py kiểm tra thêm ràng buộc 1 yêu cầu mở → 409.) (Hình: 07-admin-reevaluations.png)",
        "result": "Passed",
        "image": "07-admin-reevaluations.png",
    },
]

SPECS.append({
    "name": "TC21 – Chuyển giọng nói thành văn bản (Gemini STT)",
    "uc": "UC05 Luyện kiến thức bằng giọng nói; UC11–UC12 Phỏng vấn (bấm-để-nói)",
    "context": "Backend cấu hình DEVORDEAD_GEMINI_API_KEY, mô hình gemini-3.5-transcribe. Ứng viên đã đăng nhập; trình duyệt Chromium ghi âm bằng MediaRecorder (WebM/Opus 32 kbps). Micro được giả lập bằng đoạn ghi âm mẫu phát qua MediaStream (Playwright) để kết quả lặp lại được.",
    "input": "1) Đoạn 9,6 s tiếng Việt: \"Em sẽ dùng Redis để cache kết quả truy vấn, đặt TTL khoảng năm phút, và dùng Docker Compose để triển khai cùng PostgreSQL.\"\n2) Đoạn 9,8 s tiếng Anh ở màn phỏng vấn HR, khi ô trả lời đã có sẵn \"Situation: our API was slow.\"\n3) Đầu vào lỗi: tệp text/plain, ngôn ngữ fr-FR, tệp > 10 MB, không gửi token; Gemini trả 403/429 hoặc quá thời gian.",
    "expected": "Transcript đúng nội dung, giữ nguyên thuật ngữ tiếng Anh. Ở màn phỏng vấn, văn bản được nối sau phần đã gõ; nút Gửi bị khóa trong lúc ghi âm và chuyển chữ. Âm thanh không được lưu. Đầu vào lỗi trả 415/422/413/401 và không gọi Gemini; lỗi từ Gemini trả 502 kèm thông báo tiếng Việt; không cấu hình khóa thì trả 503 và giao diện dùng Web Speech.",
    "steps": "1. Màn luyện giọng nói: bấm \"Bắt đầu ghi âm\", nói, bấm \"Dừng & gửi câu trả lời\".\n2. Quan sát nhãn \"Đang chuyển giọng nói…\", transcript và phản hồi rubric.\n3. Màn phỏng vấn HR: gõ câu mở đầu, bấm \"🎙 Đọc\", nói, bấm \"Dừng đọc\"; kiểm tra trạng thái nút Gửi.\n4. Chạy tests/test_stt.py và các test frontend audioEngine/transcription.",
    "actual": "Luyện giọng nói: sau 1,2 s ô trả lời hiện \"Em sẽ dùng Redis để cache kết quả truy vấn, đặt TTL khoảng 5 phút và dùng Docker Compose để triển khai cụm PostgreSQL.\" (sai 1 từ: \"cùng\" → \"cụm\"), sau đó LLM chấm và chỉ ra câu trả lời lạc đề. HR: ô trả lời thành \"Situation: our API was slow. In my last project, I led a team of three to migrate our REST API to a GraphQL, which cut response payloads by 40%.\"; nút Gửi khóa khi đang chuyển và mở lại khi xong. Gọi API trực tiếp: 1,1–1,3 s/đoạn. tests/test_stt.py 13/13 passed; test frontend 16/16 passed. (Hình: 11-voice-gemini-stt.png)",
    "result": "Passed",
    "image": "11-voice-gemini-stt.png",
})

# Yêu cầu, nội dung, test case, kiểm thử tự động, kết quả
TRACE = [
    ("UC01", "Đăng ký & đăng nhập", "TC01, TC02", "test_auth.py, test_access_control.py", "Đạt"),
    ("UC02", "Thiết lập mục tiêu nghề nghiệp", "TC03, TC11", "test_profile.py, test_knowledge.py", "Đạt"),
    ("UC03", "Tải lên & phân tích CV/JD", "TC03, TC18", "test_profile.py, test_llm.py", "Đạt"),
    ("UC04", "Duyệt kho tri thức", "TC11", "test_knowledge.py", "Đạt"),
    ("UC05", "Luyện kiến thức bằng giọng nói", "TC04, TC21", "test_knowledge.py, test_stt.py, audioEngine.test.ts, transcription.service.test.ts", "Đạt"),
    ("UC06", "Đánh giá câu trả lời theo rubric", "TC04, TC18", "test_knowledge.py, test_llm.py", "Đạt"),
    ("UC07", "Duyệt ngân hàng bài tập", "TC22", "test_coding_catalog.py", "Đạt"),
    ("UC08", "Viết mã", "TC05", "test_sandbox_docker.py", "Đạt"),
    ("UC09", "Chấm bài qua Sandbox", "TC05, TC06, TC07, TC20", "test_sandbox_docker.py, test_sandbox_unit.py", "Đạt"),
    ("UC10", "Cấu hình phiên phỏng vấn", "TC13", "test_interview.py", "Đạt"),
    ("UC11", "Phỏng vấn HR (hành vi)", "TC12, TC21", "test_interview.py, test_stt.py", "Đạt"),
    ("UC12", "Phỏng vấn kỹ thuật", "TC08, TC16, TC21", "test_interview.py, test_access_control.py", "Đạt"),
    ("UC13", "Kết thúc phiên", "TC08, TC14", "test_interview.py", "Đạt"),
    ("UC14", "Xem báo cáo đánh giá năng lực", "TC09, TC19", "test_interview.py, test_assessment_admin.py", "Đạt"),
    ("UC15", "Xem lộ trình học thích ứng", "TC15", "test_assessment_admin.py", "Đạt"),
    ("UC16", "Yêu cầu đánh giá lại", "TC10", "test_assessment_admin.py", "Đạt"),
    ("UC17", "Quản lý danh mục tri thức", "TC17", "test_assessment_admin.py", "Đạt"),
    ("UC18", "Kiểm duyệt câu hỏi", "TC17", "test_assessment_admin.py", "Đạt"),
    ("BR1", "Hard-stop đúng thời lượng", "TC08, TC14, TC23", "test_interview.py, useDeadlineCountdown.test.tsx", "Đạt"),
    ("BR2", "Chấm độc lập mã và lập luận", "TC09", "test_interview.py", "Đạt"),
    ("BR3", "Mã chỉ chạy trong Sandbox cô lập", "TC05–TC07, TC14, TC20, TC22", "test_sandbox_docker.py, test_sandbox_unit.py, test_coding_catalog.py", "Đạt"),
    ("BR4", "Chỉ dùng ngân hàng đã duyệt", "TC17, TC22", "test_assessment_admin.py, test_coding_catalog.py", "Đạt"),
    ("NFR01", "Độ trễ phản hồi AI ≤ 2,5 s", "Đo thủ công (mục Tổng hợp)", "—", "Chưa đạt: 2,4–4,3 s/lượt"),
    ("NFR02", "Giới hạn tài nguyên Sandbox", "TC07", "test_sandbox_docker.py", "Đạt"),
    ("NFR03", "Bảo mật truy cập, truyền tải", "TC01, TC15, TC16", "test_access_control.py", "Một phần: HTTPS là cấu hình triển khai"),
    ("NFR04", "Mã hóa CV/JD, quyền riêng tư", "TC03, TC15", "test_profile.py, test_access_control.py", "Đạt"),
    ("NFR05", "Tương thích trình duyệt", "TC21", "audioEngine.test.ts", "Một phần: E2E chỉ chạy trên Chromium"),
    ("NFR06", "Tính mô-đun, bảo trì", "—", "CI tách job backend/sandbox/frontend", "Đánh giá qua tài liệu thiết kế"),
    ("NFR07", "Độ tin cậy", "TC08, TC19, TC23", "test_interview.py, test_assessment_admin.py, apiClient.test.ts", "Một phần: không dùng Redis"),
    ("NFR08", "Khả năng sử dụng", "E2E 01–11", "—", "Kiểm tra thủ công có ảnh minh chứng"),
]

SUMMARY = [
    "Kiểm thử tự động backend (pytest): 88/88 test passed (73 unit/API + 15 kiểm thử Docker sandbox thật).",
    "Kiểm thử tự động frontend (Vitest + happy-dom): 16/16 test passed — apiClient, dịch vụ chuyển giọng nói, ghi âm/nhận dạng giọng nói, đồng hồ hard-stop BR1.",
    "CI (GitHub Actions, .github/workflows/ci.yml): mỗi push/PR chạy pytest không Docker, pytest với container sandbox thật, typecheck + test + build frontend.",
    "Kiểm thử E2E trên trình duyệt (Playwright, Vite + FastAPI + Docker): 11 kịch bản có ảnh minh chứng trong docs/evidence/e2e-v2/.",
    "Lỗi phát hiện và đã sửa: (1) finalize đồng thời trả reportId = None cho luồng thua (TC08); (2) nhận dạng giọng nói tự bật trong phòng phỏng vấn ghi đè nội dung ứng viên đang gõ bằng tạp âm — đổi sang chế độ bấm-để-nói, gõ phím sẽ dừng nhận dạng.",
    "LLM: đã chạy thật qua endpoint tương thích OpenAI Responses API (12/12/2026): phân tích CV/JD bằng gpt-6.2-astra (9,7 s, khớp 5/8 kỹ năng JD); chấm voice bằng gpt-6-luna (6,5 s); phỏng vấn HR 2 lượt (2,4–4,3 s/lượt, STAR cộng dồn 4/4) và báo cáo chấm bằng gpt-6.2-astra (tổng 6.0, có bằng chứng từng tiêu chí). Độ trễ lượt hỏi vẫn có lúc vượt mục tiêu NFR01 ≤ 2,5 s. Các đường lỗi (từ chối, cắt token, lỗi xác thực/kết nối) kiểm bằng client giả lập trong tests/test_llm.py.",
    "Chuyển giọng nói thành văn bản: gemini-3.5-transcribe, 1,1–1,3 s cho đoạn 10 s, đúng thuật ngữ tiếng Anh trong câu tiếng Việt (TC21).",
    "Giới hạn: chưa tích hợp gửi email đặt lại mật khẩu; OAuth chỉ kiểm thử trường hợp chưa cấu hình nhà cung cấp; E2E chỉ chạy trên Chromium.",
]


def set_cell(cell, text: str) -> None:
    lines = text.split("\n")
    p0 = cell.paragraphs[0]
    for r in p0.runs[1:]:
        r._r.getparent().remove(r._r)
    if p0.runs:
        p0.runs[0].text = lines[0]
    else:
        p0.add_run(lines[0])
    for extra in cell.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    for line in lines[1:]:
        cell.add_paragraph(line, style=p0.style)
    # Justified text spreads badly in narrow table cells.
    for para in cell.paragraphs:
        para.alignment = WD_ALIGN_PARAGRAPH.LEFT
        fmt = para.paragraph_format
        fmt.first_line_indent = 0
        fmt.line_spacing = 1.1
        fmt.space_before = Pt(0)
        fmt.space_after = Pt(2)
        # The template's placeholder runs are blue italic guidance text; filled content is plain.
        for run in para.runs:
            run.italic = False
            run.font.color.rgb = RGBColor(0, 0, 0)


def main() -> None:
    d = docx.Document(str(TEMPLATE))
    paras = d.paragraphs
    t_members, t_list, t_spec, t_spec2 = d.tables[:4]

    # 1. Member table
    for row, (mssv, name, pct) in zip(t_members.rows[1:], MEMBERS):
        for cell, val in zip(row.cells, (mssv, name, pct, "")):
            set_cell(cell, val)

    # 2. Test case list
    tmpl_row = t_list.rows[1]
    for i, (code, name, target, meaning) in enumerate(TEST_LIST):
        row = tmpl_row if i == 0 else t_list.add_row()
        for cell, val in zip(row.cells, (str(i + 1), f"{code} – {name}", target, meaning)):
            set_cell(cell, val)

    # 3. Spec section: replace placeholders, rebuild "Test case N" headings + tables
    intro_list = next(p for p in paras if p.text.startswith("[Liệt kê tên"))
    intro_list.text = (
        f"Bảng dưới liệt kê {len(TEST_LIST)} test case chính, ánh xạ tới use case và quy tắc nghiệp vụ trong tài liệu đặc tả. "
        "Mỗi test case được hiện thực bằng kiểm thử tự động (backend/tests) và/hoặc kịch bản E2E trên giao diện."
    )
    intro_spec = next(p for p in paras if p.text.startswith("[Sinh viên chọn"))
    intro_spec.text = (
        f"Phần này đặc tả {len(SPECS)} test case quan trọng nhất (TC01–TC10 và TC21), bao phủ xác thực, dữ liệu CV/JD, "
        "luyện giọng nói, chuyển giọng nói thành văn bản, Docker Sandbox (BR3), hard-stop (BR1), chấm độc lập (BR2) và "
        "đánh giá lại. Actual Output ghi kết quả chạy thật ngày 11–12/12/2026 trên môi trường cục bộ (Arch Linux, "
        "Docker 29.8.2, Python 3.12, Node 26)."
    )

    heading_tmpl = next(p for p in paras if p.style.name == "Heading 3" and p.text.strip() == "Test case 1")
    # remove old Test case 1/2 headings and their tables
    for p in [p for p in paras if p.style.name == "Heading 3" and p.text.strip().startswith("Test case")]:
        if p is not heading_tmpl:
            p._p.getparent().remove(p._p)
    spec_xml = copy.deepcopy(t_spec._tbl)
    t_spec._tbl.getparent().remove(t_spec._tbl)
    t_spec2._tbl.getparent().remove(t_spec2._tbl)

    anchor = heading_tmpl._p
    heading_xml = copy.deepcopy(heading_tmpl._p)
    insert_after = anchor
    first = True
    for spec in SPECS:
        h = anchor if first else copy.deepcopy(heading_xml)
        if not first:
            insert_after.addnext(h)
        first = False
        hp = Paragraph(h, heading_tmpl._parent)
        for r in hp.runs[1:]:
            r._r.getparent().remove(r._r)
        hp.runs[0].text = spec["name"]
        tbl_xml = copy.deepcopy(spec_xml)
        h.addnext(tbl_xml)
        table = Table(tbl_xml, heading_tmpl._parent)
        values = [spec["name"], spec["uc"], spec["context"], spec["input"], spec["expected"], spec["steps"], spec["actual"], spec["result"]]
        for row, val in zip(table.rows, values):
            set_cell(row.cells[1], val)
        for run in table.rows[0].cells[1].paragraphs[0].runs:  # header row sits on the blue band
            run.bold = True
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        insert_after = tbl_xml
        if spec.get("image") and (EVIDENCE / spec["image"]).exists():
            pic_p = OxmlElement("w:p")
            tbl_xml.addnext(pic_p)
            pp = Paragraph(pic_p, heading_tmpl._parent)
            pp.add_run().add_picture(str(EVIDENCE / spec["image"]), width=Cm(15.5))
            cap_p = OxmlElement("w:p")
            pic_p.addnext(cap_p)
            cp = Paragraph(cap_p, heading_tmpl._parent)
            cr = cp.add_run(f"Hình: {spec['image']} – minh chứng E2E cho {spec['name'].split(' – ')[0]}")
            cr.italic = True
            insert_after = cap_p

    h2_tmpl = next(p for p in paras if p.style.name == "Heading 2")._p

    # 4. Requirement -> test case traceability matrix
    th = copy.deepcopy(h2_tmpl)
    insert_after.addnext(th)
    thp = Paragraph(th, heading_tmpl._parent)
    for r in thp.runs[1:]:
        r._r.getparent().remove(r._r)
    thp.runs[0].text = "Ma trận truy vết yêu cầu – kiểm thử"
    tp = OxmlElement("w:p")
    th.addnext(tp)
    Paragraph(tp, heading_tmpl._parent).add_run(
        "Mỗi use case, quy tắc nghiệp vụ và yêu cầu phi chức năng trong tài liệu đặc tả được ánh xạ tới test case "
        "và tệp kiểm thử tự động tương ứng (backend/tests/*.py, frontend/src/**/*.test.ts[x]). NFR09–NFR10 là ràng buộc "
        "về tài liệu và môn học nên không kiểm thử bằng phần mềm."
    )
    trace = d.add_table(rows=1, cols=5)
    trace.style = t_list.style
    for cell, val in zip(trace.rows[0].cells, ("Yêu cầu", "Nội dung", "Test case", "Kiểm thử tự động", "Kết quả")):
        set_cell(cell, val)
        for run in cell.paragraphs[0].runs:
            run.bold = True
    for row_vals in TRACE:
        row = trace.add_row()
        for cell, val in zip(row.cells, row_vals):
            set_cell(cell, val)
    widths = (Cm(1.5), Cm(3.6), Cm(3.0), Cm(6.0), Cm(2.9))
    trace.autofit = False
    for grid_col, width in zip(trace._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        grid_col.set(qn("w:w"), str(int(width.twips)))
    for row in trace.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = width
            for para in cell.paragraphs:
                for run in para.runs:
                    run.font.size = Pt(9.5)
    # Repeat the header row when the matrix spans pages.
    tr_pr = trace.rows[0]._tr.get_or_add_trPr()
    hdr = OxmlElement("w:tblHeader")
    hdr.set(qn("w:val"), "true")
    tr_pr.append(hdr)
    tp.addnext(trace._tbl)
    insert_after = trace._tbl

    # 5. Summary section after the specs
    h2 = copy.deepcopy(h2_tmpl)
    insert_after.addnext(h2)
    h2p = Paragraph(h2, heading_tmpl._parent)
    for r in h2p.runs[1:]:
        r._r.getparent().remove(r._r)
    h2p.runs[0].text = "Tổng hợp kết quả kiểm thử"
    last = h2
    for line in SUMMARY:
        p = OxmlElement("w:p")
        last.addnext(p)
        para = Paragraph(p, heading_tmpl._parent)
        para.style = d.styles["List Paragraph"]
        para.add_run("• " + line)
        last = p

    # Ask Word to refresh the table of contents on open.
    settings = d.settings.element
    upd = settings.find(qn("w:updateFields"))
    if upd is None:
        upd = OxmlElement("w:updateFields")
        settings.append(upd)
    upd.set(qn("w:val"), "true")

    d.save(str(OUT))
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
