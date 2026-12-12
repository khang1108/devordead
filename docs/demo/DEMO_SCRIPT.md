# Kịch bản Demo & Hướng dẫn Quay Video — DevOrDead (5–7 phút)

> **Issue:** #10 · **Phụ trách:** Phạm Minh Trọng (`24120151`) · **Review:** Hoàng Trọng Nghĩa (`24120103`)  
> **Thời lượng mục tiêu:** ~6 phút 30 giây (nằm trong khung 5–7 phút)  
> **Định dạng khuyến nghị:** 1920×1080 (1080p), 30 fps, âm thanh micro rõ, zoom trình duyệt 100%

## Liên kết Video Demo
- **Video chính thức:** *(Đính kèm link YouTube Unlisted / Google Drive sau khi hoàn tất quay và hậu kỳ)*
- **Ngày quay / phiên bản:** *(Cập nhật khi đăng video, gắn kèm tag `v1.0-final`)*

---

## 1. Chuẩn bị môi trường & Checklist 60 giây trước khi quay

### Khởi động hệ thống trên DB demo sạch
Sử dụng đường dẫn SQLite riêng để không ảnh hưởng dữ liệu đang làm việc; backend sẽ tự khởi tạo sẵn **5 domain, 6 topic, 14 competency, 6 bài tập (`#001`–`#006`) và 2 mục chờ kiểm duyệt (`q-101`, `q-102`)**.

```bash
# Terminal 1 — Backend (từ thư mục backend/)
cp .env.example .env   # điền DEVORDEAD_JWT_SECRET, DEVORDEAD_ADMIN_EMAIL, DEVORDEAD_ADMIN_PASSWORD (+ LLM/Gemini key nếu dùng)
./sandbox/build-images.sh
DEVORDEAD_DB_PATH="/tmp/devordead-demo-$(date +%s).db" \
  .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```bash
# Terminal 2 — Frontend (từ thư mục frontend/)
npm run dev -- --host 127.0.0.1 --port 5173
```

### Checklist 60 giây trước khi bấm Record
- [ ] **0–10s:** Backend chạy cổng `8000` với DB demo sạch; không có phiên phỏng vấn active cũ còn treo.
- [ ] **10–20s:** Mở `http://127.0.0.1:8000/health` xác nhận `"status": "ok"`, trạng thái `sandbox.docker` + 4 image (`python`, `javascript`, `cpp`, `java`) và trạng thái `llm` / `stt`.
- [ ] **20–30s:** Frontend mở bình thường tại `http://localhost:5173/` và `http://localhost:5173/app/#/login` trên Chrome hoặc Edge (hỗ trợ Web Speech API).
- [ ] **30–40s:** Kiểm tra quyền micro trên `localhost` và thử âm lượng ghi hình (OBS / screen recorder).
- [ ] **40–50s:** Mở sẵn cửa sổ trình duyệt thường (cho ứng viên) + cửa sổ ẩn danh (cho tài khoản Admin để không mất thời gian đăng xuất/đăng nhập). Chuẩn bị sẵn 1 file CV `.pdf` mẫu (≤ 5 MB) không chứa thông tin cá nhân thật.
- [ ] **50–60s:** Tắt thông báo máy tính (Do Not Disturb), đóng tab thừa, mở sẵn đoạn dữ liệu mẫu ở mục 2 bên màn hình phụ.

---

## 2. Dữ liệu chuẩn bị sẵn (Copy-paste nhanh khi quay)

