## 6. Truy vết, kiểm chứng và kế hoạch hiện thực hóa

Phần này bổ sung cho mẫu để nối thiết kế với các yêu cầu đã phân tích. Các kiểm chứng bên dưới là kế hoạch nghiệm thu phần mềm, không phải báo cáo rằng hệ thống hiện tại đã vượt qua tất cả các kiểm thử.

### 6.1. Ma trận yêu cầu chức năng

| UC / F | Thành phần chịu trách nhiệm | Dữ liệu chính | Kiểm chứng quan trọng |
| --- | --- | --- | --- |
| 01 | Auth, OAuth adapters | users, auth_identities, auth_tokens | Đăng ký/login, reset một lần, OAuth thật, thu hồi và phân quyền |
| 02 | Target service | target_profiles, career_roles, experience_levels | Tạo nhiều mục tiêu; chuyển hồ sơ hoạt động đồng thời vẫn tối đa một |
| 03 | Context parser, file service, AI adapter | stored_files, target_context_versions, target_skills | PDF/DOCX thật, giới hạn 5 MB, xác nhận kỹ năng, mã hóa, không dùng tên tệp làm kết quả phân tích |
| 04 | Knowledge service | domains, topics, competencies, role_level_competencies | Lọc đúng Role/Level; không trả điểm của người khác |
| 05–06 | Voice service, STT/LLM/TTS | sessions, conversation_turns, evidence_artifacts, assessments | Lượt nói bền vững, nguồn transcript, feedback có bằng chứng, không hard-stop phỏng vấn |
| 07 | Content service | content_items, content_versions, content_audiences | Chỉ phiên bản đã duyệt; lọc chủ đề/độ khó/role |
| 08–09 | Coding service và sandbox worker | executions, test_cases, execution_test_results | Bốn ngôn ngữ; Run/Submit, không lộ test ẩn; tài nguyên và dọn container |
| 10 | Interview orchestrator | sessions, target_context_versions | 15/30/45 phút, mode/độ khó/context được chốt bởi server |
| 11–12 | Interview orchestrator, voice/coding | conversation_turns, session_problems, executions | HR STAR; Technical vừa nói vừa code; không gộp điểm code và lập luận |
| 13 | Deadline/finalization service | sessions, evidence_artifacts, async_jobs | Deadline không tăng khi reconnect; đóng idempotent; practice mới không sửa bản chốt |
| 14 | Assessment/report service | assessments, assessment_scores, rubric_versions | Bản hiện hành, rubric/model, bằng chứng và “Chưa đủ dữ liệu” |
| 15 | Mastery/roadmap service | user_competencies, user_competency_sources, roadmap_versions, roadmap_items | JD và tiên quyết; loại gián đoạn; giữ bản trước khi cập nhật lỗi |
| 16 | Reevaluation service, admin review | reevaluation_requests, assessment_score_evidence | Một yêu cầu đang xử lý/mục, lý do mới, lịch sử và cập nhật bản hiện hành |
| 17 | Taxonomy admin | catalog, competency_prerequisites, audit_events | Một cha, chống chu trình, không làm hỏng tham chiếu lịch sử |
| 18 | Moderation service | moderation_reviews, content_versions | Phê duyệt nguyên tử, sửa tạo phiên bản, không tự công khai câu hỏi riêng |

### 6.2. Tình huống nghiệm thu trọng yếu

| ID | Tình huống / thao tác | Kết quả mong đợi |
| --- | --- | --- |
| AT01 | Hai yêu cầu đồng thời kích hoạt hai hồ sơ của cùng ứng viên | Chỉ một hồ sơ hoạt động; UI nhận bản đã lưu hoặc conflict rõ ràng |
| AT02 | A luyện competency; B mở dashboard | Năng lực B không thay đổi do lượt luyện A; B không đọc được evidence A |
| AT03 | Sửa bài đã có lượt nộp và duyệt bản mới | Lượt nộp/báo cáo cũ vẫn dùng đề/test/rubric cũ |
| AT04 | Mất mạng sát deadline rồi reconnect | Deadline giữ nguyên; server trả bản đã ACK; không nhận code mới sau hạn |
| AT05 | Timer, client và worker cùng yêu cầu đóng phiên | Một lần chốt; job/kết quả không nhân đôi; code cuối đúng bản đã nhận |
| AT06 | Chạy vòng lặp vô hạn, quá RAM, truy cập mạng, ghi root, spawn/output quá nhiều | Ngắt đúng giới hạn; phân biệt lỗi; không ảnh hưởng API hoặc đọc được secrets; dọn container |
| AT07 | LLM chấm lỗi sau khi phiên kết thúc | Bằng chứng còn nguyên, báo cáo chờ đánh giá; thử lại không đổi thời điểm kết thúc |
| AT08 | STT lỗi, ứng viên nhập văn bản; TTS lỗi | Ghi nguồn input; không chấm phát âm từ text; phụ đề hoạt động, không đánh dấu NFR01 đạt khi chưa đo |
| AT09 | Hai yêu cầu chấm lại cùng mục; admin xử lý đồng thời | Một yêu cầu đang xử lý, một kết quả chốt; audit và bản hiện hành nhất quán |
| AT10 | Chấm lại thay đổi điểm | Giữ điểm cũ để xem; năng lực/lộ trình tính từ bản được chấp nhận, không cộng cả hai |
| AT11 | Phiên gián đoạn và phiên thiếu một tiêu chí | Gián đoạn không cập nhật năng lực; tiêu chí thiếu bằng chứng không thành 0 |
| AT12 | Xóa audio/CV, hết 30 ngày hoặc xóa tài khoản khi job đang chạy | Tệp bị thu hồi; job không ghi lại dữ liệu đã xóa; báo cáo chỉ giữ theo phạm vi xóa đã xác nhận |
| AT13 | Thêm quan hệ tiên quyết tạo chu trình | Từ chối transaction; cây tri thức và lộ trình cũ còn nhất quán |
| AT14 | Lộ trình đang cập nhật thì worker lỗi | Hiển thị bản thành công trước đó và trạng thái chưa cập nhật |
| AT15 | Đo một lượt voice bình thường và lúc fallback | Có cả độ trễ chữ/audio, điều kiện đo; so với NFR01 gốc mà không đánh đồng hai mốc |
| AT16 | Gọi API admin, WS hoặc URL tệp bằng tài khoản khác | Từ chối đúng quyền; không lộ PII/test ẩn trong response/log |

