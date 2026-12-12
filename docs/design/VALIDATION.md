# Kiểm tra bộ tài liệu Template #2

Ngày: 05/12/2026. Phạm vi: tài liệu và bộ đọc HTML; không phải kiểm thử các tính năng nghiệm thu của ứng dụng.

## Nội dung và cấu trúc

- Đối chiếu các mục của DOCX gốc, yêu cầu phân tích và Q1–Q21 đã duyệt.
- 39 bảng có đặc tả; tất cả xuất hiện trong các lát cắt ERD, không có tên bảng ERD thiếu định nghĩa.
- 55 bảng Markdown được chuyển thành bảng HTML; 11 khối Mermaid giữ nguyên nguồn, 9 khối ERD/flowchart có bộ khám phá quan hệ SVG.
- Bốn ảnh giao diện được nhúng bằng data URL; không có script ngoài hoặc ảnh tải từ mạng.
- Các liên kết tệp nguồn trong tài liệu đều trỏ đến tệp có trong repo.

## Kiểm tra trình duyệt

Chạy nội dung HTML đã sinh bằng Playwright qua `page.setContent`: môi trường công cụ không cho mở `file://` hoặc tạo local HTTP server. Để truyền trang kiểm tra bố cục gọn hơn, bốn data URL ảnh được thay bằng placeholder trong phiên kiểm tra này; artifact bàn giao vẫn giữ ảnh thật. Việc nhúng ảnh thật được kiểm tra riêng trong HTML đã sinh.

| Kiểm tra | Kết quả |
| --- | --- |
| Mở / thu gọn | Tám phần mở đầy đủ và thu gọn được |
| Tìm kiếm | Từ khóa PostgreSQL có kết quả và highlight; từ khóa không tồn tại hiện trạng thái rỗng |
| Lọc bảng | Lọc bảng nguồn còn đúng một hàng phù hợp; xóa bộ lọc khôi phục danh sách |
| Sơ đồ | Chọn nút hiển thị và tô nổi quan hệ tương ứng |
| Mục lục | Không có liên kết nội bộ trỏ tới ID không tồn tại |
| Responsive | Viewport 390 px và 1440 px không cuộn ngang toàn tài liệu |
| Lỗi JavaScript | Không ghi nhận lỗi trong lượt kiểm tra tương tác |

Sequence/state được giữ dưới dạng mã Mermaid, có thể đọc và in; không mô tả chúng như hình đã render đầy đủ. Các nguồn Mermaid vẫn có thể được render bằng công cụ hỗ trợ Mermaid khi cần hình theo ký pháp chuẩn.

## Phần cần nhóm xác nhận

Tỷ lệ đóng góp và chữ ký ở mục 1. Những phép đo phần mềm và cấu hình triển khai trong mục 6 là công việc nghiệm thu tiếp theo, không phải điều kiện để đọc bộ tài liệu này.