| Hạng mục | Giá trị dùng khi demo |
| :--- | :--- |
| **Tài khoản Ứng viên** | Đăng ký mới trực tiếp khi quay (ví dụ: `demo.candidate@devordead.edu.vn` / `DevOrDead123!`) |
| **Tài khoản Admin** | Khai báo trong `backend/.env` (`DEVORDEAD_ADMIN_EMAIL` / `DEVORDEAD_ADMIN_PASSWORD`), đăng nhập sẵn ở cửa sổ ẩn danh |
| **JD mẫu (UC03)** | `Backend Fresher: Thành thạo Python, PostgreSQL, tối ưu truy vấn và Indexing, thiết kế REST API, làm việc với Docker; ưu tiên có kinh nghiệm Redis caching và xử lý concurrency.` |
| **Câu trả lời Voice (UC05)** | `Index B-Tree trong PostgreSQL tổ chức dữ liệu cân bằng theo thứ tự khóa nên tìm kiếm và range scan đạt O(log n). Planner có thể bỏ qua index khi selectivity thấp hoặc cột bị bọc trong hàm như lower(email), khi đó cần kiểm tra bằng EXPLAIN ANALYZE.` |
| **Think-aloud Technical (UC12)** | `Bài Two Sum có thể giải trong O(n) thời gian và O(n) bộ nhớ phụ bằng hash map lưu giá trị và chỉ số đã duyệt. Với mỗi phần tử, kiểm tra phần bù target - x trước khi chèn để xử lý đúng trường hợp hai phần tử trùng nhau.` |

**Lời giải Python cho Two Sum (`#001`):**
```python
class Solution:
    def twoSum(self, nums, target):
        seen = {}
        for i, x in enumerate(nums):
            need = target - x
            if need in seen:
                return [seen[need], i]
            seen[x] = i
        return []
```

---

## 3. Kịch bản chi tiết theo mốc thời gian (6 phút 30 giây)

### Cảnh 1 · `0:00 – 0:25` — Giới thiệu & Landing Page 3D (`/`)
- **Route:** `http://localhost:5173/`
- **Thao tác:** Cuộn nhanh qua 2–3 cảnh đầu của trang giới thiệu 3D (CV gấp thành máy bay giấy → bản đồ lộ trình → kiến trúc Sandbox/AI), sau đó bấm **Bắt đầu miễn phí**.
- **Lời thoại gợi ý:**
  > "DevOrDead là nền tảng luyện tập và mô phỏng phỏng vấn IT cá nhân hóa theo vị trí ứng tuyển. Thay vì ôn rời rạc từng nơi, ứng viên đi xuyên suốt một vòng khép kín: định vị kỹ năng từ CV/JD, luyện phản xạ kiến thức bằng giọng nói, chấm bài lập trình trong Docker Sandbox cô lập, phỏng vấn mô phỏng thời gian thực với AI và cập nhật lộ trình thích ứng theo bằng chứng."

### Cảnh 2 · `0:25 – 1:15` — Đăng ký, Thiết lập mục tiêu & Phân tích CV/JD (`UC01`–`UC03`, `NFR04`)
- **Route:** `/app/#/login` → `/app/#/profile`
- **Thao tác:**
  1. Ở tab **Đăng ký**, nhập email mới + mật khẩu (≥ 8 ký tự) → bấm **Tạo tài khoản** (chuyển tự động sang `/app/#/profile`).
  2. Khối trái: chọn Role **Backend**, Level **Fresher**, nhập công ty mục tiêu (tùy chọn) → bấm **Lưu hồ sơ mục tiêu** (chỉ vào thông báo *"Đã lưu. Lộ trình đã được cập nhật."*).
  3. Khối phải (chỉ nhanh nhãn `NFR04` mã hóa lưu trữ): chọn tệp CV PDF mẫu (≤ 5 MB), dán đoạn JD mẫu vào ô **Nội dung JD (Mô tả công việc)** → bấm **Phân tích CV/JD**.
  4. Chỉ vào danh sách kỹ năng trích xuất tách rõ **Khớp CV** và **Thiếu trong CV** → bấm **Xác nhận & lưu**.
- **Lời thoại gợi ý:**
  > "Sau khi tạo tài khoản, ứng viên chọn mục tiêu Backend Fresher và tải CV kèm bản mô tả công việc. Hệ thống mã hóa dữ liệu CV/JD ở tầng lưu trữ theo NFR04, tự động đối chiếu kỹ năng đã khớp và kỹ năng còn thiếu để làm ngữ cảnh cá nhân hóa cho toàn bộ quá trình luyện tập."