### 6.3. Thứ tự triển khai đề xuất

1. Dựng PostgreSQL, migrations và ràng buộc ownership; chuyển dữ liệu danh mục đã kiểm duyệt. Không chuyển điểm dùng chung thành điểm cá nhân khi không có bằng chứng xác định chủ sở hữu.
2. Hoàn thiện auth/OAuth, hồ sơ mục tiêu và ngữ cảnh có phiên bản; parse CV/JD thật và cơ chế xóa dữ liệu.
3. Dựng hàng đợi/job bền vững, Redis resume và sandbox Docker bốn runtime; xác minh cô lập trước khi nhận mã không tin cậy trên môi trường công khai.
4. Hoàn thiện phiên/lượt hội thoại, provider adapters, server deadline và evidence snapshot; kiểm thử các trường hợp reconnect/đóng đồng thời.
5. Triển khai chấm theo rubric, báo cáo và lịch sử; chấm lại có quản trị viên chốt; tổng hợp năng lực và phiên bản lộ trình.
6. Bổ sung trạng thái UI, kiểm thử AT01–AT16 và NFR; đo latency/chi phí với nhà cung cấp thực tế, ghi kết quả trước nghiệm thu.

Việc xuất tài liệu này không tự triển khai migrations, hạ tầng hoặc tích hợp provider. Các mục thiết kế và kiểm chứng hướng dẫn phần việc lập trình tiếp theo.

### 6.4. Những thông tin nhóm cần hoàn thiện trước khi nộp

- Tỷ lệ đóng góp và chữ ký thành viên ở mục 1.
- Kết quả kiểm thử và đo hiệu năng thực tế, phiên bản runtime/provider được sử dụng khi triển khai.
- Cấu hình trọng số, cửa sổ kết quả gần đây và rubric sau hiệu chỉnh; ghi vào phiên bản cấu hình, không sửa ngầm báo cáo cũ.

## Phụ lục A. Quyết định thiết kế đã thống nhất

| Quyết định | Nội dung được duyệt |
| --- | --- |
| Q1–Q2 | Thiết kế nghiệm thu trong phạm vi đề cương; giữ mẫu và thêm giao diện. Đầu ra cuối là Markdown + HTML tương tác theo yêu cầu mới nhất. |
| Q3–Q5 | Nhiều mục tiêu/một hoạt động; nội dung chung/năng lực cá nhân; hai quyền ứng viên và quản trị viên. |
| Q6–Q8 | Server hard-stop, snapshot/reconnect; chấm lại giữ lịch sử và admin chốt; bốn ngôn ngữ coding. |
| Q9–Q11 | FastAPI chia module, Docker worker qua hàng đợi; PostgreSQL/kho tệp; audio opt-in tối đa 30 ngày. |
| Q12–Q14 | Ngân hàng nội dung có phiên bản và kiểm duyệt; lộ trình theo bằng chứng; hội thoại theo lượt, không ngắt lời AI. |
| Q15–Q17 | Điểm 0–10/rubric/bằng chứng, thiếu dữ liệu không thành 0; fallback/retry; xóa dữ liệu cá nhân và backup ≤30 ngày. |
| Q18–Q21 | Cây tri thức một cha; phiên luyện kiến thức có lịch sử riêng; Technical mô hình nhiều bài/mặc định một; lưu phiên bản rubric/model. |

## Phụ lục B. Tái tạo và đọc bản HTML

Từ thư mục gốc repository:

```bash
python docs/design/build_html.py
```

Nếu môi trường chưa có Python Markdown, cài dependency tài liệu trong môi trường ảo rồi chạy lại:

```bash
python -m venv /tmp/devordead-design-venv
/tmp/devordead-design-venv/bin/pip install Markdown
/tmp/devordead-design-venv/bin/python docs/design/build_html.py
```

Các sơ đồ được vẽ bằng đặc tả Python trong `docs/design/diagrams/src/specs.py`. Khi sửa sơ đồ, chạy lệnh sau trước khi tạo lại HTML; lệnh sinh tệp `*.svg` và danh sách quan hệ `*.json` trong `docs/design/diagrams/`, cập nhật mã SVG nhúng trong Markdown, đồng thời kiểm tra hình học bằng các script của skill `diagram-design`:

```bash
python3 docs/design/diagrams/src/build.py
```

Mở `docs/design/Template2_Design.html` trực tiếp bằng trình duyệt. Bản HTML được sinh có CSS, JavaScript và ảnh cần thiết bên trong để đọc ngoại tuyến; liên kết đến tài liệu nguồn khác vẫn trỏ vào repo. Dùng mục lục để chuyển phần, tìm kiếm để lọc nội dung, bộ khám phá sơ đồ để xem quan hệ, và chức năng in để xuất bản đọc tĩnh. Markdown là nguồn chuẩn; sau chỉnh sửa phải chạy lại generator để đồng bộ HTML.
