# DEVORDEAD — TÀI LIỆU THIẾT KẾ

**Môn học:** Nhập môn Công nghệ phần mềm · **Mẫu:** Template #2 — Thiết kế Compact 2019  
**Đề tài:** Nền tảng luyện tập và mô phỏng phỏng vấn IT cá nhân hóa  
**Phiên bản tài liệu:** 1.0 · **Ngày:** 05/12/2026 · **Phạm vi:** Thiết kế phiên bản nghiệm thu

Tài liệu chuyển các yêu cầu F01–F18 / UC01–UC18 thành mô hình quan niệm, kiến trúc, thiết kế dữ liệu và thiết kế giao diện. Nội dung phản ánh các quyết định đã được thống nhất trong buổi thiết kế. Đây là thiết kế đích; không khẳng định mọi thành phần đã được triển khai hoặc đạt chỉ tiêu kiểm thử.

### Cách sử dụng tài liệu

- Markdown là nguồn nội dung chính; HTML đi kèm là bản đọc tương tác, mở trực tiếp và sử dụng ngoại tuyến.
- Mã SVG của các sơ đồ được nhúng trực tiếp trong Markdown nên tệp đọc được độc lập, không cần thư mục ảnh đi kèm. Markdown và HTML hiển thị cùng một hình; bản HTML cho phép chọn khối để làm nổi bật quan hệ, phóng to và xem danh sách quan hệ.
- Giữ nguyên bốn mục của mẫu: đánh giá thành viên, mô hình quan niệm, kiến trúc, dữ liệu. Bổ sung mục 5 về giao diện vì phần giới thiệu của mẫu có yêu cầu nội dung này.
- Các chi tiết như nhà cung cấp AI, image runtime, tham số trọng số và hạ tầng cụ thể là cấu hình triển khai cần kiểm chứng; không mặc định một sản phẩm dịch vụ đã được mua hoặc kết nối.

### Nguồn và thứ tự đối chiếu

| Nguồn | Vai trò |
| --- | --- |
| [Template #2](../Template%232-ThietKe-Compact-2019.docx) | Cấu trúc tài liệu cần hoàn thành |
| [Đề cương chính thức](../proposal/Project_Proposal_Final.md) | Mục tiêu, phạm vi và kế hoạch ban đầu |
| [Báo cáo phân tích](../submission/002/19-24120068-24120103-24120103-24120151.md) | UC01–UC18, BR1–BR4, NFR01–NFR10 |
| [Thuật ngữ nghiệp vụ](../../GLOSSARY.md) | Ngôn ngữ thống nhất |
| `frontend/src/`, `backend/app/` | Đối chiếu hiện trạng triển khai |
| [Biên bản thảo luận](Template2_Design_Draft.md) | Quyết định đã chốt; đầu ra cuối đổi từ DOCX sang Markdown + HTML theo yêu cầu mới nhất |

### Hiện trạng và thiết kế nghiệm thu

| Phạm vi | Hiện trạng mã nguồn | Thiết kế trong tài liệu |
| --- | --- | --- |
| Giao diện | React/TypeScript, landing Three.js, các màn hình và lớp gọi API | Giữ cấu trúc, bổ sung trạng thái và nghiệp vụ đã chốt |
| Backend | FastAPI, SQLite; nhiều trường JSON | FastAPI chia module, PostgreSQL và ràng buộc quan hệ |
| AI/voice | Kịch bản, chấm theo công thức; chưa tích hợp đầy đủ STT/LLM | Adapter STT/LLM/TTS, rubric, bằng chứng, đánh giá có phiên bản |
| Coding | Runner subprocess Python/JavaScript | Docker worker; Python, JavaScript, C++, Java; giới hạn BR3 |
| Cá nhân hóa | Mục tiêu nằm trên người dùng; một số điểm nằm ở taxonomy dùng chung | Nhiều mục tiêu, ngữ cảnh có phiên bản, năng lực và lộ trình theo ứng viên |
| Xác thực | Email/password/JWT; OAuth hiện tạo tài khoản cục bộ minh họa | Luồng OAuth thật và kiểm tra quyền trên REST, WebSocket, tệp |
| Lịch sử | Báo cáo/snapshot JSON, yêu cầu chấm lại ở mức ghi nhận | Bằng chứng chốt, lịch sử chấm, quản trị viên quyết định, cập nhật nhất quán |

## 1. Bảng đánh giá thành viên

| MSSV | Họ và tên | % đóng góp (tối đa 100%) | Chữ ký |
| --- | --- | --- | --- |
| 24120068 | Nguyễn Phúc Khang | Nhóm xác nhận | Thành viên ký |
| 24120151 | Phạm Minh Trọng | Nhóm xác nhận | Thành viên ký |
| 24120103 | Hoàng Trọng Nghĩa | Nhóm xác nhận | Thành viên ký |
| 24120110 | Nguyễn Hoàng Nhật | Nhóm xác nhận | Thành viên ký |

Tên và MSSV được đối chiếu với đề cương; không suy đoán tỷ lệ đóng góp hoặc chữ ký. Đây là phần nhóm cần điền trước khi nộp.