### Cảnh 3 · `1:15 – 2:05` — Kho tri thức & Luyện tập giọng nói (`UC04`–`UC06`)
- **Route:** `/app/#/knowledge` → `/app/#/practice/voice?topic=indexing`
- **Thao tác:**
  1. Mở **Kho tri thức**, chỉ vào cây `Domain → Topic → Competency` có gắn nhãn ưu tiên **JD** và quy định `BR4`.
  2. Chọn chủ đề **Indexing trong PostgreSQL** → bấm **Bắt đầu luyện giọng nói**.
  3. Đọc câu hỏi đầu tiên, bấm ghi âm trả lời qua micro (hoặc dán câu trả lời mẫu vào ô văn bản nếu muốn đảm bảo sạch âm thanh khi quay) → gửi chấm điểm.
  4. Chỉ vào màn kết quả: bản gỡ băng (transcript), điểm trên thang `/10`, thanh **Điểm độ chính xác kỹ thuật**, các ý đúng / cần bổ sung và khung **Câu hỏi đào sâu (Follow-up)**.
- **Lời thoại gợi ý:**
  > "Thay vì làm trắc nghiệm thụ động, ứng viên chọn chủ đề ưu tiên từ JD như Indexing trong PostgreSQL và trả lời câu hỏi kỹ thuật mở bằng giọng nói. Hệ thống chuyển giọng nói thành văn bản, chấm theo rubric và sinh câu hỏi đào sâu ngay dựa trên phần trả lời."

### Cảnh 4 · `2:05 – 2:55` — Ngân hàng bài tập & Zero-Trust Docker Sandbox (`UC07`–`UC09`, `BR3`)
- **Route:** `/app/#/problems` → `/app/#/problems/001`
- **Thao tác:**
  1. Mở **Bài tập lập trình**, gõ `Two Sum` vào ô tìm kiếm → mở bài **#001. Two Sum**.
  2. Chọn ngôn ngữ **Python 3** trong Monaco Editor, dán lời giải O(n).
  3. Bấm **Run** (chỉ vào kết quả `2 / 2 đạt` trên test mẫu, không ghi điểm nộp bài), sau đó bấm **Submit**.
  4. Chỉ vào bảng **Kết quả Sandbox**: trạng thái `Accepted`, danh sách `5/5 Passed`, thời gian (ms), RAM (MB), và thanh ràng buộc `BR3 / NFR02` (container cô lập `network=none`, 1 vCPU, 256 MB RAM, read-only rootfs, tự hủy sau khi chấm).
  5. Quay nhanh lại `/app/#/problems` cho thấy bài `#001` đã chuyển trạng thái **Đã giải**.
- **Lời thoại gợi ý:**
  > "Ở phân hệ Coding Practice, mọi mã nguồn ứng viên gửi lên đều chạy trong Docker container dùng một lần theo quy tắc Zero-Trust BR3 — không truy cập mạng, giới hạn 1 CPU và 256 MB RAM, hủy ngay sau khi chấm. Sau khi Submit đạt 5/5 test, trạng thái bài tập được cập nhật ngay vào CSDL."

### Cảnh 5 · `2:55 – 4:35` — Phỏng vấn Kỹ thuật & Live Coding thời gian thực (`UC10`, `UC12`, `BR1`)
- **Route:** `/app/#/interview/setup` → `/app/#/interview/technical`
- **Thao tác:**
  1. Tại **Phỏng vấn mô phỏng**, chọn **Technical & Live Coding**, thời lượng `30 phút`, độ khó **Dễ** (để lấy bài Two Sum), bật **Dùng CV/JD làm ngữ cảnh**.
  2. Bấm **Kiểm tra micro** → chờ trạng thái **Micro sẵn sàng** (có thể bấm nhanh **Phát âm thanh thử**) → bấm **Bắt đầu phỏng vấn**.
  3. Trong phòng phỏng vấn: chỉ vào đồng hồ đếm ngược `BR1`, quả cầu trạng thái AI, và thanh kế hoạch 5 chặng.
  4. Nhập/nói lượt think-aloud giải thích ý tưởng + Big-O → bấm **Gửi** → cho thấy phản hồi của AI trên khung **Transcript & gợi ý**.
  5. Bấm **Yêu cầu gợi ý** → cho thấy gợi ý định hướng xuất hiện và bộ đếm tăng thành **Yêu cầu gợi ý (1)**.
  6. Chuyển sang khung **Live Coding**, dán lời giải Python, chờ footer hiện **Đã đồng bộ máy chủ**, rồi bấm **Run** / **Submit** ngay trong phòng phỏng vấn.
  7. Nhấn mạnh quy tắc `BR1 Hard-stop` (có thể chỉ vào nút kích hoạt nhanh `00:00 (BR1)` cho kịch bản demo, hoặc bấm **Kết thúc & lưu snapshot** trên header → xác nhận trong hộp thoại **Kết thúc phiên Technical sớm?**).
