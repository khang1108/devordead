# DevOrDead — Template #2

- [Tài liệu Markdown](Template2_Design.md): nội dung thiết kế chính thức của bộ tài liệu này.
- [HTML tương tác](Template2_Design.html): mở bằng trình duyệt; tìm kiếm, lọc bảng, chọn nút sơ đồ để xem quan hệ, thu gọn từng phần và in.
- [Biên bản thảo luận](Template2_Design_Draft.md): các quyết định đã được duyệt trước khi dựng tài liệu.

HTML nhúng CSS, JavaScript và bốn ảnh giao diện, không tải thư viện từ CDN. ERD/flowchart có bản đồ quan hệ SVG; sequence/state giữ mã Mermaid đọc được ngoại tuyến. Liên kết tài liệu tham chiếu khác cần giữ cấu trúc repo.

Sau khi chỉnh nội dung chính, tái tạo HTML:

```bash
python docs/design/build_html.py
```

Generator cần gói Python `Markdown`; bản HTML đã sinh không cần Python hoặc máy chủ để đọc. `sections/` là các phần nguồn dùng khi cộng tác soạn tài liệu. Nếu chỉnh các phần này, ghép lại trước khi sinh HTML:

```bash
python - <<'PY'
from pathlib import Path
root = Path('docs/design')
parts = sorted((root / 'sections').glob('*.md'))
(root / 'Template2_Design.md').write_text(
    '\n\n'.join(p.read_text(encoding='utf-8').strip() for p in parts) + '\n',
    encoding='utf-8',
)
PY
python docs/design/build_html.py
```

Đây là thiết kế phiên bản nghiệm thu, phân biệt với hiện trạng. Nhóm tự xác nhận tỷ lệ đóng góp và ký mục 1. Kiểm chứng phần mềm trong mục 6 là kế hoạch thực hiện khi triển khai, không phải kết quả kiểm thử đã đạt.
