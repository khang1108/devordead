# Hướng dẫn sử dụng DevOrDead

Tài liệu dành cho hai nhóm người dùng:

- **Ứng viên**: luyện kiến thức, luyện code trong sandbox, phỏng vấn mô phỏng với AI và xem báo cáo năng lực.
- **Quản trị viên**: quản lý danh mục tri thức, kiểm duyệt nội dung và xử lý yêu cầu chấm lại.

Ảnh chụp lấy từ bản chạy cục bộ (backend FastAPI + frontend Vite) ngày 12/12/2026, không cấu hình LLM, nên phần nhận xét của AI hiển thị ở chế độ dự phòng (heuristic). Khi máy chủ có khóa LLM, nội dung nhận xét sẽ chi tiết hơn nhưng bố cục màn hình giữ nguyên.

## Mục lục

1. [Truy cập hệ thống](#1-truy-cập-hệ-thống)
2. [Ứng viên](#2-ứng-viên)
   - [2.1 Đăng ký, đăng nhập, quên mật khẩu](#21-đăng-ký-đăng-nhập-quên-mật-khẩu)
   - [2.2 Hồ sơ mục tiêu và CV/JD](#22-hồ-sơ-mục-tiêu-và-cvjd)
   - [2.3 Tổng quan](#23-tổng-quan)
   - [2.4 Kho tri thức](#24-kho-tri-thức)
   - [2.5 Luyện giọng nói](#25-luyện-giọng-nói)
   - [2.6 Ngân hàng bài tập và Sandbox](#26-ngân-hàng-bài-tập-và-sandbox)
   - [2.7 Phỏng vấn mô phỏng](#27-phỏng-vấn-mô-phỏng)
   - [2.8 Báo cáo năng lực và yêu cầu chấm lại](#28-báo-cáo-năng-lực-và-yêu-cầu-chấm-lại)
   - [2.9 Lộ trình học](#29-lộ-trình-học)
3. [Quản trị viên](#3-quản-trị-viên)
   - [3.1 Danh mục tri thức](#31-danh-mục-tri-thức)
   - [3.2 Kiểm duyệt nội dung](#32-kiểm-duyệt-nội-dung)
   - [3.3 Yêu cầu chấm lại](#33-yêu-cầu-chấm-lại)
4. [Câu hỏi thường gặp](#4-câu-hỏi-thường-gặp)

---

## 1. Truy cập hệ thống

| Thành phần | Địa chỉ khi chạy cục bộ |
|---|---|
| Trang giới thiệu | `http://localhost:5173/` |
| Ứng dụng web | `http://localhost:5173/app/` |
| API backend | `http://127.0.0.1:8000` (frontend gọi qua proxy `/api`) |

Cách cài đặt và chạy xem `backend/README.md` và `frontend/README.md`. Yêu cầu trình duyệt Chrome, Edge hoặc Firefox bản mới, có micro nếu muốn trả lời bằng giọng nói.

Tài khoản quản trị được tạo khi backend khởi động, lấy từ biến `DEVORDEAD_ADMIN_EMAIL` và `DEVORDEAD_ADMIN_PASSWORD` trong `backend/.env`. Hãy đổi mật khẩu mặc định trước khi triển khai.

---

## 2. Ứng viên

### 2.1 Đăng ký, đăng nhập, quên mật khẩu

**Đăng ký.** Mở `/app/`, chọn thẻ **Đăng ký**, nhập email, mật khẩu (ít nhất 8 ký tự) và nhập lại mật khẩu, rồi bấm **Tạo tài khoản**. Nếu email đã có tài khoản, hệ thống báo lỗi và không tạo trùng.

![Màn hình đăng ký](images/01-dang-ky.jpg)

**Đăng nhập.** Ở thẻ **Đăng nhập**, nhập email và mật khẩu rồi bấm **Đăng nhập**. Có thể dùng **Tiếp tục với Google** hoặc **Tiếp tục với GitHub** nếu máy chủ đã cấu hình OAuth; nút sẽ báo lỗi nếu chưa cấu hình. Khi sai thông tin, hệ thống chỉ báo lỗi chung, không nói rõ sai email hay sai mật khẩu.

![Màn hình đăng nhập](images/02-dang-nhap.jpg)

**Quên mật khẩu.** Nhập email vào ô Email, bấm **Quên mật khẩu?**. Hệ thống luôn hiện cùng một thông báo dù email có tồn tại hay không. Nếu tài khoản tồn tại, một liên kết đặt lại mật khẩu được gửi tới email đó (khi máy chủ cấu hình SMTP; xem biến `DEVORDEAD_SMTP_*` trong `backend/.env.example`). Liên kết chỉ dùng được **một lần** và hết hạn sau 30 phút. Mở liên kết, nhập mật khẩu mới rồi đăng nhập lại.

![Thông báo sau khi yêu cầu đặt lại mật khẩu](images/03-quen-mat-khau.jpg)

### 2.2 Hồ sơ mục tiêu và CV/JD

Vào **Hồ sơ & CV/JD** ở thanh bên trái. Đây là bước nên làm đầu tiên vì câu hỏi, bài tập và lộ trình đều được cá nhân hóa theo hồ sơ này.

1. Ở khung **Vị trí & cấp độ**, chọn vị trí (Backend, Frontend, Fullstack, Mobile, AI Engineer…) và cấp độ (Intern, Fresher, Junior). Có thể ghi công ty mục tiêu.
2. Ở khung **CV & JD**, kéo thả hoặc bấm **Chọn tệp CV** (PDF hoặc DOCX, tối đa 5 MB), rồi dán nội dung mô tả công việc (JD).
3. Bấm **Phân tích CV/JD**. Hệ thống liệt kê các kỹ năng mục tiêu, đánh dấu kỹ năng **Khớp CV** và **Thiếu trong CV**.

![Phân tích CV/JD](images/04-ho-so-phan-tich-cv-jd.jpg)

4. Chỉnh danh sách nếu cần: xóa kỹ năng không đúng, hoặc thêm kỹ năng ở ô **Thêm kỹ năng thủ công** với mức Bắt buộc/Ưu tiên.
5. Bấm **Xác nhận & lưu** cho danh sách kỹ năng và **Lưu hồ sơ mục tiêu** cho vị trí, cấp độ. Thông báo màu xanh xác nhận lộ trình đã được cập nhật.

![Hồ sơ đã lưu](images/05-ho-so-da-luu.jpg)

CV và JD được **mã hóa khi lưu** trên máy chủ. Bấm **Xóa dữ liệu CV/JD** để xóa hẳn khỏi máy chủ.

### 2.3 Tổng quan

Trang **Tổng quan** tóm tắt quá trình luyện tập: số phiên đã luyện, số bài code đã nộp, điểm lập luận trung bình và chuỗi ngày luyện tập. Bên dưới là mức nắm vững theo từng nhóm năng lực (nhóm dưới 40% được đánh dấu **Cần ôn ưu tiên**), lịch điểm danh và danh sách ưu tiên trong tuần.

Từ đây có thể đi nhanh tới **Luyện giọng nói**, **Sandbox** hoặc **Bắt đầu phỏng vấn**.

![Trang tổng quan](images/14-tong-quan.jpg)

### 2.4 Kho tri thức

**Kho tri thức** trình bày cây năng lực Domain → Topic → Competency theo vị trí mục tiêu. Lọc **Ưu tiên từ JD** để chỉ xem chủ đề có trong JD, hoặc **Chưa luyện** để tìm chủ đề còn trống. Chọn một chủ đề để xem số lần đã luyện, điểm trung bình và mức nắm vững từng năng lực, rồi bấm **Bắt đầu luyện giọng nói** hoặc **Xem bài tập liên quan**.

![Kho tri thức](images/15-kho-tri-thuc.jpg)

### 2.5 Luyện giọng nói

**Luyện giọng nói** hỏi 5 câu hỏi mở về một chủ đề, mỗi câu trả lời được chấm ngay theo rubric.

1. Bấm **Nghe câu hỏi (TTS)** để máy đọc câu hỏi, hoặc đọc trên màn hình.
2. Bấm **Bắt đầu ghi âm** và trả lời bằng giọng nói. Trình duyệt sẽ hỏi quyền dùng micro ở lần đầu. Không có micro thì gõ câu trả lời vào ô **Nhập câu trả lời bằng văn bản** rồi bấm **Gửi câu trả lời văn bản**.
3. Khung **Phản hồi & Rubric** bên phải hiện điểm, các điểm đúng về kỹ thuật và một **câu hỏi đào sâu**. Có thể **Trả lời câu đào sâu**, **Trả lời lại câu này** hoặc **Sang câu tiếp**.

![Luyện giọng nói](images/08-luyen-giong-noi.jpg)

Đổi chủ đề bằng nút **Đổi chủ đề** ở góc phải.

### 2.6 Ngân hàng bài tập và Sandbox

**Ngân hàng bài tập** liệt kê bài tập đã được duyệt, lọc theo chủ đề (Hash map, Heap, Sliding window…), vai trò và độ khó. Bấm **Làm bài** hoặc **Chọn ngẫu nhiên**.

![Ngân hàng bài tập](images/06-ngan-hang-bai-tap.jpg)

Trong màn hình làm bài:

- Bên trái là đề bài, ví dụ, ràng buộc và gợi ý phỏng vấn.
- Bên phải là trình soạn thảo. Chọn ngôn ngữ (Python 3, JavaScript, C++, Java) ở góc trên.
- **Run** chạy với test mẫu. **Submit** chạy toàn bộ test, gồm cả test ẩn.
- Code chạy trong **Docker Sandbox** cô lập: không có mạng, giới hạn 256 MB RAM và 3 giây mỗi test. Kết quả hiện ở khung **Kết quả Sandbox**: Accepted, Wrong Answer, TLE (quá thời gian), MLE (quá bộ nhớ), Runtime Error hoặc Compile Error, kèm thời gian và RAM của từng test.

![Làm bài và nộp vào Sandbox](images/07-lam-bai-sandbox.jpg)

Bản nháp code được lưu cục bộ tự động.

### 2.7 Phỏng vấn mô phỏng

**Bước 1: Thiết lập.** Vào **Phỏng vấn mô phỏng** và chọn:

- Vòng phỏng vấn: **HR — Behavioral (EN)** (tiếng Anh, theo khung STAR) hoặc **Technical & Live Coding** (hỏi kiến thức kết hợp giải bài trên trình soạn thảo).
- Thời lượng (15, 30 hoặc 45 phút) và độ khó.
- Bật **Dùng CV/JD làm ngữ cảnh** để câu hỏi bám theo CV và JD.
- Bấm **Kiểm tra micro** và **Phát âm thanh thử**. Nút **Bắt đầu phỏng vấn** chỉ mở khi micro hoạt động.

![Thiết lập phiên phỏng vấn](images/09-thiet-lap-phong-van.jpg)

**Bước 2: Trong phòng phỏng vấn.** Người phỏng vấn AI đặt câu hỏi ở cột trái; trả lời bằng micro hoặc gõ vào ô dưới cùng rồi bấm **Gửi**. Vòng Technical có thêm trình soạn thảo bên phải để giải bài và **Run**/**Submit** vào Sandbox. Có thể bấm **Yêu cầu gợi ý**, nhưng số gợi ý đã dùng được ghi vào báo cáo.

![Phòng phỏng vấn kỹ thuật](images/10-phong-van-ky-thuat.jpg)

Đồng hồ ở góc trên là **hard-stop**: hết giờ thì phiên tự kết thúc, không kéo dài được. Muốn dừng sớm, bấm **Kết thúc & lưu snapshot** và xác nhận.

**Bước 3: Kết thúc.** Khi phiên kết thúc, trình soạn thảo bị khóa, hệ thống chụp lại mã nguồn, transcript và kết quả Sandbox cuối cùng. Sau mốc này, sửa code trong chế độ Practice không làm thay đổi điểm của phiên. Bấm **Xem báo cáo năng lực**.

![Phiên phỏng vấn đã kết thúc](images/11-ket-thuc-phien.jpg)

### 2.8 Báo cáo năng lực và yêu cầu chấm lại

**Báo cáo năng lực** liệt kê lịch sử phiên ở cột trái. Mỗi báo cáo có điểm tổng quan, điểm tính đúng của mã (do Sandbox chấm lại trên mã nguồn đã chốt) và điểm lập luận, cùng bảng điểm theo từng tiêu chí kèm bằng chứng.

![Báo cáo năng lực](images/12-bao-cao-nang-luc.jpg)

Nếu thấy một tiêu chí bị chấm chưa đúng, bấm **Yêu cầu đánh giá lại** ở dòng đó, ghi lý do (bắt buộc) rồi bấm **Gửi yêu cầu**. Mỗi tiêu chí chỉ được gửi tối đa 1 yêu cầu. Trạng thái chuyển thành **Đang xử lý** cho tới khi quản trị viên quyết định.

![Gửi yêu cầu đánh giá lại](images/13-yeu-cau-danh-gia-lai.jpg)

### 2.9 Lộ trình học

**Lộ trình học** được cập nhật theo kết quả đánh giá gần nhất. Thanh tiến độ trên cùng cho biết các chặng (Nền tảng, Cấu trúc dữ liệu, Thuật toán, System Design). Bảng bên dưới là các hoạt động đề xuất, mỗi dòng ghi **Vì sao đề xuất**, loại hoạt động, mức ưu tiên và độ khó. Bấm **Bắt đầu** để vào thẳng hoạt động đó.

![Lộ trình học](images/16-lo-trinh-hoc.jpg)

---

## 3. Quản trị viên

Đăng nhập bằng tài khoản quản trị rồi vào **Trang quản trị** (liên kết ở cuối form đăng nhập, hoặc nút **Quản trị** ở góc phải). Tài khoản ứng viên không vào được các trang này.

### 3.1 Danh mục tri thức

Màn hình có ba cột:

- **Role Family → Role**: nhóm vị trí và vị trí.
- **Domain → Topic → Competency**: cây tri thức.
- **Chi tiết nút**: sửa tên, mô tả, cấp độ, gắn với vai trò; **Thêm nút con**; đổi thứ tự bằng mũi tên.

Nút đang được bài tập hoặc báo cáo tham chiếu nên chọn **Vô hiệu hóa** thay vì **Xóa** để không làm sai lịch sử. Hệ thống chặn tên trùng và quan hệ tiên quyết tạo thành vòng.

![Danh mục tri thức](images/17-admin-danh-muc-tri-thuc.jpg)

### 3.2 Kiểm duyệt nội dung

Câu hỏi và bài tập do AI đề xuất phải được duyệt trước khi vào ngân hàng chính thức. Chọn một mục ở **Hàng chờ**, kiểm tra và chỉnh tiêu đề, nội dung, đáp án tham chiếu, tiêu chí chấm, rồi bấm **Phê duyệt** hoặc **Từ chối**. Câu hỏi AI sinh riêng trong một phiên phỏng vấn không tự động vào kho chung.

![Kiểm duyệt nội dung](images/18-admin-kiem-duyet-noi-dung.jpg)

### 3.3 Yêu cầu chấm lại

Thẻ **Đang chờ** liệt kê các yêu cầu của ứng viên, mỗi yêu cầu có điểm hiện tại, bằng chứng của AI và lý do của ứng viên.

1. Ghi **Lý do quyết định**.
2. Nếu chấp nhận, nhập **Điểm mới** rồi bấm **Chấp nhận & cập nhật điểm**. Nếu không, bấm **Từ chối**.

![Xử lý yêu cầu chấm lại](images/19-admin-xu-ly-cham-lai.jpg)

Yêu cầu đã xử lý chuyển sang thẻ **Chấp nhận** hoặc **Từ chối**. Điểm cũ và quyết định được giữ lại để tra cứu, và báo cáo của ứng viên được cập nhật điểm mới.

![Yêu cầu đã chấp nhận](images/20-admin-da-chap-nhan.jpg)

---

## 4. Câu hỏi thường gặp

**Không nhận được email đặt lại mật khẩu?** Kiểm tra thư mục Spam. Nếu máy chủ chưa cấu hình SMTP (môi trường phát triển), liên kết được ghi vào log của backend thay vì gửi email.

**Nút "Tiếp tục với Google/GitHub" báo chưa cấu hình?** Máy chủ cần `DEVORDEAD_GOOGLE_CLIENT_ID/SECRET` hoặc `DEVORDEAD_GITHUB_CLIENT_ID/SECRET` trong `backend/.env`.

**Run/Submit báo lỗi 503?** Docker chưa chạy hoặc chưa build image sandbox. Chạy `backend/sandbox/build-images.sh`.

**Nút Bắt đầu phỏng vấn bị khóa?** Bấm **Kiểm tra micro** và cho phép trình duyệt dùng micro.

**Nhận xét của AI quá ngắn, có nhãn "Heuristic"?** Máy chủ chưa cấu hình LLM nên đang chấm theo từ khóa. Xem phần LLM trong `backend/.env.example`.