- **Lời thoại gợi ý:**
  > "Đây là trọng tâm của hệ thống: phòng phỏng vấn Technical kết hợp Live Coding. Ứng viên vừa trao đổi tư duy thuật toán qua giọng nói, vừa viết mã trên Monaco Editor có tự động đồng bộ máy chủ, và có thể xin gợi ý khi bí. Đồng hồ đếm ngược tuân thủ chính sách BR1 Hard-stop — hết giờ hoặc đóng phiên sẽ niêm phong nguyên vẹn mã nguồn và transcript."

### Cảnh 6 · `4:35 – 5:30` — Snapshot Chỉ đọc (`UC13`), Báo cáo Độc lập (`UC14`, `BR2`) & Phúc khảo (`UC16`)
- **Route:** `/app/#/interview/ended` → `/app/#/reports/{reportId}`
- **Thao tác:**
  1. Tại `/app/#/interview/ended`: chỉ vào tiêu đề **Editor đã khóa & Snapshot nguyên vẹn** (`Read-only · BR1`), bấm lướt qua 3 tab **Mã nguồn (Read-only)**, **Transcript**, **Kết quả test**, chỉ nút **Làm tiếp ở chế độ Practice** tách biệt không đổi điểm phiên, rồi bấm **Xem báo cáo năng lực**.
  2. Tại **Báo cáo năng lực** (chờ trạng thái **Hoàn tất**):
     - Chỉ vào 3 ô trong vùng **Điểm đánh giá**: **Tổng quan**, **Tính đúng của mã** (kèm số test đạt từ sandbox) và **Lập luận** (chấm riêng từ transcript) — nhấn mạnh quy tắc `BR2`.
     - Lướt nhanh bảng **Năng lực theo tiêu chí** (có cột **Bằng chứng**), 3 cột Điểm mạnh / Cần cải thiện / Đề xuất, và 3 tab bằng chứng bên dưới.
  3. Tại một năng lực trong bảng, bấm **Yêu cầu đánh giá lại** (`UC16`), nhập lý do ngắn gọn → bấm **Gửi yêu cầu** → chỉ vào trạng thái **Đang xử lý** và nút **Đã gửi yêu cầu** đã bị khóa (chống gửi trùng).
- **Lời thoại gợi ý:**
  > "Sau khi đóng phiên, snapshot bị khóa chỉ đọc để bảo đảm công bằng. Trên báo cáo năng lực, hệ thống áp dụng BR2 tách độc lập điểm đúng đắn của mã từ sandbox với điểm lập luận từ transcript, kèm bằng chứng cụ thể cho từng tiêu chí. Nếu thấy kết quả chưa thỏa đáng, ứng viên có thể gửi yêu cầu đánh giá lại ngay tại tiêu chí đó."

### Cảnh 7 · `5:30 – 6:00` — Tổng quan Dashboard & Lộ trình Thích ứng (`UC15`)
- **Route:** `/app/#/dashboard` → `/app/#/roadmap`
- **Thao tác:**
  1. Mở **Tổng quan**: cho thấy số phiên đã luyện, bài code đã nộp, biểu đồ/thanh **Mức nắm năng lực** (nổi bật nhóm **Cần ôn ưu tiên**), **Báo cáo gần đây** và lịch luyện tập.
  2. Bấm sang **Lộ trình học**: chỉ dải tiến độ 4 chặng (**Đã hoàn thành** / **Đang học** / **Chưa bắt đầu**), lọc thử tab **Bài tập** / **Giọng nói** và chỉ rõ dòng **Vì sao đề xuất:** gắn trực tiếp với bằng chứng từ các phiên trước.
- **Lời thoại gợi ý:**
  > "Toàn bộ bằng chứng luyện tập và phỏng vấn tự động đổ về Dashboard và Lộ trình học thích ứng. Mỗi mục ưu tiên cao đều giải thích rõ lý do đề xuất dựa trên điểm yếu thực tế thay vì gợi ý cảm tính."

### Cảnh 8 · `6:00 – 6:30` — Cổng Quản trị & Kiểm duyệt Nội dung BR4 (`UC17`–`UC18`)
- **Route (cửa sổ ẩn danh đã đăng nhập Admin):** `/app/#/admin/taxonomy` → `/app/#/admin/moderation`
- **Thao tác:**
  1. Mở **Danh mục tri thức** (`UC17`): mở rộng cây `Domain → Topic → Competency`, chỉ nhanh thao tác thêm/sửa/vô hiệu hóa và **Nhật ký thay đổi**.
  2. Chuyển sang **Kiểm duyệt nội dung** (`UC18`, `BR4`): chọn bài **`q-102` (Kth Largest Element in a Stream)** trong hàng chờ → kiểm tra tiêu đề, đáp án tham chiếu, Topic/Competency → bấm **Phê duyệt**.
  3. Chỉ mục `q-102` chuyển sang danh sách **Đã xử lý**; chuyển nhanh sang danh sách bài tập để cho thấy bài mới đã xuất hiện trong ngân hàng chính thức với mã **`#007`**.
- **Lời thoại gợi ý:**
  > "Cuối cùng là cổng Quản trị: curator quản lý cây tri thức chuẩn theo ngành và kiểm duyệt các nội dung do AI đề xuất theo quy định BR4. Chỉ khi quản trị viên phê duyệt như bài Kth Largest Element vừa rồi, bài tập mới chính thức được xuất bản vào ngân hàng của ứng viên. Cảm ơn thầy cô và các bạn đã theo dõi."

---

## 4. Phương án dự phòng khi gặp sự cố lúc quay

| Tình huống | Biểu hiện thực tế | Cách xử lý minh bạch trong video |
| :--- | :--- | :--- |
| **Máy quay chưa bật Docker / thiếu image** | `/run`, `/submit` trả `503` (*Sandbox chấm tự động chưa phản hồi*); báo cáo Technical ở trạng thái `pending` | Không che giấu: chỉ rõ cơ chế Zero-Trust `BR3` chủ động từ chối thay vì chạy mã trực tiếp trên host; quay phần chấm mã thành công bằng máy có Docker rồi ghép gọn vào Cảnh 4 & Cảnh 6 |
| **Chưa cấu hình LLM API key** | Các API đánh giá trả nhãn `source: "heuristic"` | Chấp nhận được cho bản demo offline — nêu rõ trong lời thoại hệ thống đang chạy chế độ heuristic dự phòng để kiểm chứng luồng end-to-end |
| **Nhà cung cấp LLM trả lỗi mạng** | Trả `502` hoặc report giữ trạng thái `pending` kèm nút **Chấm lại ngay** | Có thể tận dụng để giới thiệu cơ chế bảo toàn bằng chứng và bấm **Chấm lại ngay** sau khi kết nối ổn định |
| **Thiếu Gemini STT key / ồn micro** | Frontend tự quay về Web Speech API (Chrome/Edge) | Dùng Chrome/Edge trên `localhost`; nếu nhận dạng giọng nói sai, dùng ô nhập văn bản dự phòng và nói rõ nguồn đầu vào |

---

## 5. Checklist hậu kỳ trước khi nộp video
- [ ] Tổng thời lượng nằm gọn trong **5–7 phút** (cắt bỏ khoảng trống chờ tải/gõ chậm).
- [ ] Giọng thuyết minh rõ, không tạp âm nền; chữ trên màn hình đọc rõ ở 1080p.
- [ ] Không để lộ file `.env`, khóa API hay mật khẩu thật trong khung hình.
- [ ] Đăng tải video (YouTube Unlisted hoặc Google Drive mở quyền xem) và cập nhật đường link vào đầu file này trước khi đánh dấu hoàn thành Issue #10.
