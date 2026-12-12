## 4. Thiết kế dữ liệu

Phần này đặc tả **CSDL PostgreSQL của phiên bản nghiệm thu dự kiến**, không mô tả migration đã triển khai. Mã nguồn hiện tại dùng SQLite và 13 bảng trong `backend/app/database.py`; các khác biệt được đối chiếu ở mục 4.6. Thiết kế gồm 39 bảng, chia thành sáu nhóm để tách nội dung dùng chung khỏi dữ liệu cá nhân và giữ được nguồn gốc đánh giá.

### 4.1. Quy ước và nguyên tắc

- Tên bảng/cột dùng `snake_case`. Mỗi bảng có khóa chính `id uuid NOT NULL`, trừ bảng nối được nêu khóa ghép; UUID được tạo phía server. Bảng có cột `created_at` sử dụng `timestamptz NOT NULL DEFAULT now()`. Thời điểm được lưu UTC và đổi múi giờ khi hiển thị.
- Trong các bảng đặc tả, **NN** là `NOT NULL`, **N** là cho phép `NULL`, **UQ** là duy nhất. Cột `id` mặc định theo quy ước trên nếu không được liệt kê lại. Kiểu `score` trong mô tả tương ứng `numeric(4,2)` và `CHECK (score BETWEEN 0 AND 10)`; `NULL` nghĩa là chưa đủ bằng chứng, khác 0.
- Danh mục dùng chung không mang `user_id`, số lần luyện hoặc điểm cá nhân. Dữ liệu người học luôn xác định chủ sở hữu. Quan hệ có cùng chủ sở hữu được kiểm tra bằng FK ghép hoặc trigger giao dịch, không chỉ dựa vào client.
- Quan hệ nghiệp vụ dùng FK/bảng nối; `jsonb` dành cho cấu trúc biến đổi như ngữ cảnh đã chốt, cấu hình, phản hồi AI. JSON có phiên bản cấu trúc và được server kiểm tra, không thay thế các khóa quan hệ cần truy vấn.
- FK đến dữ liệu dùng chung mặc định `ON DELETE RESTRICT`: danh mục/nội dung đã được dùng chỉ vô hiệu hóa. Dữ liệu cá nhân phụ thuộc dùng `CASCADE` khi xóa tài khoản; các ngoại lệ và tệp ngoài CSDL được xử lý ở mục 4.5.
- “Bất biến” áp dụng sau khi chốt bằng chứng hoặc duyệt nội dung, **không ngăn việc xóa dữ liệu cá nhân theo yêu cầu hợp lệ**. Không lưu bản sao CV, audio hoặc bí mật truy cập trong snapshot, hàng đợi hay audit log.

### 4.2. Sơ đồ dữ liệu

Các sơ đồ sau là các lát cắt của cùng một mô hình. Quan hệ lặp lại giữa sơ đồ chỉ dùng để nối nhóm; không biểu thị bảng trùng nhau.

#### 4.2.1. Tài khoản, mục tiêu và tri thức

<svg width="976" style="max-width:100%;height:auto" viewBox="0 56 976 564" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="du-lieu-tai-khoan-tri-thuc-title du-lieu-tai-khoan-tri-thuc-desc" data-diagram="du-lieu-tai-khoan-tri-thuc" id="du-lieu-tai-khoan-tri-thuc-root">
<title id="du-lieu-tai-khoan-tri-thuc-title">Tài khoản, mục tiêu và tri thức</title>
<desc id="du-lieu-tai-khoan-tri-thuc-desc">Các bảng tài khoản, xác thực, tệp, hồ sơ mục tiêu, ngữ cảnh CV/JD, danh mục nghề nghiệp và cây tri thức cùng khóa ngoại giữa chúng.</desc>
<defs>
<style>#du-lieu-tai-khoan-tri-thuc-root { --color-paper: #F6F7F8; --color-ink: #111418; --color-muted: #4B5260; --font-sans: 'Geist', system-ui, 'Segoe UI', Roboto, 'Noto Sans', Arial, sans-serif; --font-serif: 'Instrument Serif', 'Noto Serif', Georgia, serif; --font-mono: 'Geist Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', monospace; }
#du-lieu-tai-khoan-tri-thuc-root { font-family: var(--font-sans); color: var(--color-ink); }
#du-lieu-tai-khoan-tri-thuc-root .diagram-container { width: 100%; overflow-x: auto; }
@media print {
#du-lieu-tai-khoan-tri-thuc-root .diagram-container { overflow-x: visible; }
}</style>
<marker id="du-lieu-tai-khoan-tri-thuc-du-lieu-tai-khoan-tri-thuc-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4B5260"/></marker>
<marker id="du-lieu-tai-khoan-tri-thuc-du-lieu-tai-khoan-tri-thuc-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#C42B20"/></marker>
<marker id="du-lieu-tai-khoan-tri-thuc-du-lieu-tai-khoan-tri-thuc-arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#1B6B94"/></marker>
<marker id="du-lieu-tai-khoan-tri-thuc-du-lieu-tai-khoan-tri-thuc-arrow-open" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polyline points="0 0, 8 3, 0 6" fill="none" stroke="#4B5260" stroke-width="1.2"/></marker>
</defs>
<rect x="0" y="56" width="976" height="564" fill="#F6F7F8"/>
<g class="dd-zone"><rect x="12" y="64" width="440" height="396" rx="8" fill="#111418" stroke="#111418" stroke-width="0.8" fill-opacity="0.02" stroke-opacity="0.1"/><rect x="24" y="68" width="122" height="12" rx="2" fill="#F6F7F8"/><text x="85.0" y="77" fill="#57606F" font-size="7" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle" letter-spacing="0.14em">TÀI KHOẢN VÀ MỤC TIÊU</text></g>
<g class="dd-zone"><rect x="524" y="64" width="440" height="288" rx="8" fill="#111418" stroke="#111418" stroke-width="0.8" fill-opacity="0.02" stroke-opacity="0.1"/><rect x="536" y="68" width="118" height="12" rx="2" fill="#F6F7F8"/><text x="595.0" y="77" fill="#57606F" font-size="7" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle" letter-spacing="0.14em">DANH MỤC NGHỀ NGHIỆP</text></g>
<g class="dd-zone"><rect x="524" y="364" width="440" height="196" rx="8" fill="#111418" stroke="#111418" stroke-width="0.8" fill-opacity="0.02" stroke-opacity="0.1"/><rect x="536" y="368" width="74" height="12" rx="2" fill="#F6F7F8"/><text x="573.0" y="377" fill="#57606F" font-size="7" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle" letter-spacing="0.14em">CÂY TRI THỨC</text></g>
<g class="dd-edge" data-edge="0" data-a="U" data-b="AI"><path d="M 104,196 L 104,140" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="1" data-a="U" data-b="AT"><path d="M 184,208 L 224,208 Q 232,208 232,200 L 232,126 Q 232,118 240,118 L 280,118" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="2" data-a="U" data-b="TP"><path d="M 184,228 L 280,228" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="3" data-a="U" data-b="SF"><path d="M 104,240 L 104,296" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="4" data-a="SF" data-b="TCV"><path d="M 184,318 L 280,318" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="5" data-a="TP" data-b="TCV"><path d="M 360,240 L 360,296" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="6" data-a="TCV" data-b="TS"><path d="M 360,340 L 360,396" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="7" data-a="C" data-b="TS"><path d="M 536,418 L 440,418" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="8" data-a="RF" data-b="CR"><path d="M 616,140 L 616,196" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="9" data-a="CR" data-b="TP"><path d="M 536,208 L 440,208" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="10" data-a="EL" data-b="TP"><path d="M 536,308 L 496,308 Q 488,308 488,300 L 488,236 Q 488,228 480,228 L 440,228" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="11" data-a="CR" data-b="RLC"><path d="M 696,204 L 792,204" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="12" data-a="EL" data-b="RLC"><path d="M 696,318 L 720,318 Q 728,318 728,310 L 728,232 Q 728,224 736,224 L 792,224" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="13" data-a="C" data-b="RLC"><path d="M 696,404 L 752,404 Q 760,404 760,396 L 760,252 Q 760,244 768,244 L 792,244" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="14" data-a="C" data-b="PR"><path d="M 696,418 L 792,418" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="15" data-a="C" data-b="PR"><path d="M 696,432 L 792,432" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="16" data-a="T" data-b="C"><path d="M 616,496 L 616,440" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="17" data-a="D" data-b="T"><path d="M 792,518 L 696,518" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="0" data-a="U" data-b="AI"><line x1="99" y1="189" x2="109" y2="189" stroke="#4B5260" stroke-width="1.2"/><line x1="99" y1="183" x2="109" y2="183" stroke="#4B5260" stroke-width="1.2"/><line x1="104" y1="152" x2="110" y2="140" stroke="#4B5260" stroke-width="1.2"/><line x1="104" y1="152" x2="98" y2="140" stroke="#4B5260" stroke-width="1.2"/><circle cx="104" cy="159" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="1" data-a="U" data-b="AT"><line x1="191" y1="203" x2="191" y2="213" stroke="#4B5260" stroke-width="1.2"/><line x1="197" y1="203" x2="197" y2="213" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="118" x2="280" y2="124" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="118" x2="280" y2="112" stroke="#4B5260" stroke-width="1.2"/><circle cx="261" cy="118" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="2" data-a="U" data-b="TP"><line x1="191" y1="223" x2="191" y2="233" stroke="#4B5260" stroke-width="1.2"/><line x1="197" y1="223" x2="197" y2="233" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="228" x2="280" y2="234" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="228" x2="280" y2="222" stroke="#4B5260" stroke-width="1.2"/><circle cx="261" cy="228" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="3" data-a="U" data-b="SF"><line x1="109" y1="247" x2="99" y2="247" stroke="#4B5260" stroke-width="1.2"/><line x1="109" y1="253" x2="99" y2="253" stroke="#4B5260" stroke-width="1.2"/><line x1="104" y1="284" x2="98" y2="296" stroke="#4B5260" stroke-width="1.2"/><line x1="104" y1="284" x2="110" y2="296" stroke="#4B5260" stroke-width="1.2"/><circle cx="104" cy="277" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="4" data-a="SF" data-b="TCV"><line x1="191" y1="313" x2="191" y2="323" stroke="#4B5260" stroke-width="1.2"/><circle cx="202" cy="318" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="318" x2="280" y2="324" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="318" x2="280" y2="312" stroke="#4B5260" stroke-width="1.2"/><circle cx="261" cy="318" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="5" data-a="TP" data-b="TCV"><line x1="365" y1="247" x2="355" y2="247" stroke="#4B5260" stroke-width="1.2"/><line x1="365" y1="253" x2="355" y2="253" stroke="#4B5260" stroke-width="1.2"/><line x1="360" y1="284" x2="354" y2="296" stroke="#4B5260" stroke-width="1.2"/><line x1="360" y1="284" x2="366" y2="296" stroke="#4B5260" stroke-width="1.2"/><circle cx="360" cy="277" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="6" data-a="TCV" data-b="TS"><line x1="365" y1="347" x2="355" y2="347" stroke="#4B5260" stroke-width="1.2"/><line x1="365" y1="353" x2="355" y2="353" stroke="#4B5260" stroke-width="1.2"/><line x1="360" y1="384" x2="354" y2="396" stroke="#4B5260" stroke-width="1.2"/><line x1="360" y1="384" x2="366" y2="396" stroke="#4B5260" stroke-width="1.2"/><circle cx="360" cy="377" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="7" data-a="C" data-b="TS"><line x1="529" y1="423" x2="529" y2="413" stroke="#4B5260" stroke-width="1.2"/><circle cx="518" cy="418" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="452" y1="418" x2="440" y2="412" stroke="#4B5260" stroke-width="1.2"/><line x1="452" y1="418" x2="440" y2="424" stroke="#4B5260" stroke-width="1.2"/><circle cx="459" cy="418" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="8" data-a="RF" data-b="CR"><line x1="621" y1="147" x2="611" y2="147" stroke="#4B5260" stroke-width="1.2"/><line x1="621" y1="153" x2="611" y2="153" stroke="#4B5260" stroke-width="1.2"/><line x1="616" y1="184" x2="610" y2="196" stroke="#4B5260" stroke-width="1.2"/><line x1="616" y1="184" x2="622" y2="196" stroke="#4B5260" stroke-width="1.2"/><circle cx="616" cy="177" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="9" data-a="CR" data-b="TP"><line x1="529" y1="213" x2="529" y2="203" stroke="#4B5260" stroke-width="1.2"/><line x1="523" y1="213" x2="523" y2="203" stroke="#4B5260" stroke-width="1.2"/><line x1="452" y1="208" x2="440" y2="202" stroke="#4B5260" stroke-width="1.2"/><line x1="452" y1="208" x2="440" y2="214" stroke="#4B5260" stroke-width="1.2"/><circle cx="459" cy="208" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="10" data-a="EL" data-b="TP"><line x1="529" y1="313" x2="529" y2="303" stroke="#4B5260" stroke-width="1.2"/><line x1="523" y1="313" x2="523" y2="303" stroke="#4B5260" stroke-width="1.2"/><line x1="452" y1="228" x2="440" y2="222" stroke="#4B5260" stroke-width="1.2"/><line x1="452" y1="228" x2="440" y2="234" stroke="#4B5260" stroke-width="1.2"/><circle cx="459" cy="228" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="11" data-a="CR" data-b="RLC"><line x1="703" y1="199" x2="703" y2="209" stroke="#4B5260" stroke-width="1.2"/><line x1="709" y1="199" x2="709" y2="209" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="204" x2="792" y2="210" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="204" x2="792" y2="198" stroke="#4B5260" stroke-width="1.2"/><circle cx="773" cy="204" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="12" data-a="EL" data-b="RLC"><line x1="703" y1="313" x2="703" y2="323" stroke="#4B5260" stroke-width="1.2"/><line x1="709" y1="313" x2="709" y2="323" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="224" x2="792" y2="230" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="224" x2="792" y2="218" stroke="#4B5260" stroke-width="1.2"/><circle cx="773" cy="224" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="13" data-a="C" data-b="RLC"><line x1="703" y1="399" x2="703" y2="409" stroke="#4B5260" stroke-width="1.2"/><line x1="709" y1="399" x2="709" y2="409" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="244" x2="792" y2="250" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="244" x2="792" y2="238" stroke="#4B5260" stroke-width="1.2"/><circle cx="773" cy="244" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="14" data-a="C" data-b="PR"><line x1="703" y1="413" x2="703" y2="423" stroke="#4B5260" stroke-width="1.2"/><line x1="709" y1="413" x2="709" y2="423" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="418" x2="792" y2="424" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="418" x2="792" y2="412" stroke="#4B5260" stroke-width="1.2"/><circle cx="773" cy="418" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="15" data-a="C" data-b="PR"><line x1="703" y1="427" x2="703" y2="437" stroke="#4B5260" stroke-width="1.2"/><line x1="709" y1="427" x2="709" y2="437" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="432" x2="792" y2="438" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="432" x2="792" y2="426" stroke="#4B5260" stroke-width="1.2"/><circle cx="773" cy="432" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="16" data-a="T" data-b="C"><line x1="611" y1="489" x2="621" y2="489" stroke="#4B5260" stroke-width="1.2"/><line x1="611" y1="483" x2="621" y2="483" stroke="#4B5260" stroke-width="1.2"/><line x1="616" y1="452" x2="622" y2="440" stroke="#4B5260" stroke-width="1.2"/><line x1="616" y1="452" x2="610" y2="440" stroke="#4B5260" stroke-width="1.2"/><circle cx="616" cy="459" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="17" data-a="D" data-b="T"><line x1="785" y1="523" x2="785" y2="513" stroke="#4B5260" stroke-width="1.2"/><line x1="779" y1="523" x2="779" y2="513" stroke="#4B5260" stroke-width="1.2"/><line x1="708" y1="518" x2="696" y2="512" stroke="#4B5260" stroke-width="1.2"/><line x1="708" y1="518" x2="696" y2="524" stroke="#4B5260" stroke-width="1.2"/><circle cx="715" cy="518" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-node" data-node="AI"><rect x="24" y="96" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="24" y="96" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="104.0" y="132.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">auth_identities</text><text x="104.0" y="118.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Phương thức xác thực</text></g>
<g class="dd-node" data-node="AT"><rect x="280" y="96" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="280" y="96" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="360.0" y="132.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">auth_tokens</text><text x="360.0" y="118.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Token xác thực</text></g>
<g class="dd-node" data-node="U"><rect x="24" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="24" y="196" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="104.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">users</text><text x="104.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Tài khoản</text></g>
<g class="dd-node" data-node="TP"><rect x="280" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="280" y="196" width="160" height="44" rx="6" fill="#c42b20" stroke="#C42B20" stroke-width="1" fill-opacity="0.08"/><text x="360.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">target_profiles</text><text x="360.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Hồ sơ mục tiêu</text></g>
<g class="dd-node" data-node="SF"><rect x="24" y="296" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="24" y="296" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="104.0" y="332.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">stored_files</text><text x="104.0" y="318.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Tệp lưu trữ</text></g>
<g class="dd-node" data-node="TCV"><rect x="280" y="296" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="280" y="296" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="360.0" y="332.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">target_context_versions</text><text x="360.0" y="318.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Phiên bản ngữ cảnh</text></g>
<g class="dd-node" data-node="TS"><rect x="280" y="396" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="280" y="396" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="360.0" y="432.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">target_skills</text><text x="360.0" y="418.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Kỹ năng mục tiêu</text></g>
<g class="dd-node" data-node="RF"><rect x="536" y="96" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="536" y="96" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="616.0" y="132.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">role_families</text><text x="616.0" y="118.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Nhóm nghề</text></g>
<g class="dd-node" data-node="CR"><rect x="536" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="536" y="196" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="616.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">career_roles</text><text x="616.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Vị trí nghề nghiệp</text></g>
<g class="dd-node" data-node="EL"><rect x="536" y="296" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="536" y="296" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="616.0" y="332.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">experience_levels</text><text x="616.0" y="318.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Cấp độ kinh nghiệm</text></g>
<g class="dd-node" data-node="RLC"><rect x="792" y="196" width="160" height="56" rx="6" fill="#F6F7F8"/><rect x="792" y="196" width="160" height="56" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="872.0" y="238.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">role_level_competencies</text><text x="872.0" y="224.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Chuẩn năng lực</text></g>
<g class="dd-node" data-node="C"><rect x="536" y="396" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="536" y="396" width="160" height="44" rx="6" fill="#c42b20" stroke="#C42B20" stroke-width="1" fill-opacity="0.08"/><text x="616.0" y="432.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">competencies</text><text x="616.0" y="418.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Năng lực</text></g>
<g class="dd-node" data-node="T"><rect x="536" y="496" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="536" y="496" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="616.0" y="532.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">topics</text><text x="616.0" y="518.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Chủ đề</text></g>
<g class="dd-node" data-node="D"><rect x="792" y="496" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="792" y="496" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="872.0" y="532.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">domains</text><text x="872.0" y="518.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Miền tri thức</text></g>
<g class="dd-node" data-node="PR"><rect x="792" y="396" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="792" y="396" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="872.0" y="432.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">competency_prerequisites</text><text x="872.0" y="418.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Quan hệ tiên quyết</text></g>
<line x1="24" y1="572" x2="952" y2="572" stroke="#111418" stroke-width="0.8" stroke-opacity="0.1"/>
<text x="24" y="592" fill="#4B5260" font-size="8" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" letter-spacing="0.14em">CHÚ GIẢI</text>
<line x1="100" y1="588" x2="132" y2="588" stroke="#4B5260" stroke-width="1.2"/><line x1="125" y1="593" x2="125" y2="583" stroke="#4B5260" stroke-width="1.2"/><line x1="119" y1="593" x2="119" y2="583" stroke="#4B5260" stroke-width="1.2"/><text x="140" y="591" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">đúng một</text>
<line x1="216" y1="588" x2="248" y2="588" stroke="#4B5260" stroke-width="1.2"/><line x1="241" y1="593" x2="241" y2="583" stroke="#4B5260" stroke-width="1.2"/><circle cx="230" cy="588" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><text x="256" y="591" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">không hoặc một</text>
<line x1="372" y1="588" x2="404" y2="588" stroke="#4B5260" stroke-width="1.2"/><line x1="392" y1="588" x2="404" y2="594" stroke="#4B5260" stroke-width="1.2"/><line x1="392" y1="588" x2="404" y2="582" stroke="#4B5260" stroke-width="1.2"/><circle cx="385" cy="588" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><text x="412" y="591" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">không hoặc nhiều</text>
<rect x="536" y="582" width="20" height="12" rx="3" fill="#c42b20" stroke="#C42B20" stroke-width="1" fill-opacity="0.08"/><text x="564" y="591" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">bảng trung tâm</text>
</svg>

*ERD: tài khoản, mục tiêu và tri thức*

#### 4.2.2. Ngân hàng nội dung và thực thi code

<svg width="1016" style="max-width:100%;height:auto" viewBox="0 56 1016 564" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="du-lieu-noi-dung-thuc-thi-title du-lieu-noi-dung-thuc-thi-desc" data-diagram="du-lieu-noi-dung-thuc-thi" id="du-lieu-noi-dung-thuc-thi-root">
<title id="du-lieu-noi-dung-thuc-thi-title">Ngân hàng nội dung và thực thi code</title>
<desc id="du-lieu-noi-dung-thuc-thi-desc">Các bảng nội dung, phiên bản, phân loại, ca kiểm thử, kiểm duyệt cùng bài trong phiên, lượt chạy mã và kết quả từng test.</desc>
<defs>
<style>#du-lieu-noi-dung-thuc-thi-root { --color-paper: #F6F7F8; --color-ink: #111418; --color-muted: #4B5260; --font-sans: 'Geist', system-ui, 'Segoe UI', Roboto, 'Noto Sans', Arial, sans-serif; --font-serif: 'Instrument Serif', 'Noto Serif', Georgia, serif; --font-mono: 'Geist Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', monospace; }
#du-lieu-noi-dung-thuc-thi-root { font-family: var(--font-sans); color: var(--color-ink); }
#du-lieu-noi-dung-thuc-thi-root .diagram-container { width: 100%; overflow-x: auto; }
@media print {
#du-lieu-noi-dung-thuc-thi-root .diagram-container { overflow-x: visible; }
}</style>
<marker id="du-lieu-noi-dung-thuc-thi-du-lieu-noi-dung-thuc-thi-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4B5260"/></marker>
<marker id="du-lieu-noi-dung-thuc-thi-du-lieu-noi-dung-thuc-thi-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#C42B20"/></marker>
<marker id="du-lieu-noi-dung-thuc-thi-du-lieu-noi-dung-thuc-thi-arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#1B6B94"/></marker>
<marker id="du-lieu-noi-dung-thuc-thi-du-lieu-noi-dung-thuc-thi-arrow-open" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polyline points="0 0, 8 3, 0 6" fill="none" stroke="#4B5260" stroke-width="1.2"/></marker>
</defs>
<rect x="0" y="56" width="1016" height="564" fill="#F6F7F8"/>
<g class="dd-zone"><rect x="268" y="64" width="696" height="292" rx="8" fill="#111418" stroke="#111418" stroke-width="0.8" fill-opacity="0.02" stroke-opacity="0.1"/><rect x="280" y="68" width="106" height="12" rx="2" fill="#F6F7F8"/><text x="333.0" y="77" fill="#57606F" font-size="7" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle" letter-spacing="0.14em">NGÂN HÀNG NỘI DUNG</text></g>
<g class="dd-zone"><rect x="268" y="380" width="696" height="176" rx="8" fill="#111418" stroke="#111418" stroke-width="0.8" fill-opacity="0.02" stroke-opacity="0.1"/><rect x="280" y="384" width="80" height="12" rx="2" fill="#F6F7F8"/><text x="320.0" y="393" fill="#57606F" font-size="7" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle" letter-spacing="0.14em">THỰC THI CODE</text></g>
<g class="dd-edge" data-edge="0" data-a="CI" data-b="CV"><path d="M 616,140 L 616,196" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="1" data-a="CV" data-b="CC"><path d="M 536,204 L 496,204 Q 488,204 488,196 L 488,126 Q 488,118 480,118 L 440,118" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="2" data-a="COMP" data-b="CC"><path d="M 184,118 L 280,118" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="3" data-a="CV" data-b="CA"><path d="M 536,218 L 440,218" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="4" data-a="CR" data-b="CA"><path d="M 184,208 L 280,208" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="5" data-a="EL" data-b="CA"><path d="M 184,318 L 224,318 Q 232,318 232,310 L 232,236 Q 232,228 240,228 L 280,228" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="6" data-a="CV" data-b="TC"><path d="M 696,232 L 736,232 Q 744,232 744,240 L 744,310 Q 744,318 752,318 L 792,318" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="7" data-a="CV" data-b="MR"><path d="M 696,208 L 792,208" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="8" data-a="USR" data-b="MR"><path d="M 952,418 L 976,418 Q 984,418 984,410 L 984,226 Q 984,218 976,218 L 952,218" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="9" data-a="SES" data-b="SP"><path d="M 184,418 L 280,418" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="10" data-a="CV" data-b="SP"><path d="M 536,232 L 508,232 Q 500,232 500,240 L 500,400 Q 500,408 492,408 L 440,408" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="11" data-a="USR" data-b="EX"><path d="M 792,418 L 765,418 A 5,5 0 0 0 755,418 L 696,418" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="12" data-a="SP" data-b="EX"><path d="M 440,428 L 536,428" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="13" data-a="CV" data-b="EX"><path d="M 616,240 L 616,396" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="14" data-a="EX" data-b="ETR"><path d="M 616,440 L 616,496" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="15" data-a="TC" data-b="ETR"><path d="M 792,330 L 768,330 Q 760,330 760,338 L 760,500 Q 760,508 752,508 L 696,508" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="0" data-a="CI" data-b="CV"><line x1="621" y1="147" x2="611" y2="147" stroke="#4B5260" stroke-width="1.2"/><line x1="621" y1="153" x2="611" y2="153" stroke="#4B5260" stroke-width="1.2"/><line x1="616" y1="184" x2="610" y2="196" stroke="#4B5260" stroke-width="1.2"/><line x1="616" y1="184" x2="622" y2="196" stroke="#4B5260" stroke-width="1.2"/><line x1="611" y1="180" x2="621" y2="180" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="1" data-a="CV" data-b="CC"><line x1="529" y1="209" x2="529" y2="199" stroke="#4B5260" stroke-width="1.2"/><line x1="523" y1="209" x2="523" y2="199" stroke="#4B5260" stroke-width="1.2"/><line x1="452" y1="118" x2="440" y2="112" stroke="#4B5260" stroke-width="1.2"/><line x1="452" y1="118" x2="440" y2="124" stroke="#4B5260" stroke-width="1.2"/><circle cx="459" cy="118" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="2" data-a="COMP" data-b="CC"><line x1="191" y1="113" x2="191" y2="123" stroke="#4B5260" stroke-width="1.2"/><line x1="197" y1="113" x2="197" y2="123" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="118" x2="280" y2="124" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="118" x2="280" y2="112" stroke="#4B5260" stroke-width="1.2"/><circle cx="261" cy="118" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="3" data-a="CV" data-b="CA"><line x1="529" y1="223" x2="529" y2="213" stroke="#4B5260" stroke-width="1.2"/><line x1="523" y1="223" x2="523" y2="213" stroke="#4B5260" stroke-width="1.2"/><line x1="452" y1="218" x2="440" y2="212" stroke="#4B5260" stroke-width="1.2"/><line x1="452" y1="218" x2="440" y2="224" stroke="#4B5260" stroke-width="1.2"/><circle cx="459" cy="218" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="4" data-a="CR" data-b="CA"><line x1="191" y1="203" x2="191" y2="213" stroke="#4B5260" stroke-width="1.2"/><line x1="197" y1="203" x2="197" y2="213" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="208" x2="280" y2="214" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="208" x2="280" y2="202" stroke="#4B5260" stroke-width="1.2"/><circle cx="261" cy="208" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="5" data-a="EL" data-b="CA"><line x1="191" y1="313" x2="191" y2="323" stroke="#4B5260" stroke-width="1.2"/><line x1="197" y1="313" x2="197" y2="323" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="228" x2="280" y2="234" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="228" x2="280" y2="222" stroke="#4B5260" stroke-width="1.2"/><circle cx="261" cy="228" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="6" data-a="CV" data-b="TC"><line x1="703" y1="227" x2="703" y2="237" stroke="#4B5260" stroke-width="1.2"/><line x1="709" y1="227" x2="709" y2="237" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="318" x2="792" y2="324" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="318" x2="792" y2="312" stroke="#4B5260" stroke-width="1.2"/><circle cx="773" cy="318" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="7" data-a="CV" data-b="MR"><line x1="703" y1="203" x2="703" y2="213" stroke="#4B5260" stroke-width="1.2"/><line x1="709" y1="203" x2="709" y2="213" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="208" x2="792" y2="214" stroke="#4B5260" stroke-width="1.2"/><line x1="780" y1="208" x2="792" y2="202" stroke="#4B5260" stroke-width="1.2"/><circle cx="773" cy="208" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="8" data-a="USR" data-b="MR"><line x1="959" y1="413" x2="959" y2="423" stroke="#4B5260" stroke-width="1.2"/><circle cx="970" cy="418" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="964" y1="218" x2="952" y2="212" stroke="#4B5260" stroke-width="1.2"/><line x1="964" y1="218" x2="952" y2="224" stroke="#4B5260" stroke-width="1.2"/><circle cx="971" cy="218" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="9" data-a="SES" data-b="SP"><line x1="191" y1="413" x2="191" y2="423" stroke="#4B5260" stroke-width="1.2"/><line x1="197" y1="413" x2="197" y2="423" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="418" x2="280" y2="424" stroke="#4B5260" stroke-width="1.2"/><line x1="268" y1="418" x2="280" y2="412" stroke="#4B5260" stroke-width="1.2"/><circle cx="261" cy="418" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="10" data-a="CV" data-b="SP"><line x1="529" y1="237" x2="529" y2="227" stroke="#4B5260" stroke-width="1.2"/><line x1="523" y1="237" x2="523" y2="227" stroke="#4B5260" stroke-width="1.2"/><line x1="452" y1="408" x2="440" y2="402" stroke="#4B5260" stroke-width="1.2"/><line x1="452" y1="408" x2="440" y2="414" stroke="#4B5260" stroke-width="1.2"/><circle cx="459" cy="408" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="11" data-a="USR" data-b="EX"><line x1="785" y1="423" x2="785" y2="413" stroke="#4B5260" stroke-width="1.2"/><line x1="779" y1="423" x2="779" y2="413" stroke="#4B5260" stroke-width="1.2"/><line x1="708" y1="418" x2="696" y2="412" stroke="#4B5260" stroke-width="1.2"/><line x1="708" y1="418" x2="696" y2="424" stroke="#4B5260" stroke-width="1.2"/><circle cx="715" cy="418" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="12" data-a="SP" data-b="EX"><line x1="447" y1="423" x2="447" y2="433" stroke="#4B5260" stroke-width="1.2"/><circle cx="458" cy="428" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="524" y1="428" x2="536" y2="434" stroke="#4B5260" stroke-width="1.2"/><line x1="524" y1="428" x2="536" y2="422" stroke="#4B5260" stroke-width="1.2"/><circle cx="517" cy="428" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="13" data-a="CV" data-b="EX"><line x1="621" y1="247" x2="611" y2="247" stroke="#4B5260" stroke-width="1.2"/><line x1="621" y1="253" x2="611" y2="253" stroke="#4B5260" stroke-width="1.2"/><line x1="616" y1="384" x2="610" y2="396" stroke="#4B5260" stroke-width="1.2"/><line x1="616" y1="384" x2="622" y2="396" stroke="#4B5260" stroke-width="1.2"/><circle cx="616" cy="377" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="14" data-a="EX" data-b="ETR"><line x1="621" y1="447" x2="611" y2="447" stroke="#4B5260" stroke-width="1.2"/><line x1="621" y1="453" x2="611" y2="453" stroke="#4B5260" stroke-width="1.2"/><line x1="616" y1="484" x2="610" y2="496" stroke="#4B5260" stroke-width="1.2"/><line x1="616" y1="484" x2="622" y2="496" stroke="#4B5260" stroke-width="1.2"/><circle cx="616" cy="477" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="15" data-a="TC" data-b="ETR"><line x1="785" y1="335" x2="785" y2="325" stroke="#4B5260" stroke-width="1.2"/><line x1="779" y1="335" x2="779" y2="325" stroke="#4B5260" stroke-width="1.2"/><line x1="708" y1="508" x2="696" y2="502" stroke="#4B5260" stroke-width="1.2"/><line x1="708" y1="508" x2="696" y2="514" stroke="#4B5260" stroke-width="1.2"/><circle cx="715" cy="508" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-node" data-node="COMP"><rect x="24" y="96" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="24" y="96" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="104.0" y="132.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">competencies</text><text x="104.0" y="118.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Năng lực</text></g>
<g class="dd-node" data-node="CR"><rect x="24" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="24" y="196" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="104.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">career_roles</text><text x="104.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Vị trí nghề nghiệp</text></g>
<g class="dd-node" data-node="EL"><rect x="24" y="296" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="24" y="296" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="104.0" y="332.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">experience_levels</text><text x="104.0" y="318.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Cấp độ kinh nghiệm</text></g>
<g class="dd-node" data-node="SES"><rect x="24" y="396" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="24" y="396" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="104.0" y="432.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">sessions</text><text x="104.0" y="418.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Phiên</text></g>
<g class="dd-node" data-node="CC"><rect x="280" y="96" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="280" y="96" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="360.0" y="132.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">content_competencies</text><text x="360.0" y="118.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Năng lực đánh giá</text></g>
<g class="dd-node" data-node="CA"><rect x="280" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="280" y="196" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="360.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">content_audiences</text><text x="360.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Đối tượng phù hợp</text></g>
<g class="dd-node" data-node="SP"><rect x="280" y="396" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="280" y="396" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="360.0" y="432.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">session_problems</text><text x="360.0" y="418.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Bài trong phiên</text></g>
<g class="dd-node" data-node="CI"><rect x="536" y="96" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="536" y="96" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="616.0" y="132.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">content_items</text><text x="616.0" y="118.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Mục nội dung</text></g>
<g class="dd-node" data-node="CV"><rect x="536" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="536" y="196" width="160" height="44" rx="6" fill="#c42b20" stroke="#C42B20" stroke-width="1" fill-opacity="0.08"/><text x="616.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">content_versions</text><text x="616.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Phiên bản nội dung</text></g>
<g class="dd-node" data-node="EX"><rect x="536" y="396" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="536" y="396" width="160" height="44" rx="6" fill="#c42b20" stroke="#C42B20" stroke-width="1" fill-opacity="0.08"/><text x="616.0" y="432.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">executions</text><text x="616.0" y="418.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Lượt chạy mã</text></g>
<g class="dd-node" data-node="ETR"><rect x="536" y="496" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="536" y="496" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="616.0" y="532.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">execution_test_results</text><text x="616.0" y="518.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Kết quả từng test</text></g>
<g class="dd-node" data-node="MR"><rect x="792" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="792" y="196" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="872.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">moderation_reviews</text><text x="872.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Lượt kiểm duyệt</text></g>
<g class="dd-node" data-node="TC"><rect x="792" y="296" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="792" y="296" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="872.0" y="332.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">test_cases</text><text x="872.0" y="318.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Ca kiểm thử</text></g>
<g class="dd-node" data-node="USR"><rect x="792" y="396" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="792" y="396" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="872.0" y="432.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">users</text><text x="872.0" y="418.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Tài khoản</text></g>
<line x1="24" y1="572" x2="992" y2="572" stroke="#111418" stroke-width="0.8" stroke-opacity="0.1"/>
<text x="24" y="592" fill="#4B5260" font-size="8" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" letter-spacing="0.14em">CHÚ GIẢI</text>
<line x1="100" y1="588" x2="132" y2="588" stroke="#4B5260" stroke-width="1.2"/><line x1="125" y1="593" x2="125" y2="583" stroke="#4B5260" stroke-width="1.2"/><line x1="119" y1="593" x2="119" y2="583" stroke="#4B5260" stroke-width="1.2"/><text x="140" y="591" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">đúng một</text>
<line x1="216" y1="588" x2="248" y2="588" stroke="#4B5260" stroke-width="1.2"/><line x1="241" y1="593" x2="241" y2="583" stroke="#4B5260" stroke-width="1.2"/><circle cx="230" cy="588" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><text x="256" y="591" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">không hoặc một</text>
<line x1="372" y1="588" x2="404" y2="588" stroke="#4B5260" stroke-width="1.2"/><line x1="392" y1="588" x2="404" y2="594" stroke="#4B5260" stroke-width="1.2"/><line x1="392" y1="588" x2="404" y2="582" stroke="#4B5260" stroke-width="1.2"/><circle cx="385" cy="588" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><text x="412" y="591" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">không hoặc nhiều</text>
<rect x="536" y="582" width="20" height="12" rx="3" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="564" y="591" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">bảng ở sơ đồ khác</text>
<rect x="706" y="582" width="20" height="12" rx="3" fill="#c42b20" stroke="#C42B20" stroke-width="1" fill-opacity="0.08"/><text x="734" y="591" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">bảng trung tâm</text>
</svg>

*ERD: ngân hàng nội dung và thực thi code*

#### 4.2.3. Phiên, bằng chứng và đánh giá

<svg width="1168" style="max-width:100%;height:auto" viewBox="0 32 1168 688" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="du-lieu-phien-danh-gia-title du-lieu-phien-danh-gia-desc" data-diagram="du-lieu-phien-danh-gia" id="du-lieu-phien-danh-gia-root">
<title id="du-lieu-phien-danh-gia-title">Phiên, bằng chứng và đánh giá</title>
<desc id="du-lieu-phien-danh-gia-desc">Các bảng phiên, lượt hội thoại, bằng chứng đã chốt, bản đánh giá, rubric, điểm competency, liên kết bằng chứng và yêu cầu đánh giá lại.</desc>
<defs>
<style>#du-lieu-phien-danh-gia-root { --color-paper: #F6F7F8; --color-ink: #111418; --color-muted: #4B5260; --font-sans: 'Geist', system-ui, 'Segoe UI', Roboto, 'Noto Sans', Arial, sans-serif; --font-serif: 'Instrument Serif', 'Noto Serif', Georgia, serif; --font-mono: 'Geist Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', monospace; }
#du-lieu-phien-danh-gia-root { font-family: var(--font-sans); color: var(--color-ink); }
#du-lieu-phien-danh-gia-root .diagram-container { width: 100%; overflow-x: auto; }
@media print {
#du-lieu-phien-danh-gia-root .diagram-container { overflow-x: visible; }
}</style>
<marker id="du-lieu-phien-danh-gia-du-lieu-phien-danh-gia-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4B5260"/></marker>
<marker id="du-lieu-phien-danh-gia-du-lieu-phien-danh-gia-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#C42B20"/></marker>
<marker id="du-lieu-phien-danh-gia-du-lieu-phien-danh-gia-arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#1B6B94"/></marker>
<marker id="du-lieu-phien-danh-gia-du-lieu-phien-danh-gia-arrow-open" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polyline points="0 0, 8 3, 0 6" fill="none" stroke="#4B5260" stroke-width="1.2"/></marker>
</defs>
<rect x="0" y="32" width="1168" height="688" fill="#F6F7F8"/>
<g class="dd-zone"><rect x="252" y="176" width="184" height="380" rx="8" fill="#111418" stroke="#111418" stroke-width="0.8" fill-opacity="0.02" stroke-opacity="0.1"/><rect x="264" y="180" width="38" height="12" rx="2" fill="#F6F7F8"/><text x="283.0" y="189" fill="#57606F" font-size="7" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle" letter-spacing="0.14em">PHIÊN</text></g>
<g class="dd-zone"><rect x="492" y="72" width="424" height="384" rx="8" fill="#111418" stroke="#111418" stroke-width="0.8" fill-opacity="0.02" stroke-opacity="0.1"/><rect x="504" y="76" width="54" height="12" rx="2" fill="#F6F7F8"/><text x="531.0" y="85" fill="#57606F" font-size="7" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle" letter-spacing="0.14em">ĐÁNH GIÁ</text></g>
<g class="dd-edge" data-edge="0" data-a="U" data-b="SES"><path d="M 344,140 L 344,196" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="1" data-a="TP" data-b="SES"><path d="M 184,212 L 264,212" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="2" data-a="TCV" data-b="SES"><path d="M 184,318 L 216,318 Q 224,318 224,310 L 224,236 Q 224,228 232,228 L 264,228" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="3" data-a="SES" data-b="CT"><path d="M 344,240 L 344,396" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="4" data-a="CV" data-b="CT"><path d="M 184,418 L 264,418" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="5" data-a="SES" data-b="EA"><path d="M 424,232 L 456,232 Q 464,232 464,240 L 464,500 Q 464,508 456,508 L 424,508" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="6" data-a="CT" data-b="EA"><path d="M 344,440 L 344,496" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="7" data-a="SP" data-b="EA"><path d="M 184,518 L 264,518" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="8" data-a="EX" data-b="EA"><path d="M 184,618 L 216,618 Q 224,618 224,610 L 224,540 Q 224,532 232,532 L 264,532" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="9" data-a="SES" data-b="AS"><path d="M 424,212 L 504,212" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="10" data-a="CT" data-b="AS"><path d="M 424,410 L 459,410 A 5,5 0 0 1 469,410 L 536,410 Q 544,410 544,402 L 544,240" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="11" data-a="RV" data-b="AS"><path d="M 584,140 L 584,196" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="12" data-a="AS" data-b="SC"><path d="M 664,224 L 744,224" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="13" data-a="AS" data-b="RR"><path d="M 664,204 L 696,204 Q 704,204 704,196 L 704,126 Q 704,118 712,118 L 744,118" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="14" data-a="SC" data-b="RR"><path d="M 824,196 L 824,140" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="15" data-a="U" data-b="RR"><path d="M 344,96 L 344,64 Q 344,56 352,56 L 856,56 Q 864,56 864,64 L 864,96" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="16" data-a="COMP" data-b="SC"><path d="M 984,218 L 904,218" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="17" data-a="SC" data-b="SCE"><path d="M 824,240 L 824,396" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="18" data-a="EA" data-b="SCE"><path d="M 424,528 L 832,528 Q 840,528 840,520 L 840,440" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="0" data-a="U" data-b="SES"><line x1="349" y1="147" x2="339" y2="147" stroke="#4B5260" stroke-width="1.2"/><line x1="349" y1="153" x2="339" y2="153" stroke="#4B5260" stroke-width="1.2"/><line x1="344" y1="184" x2="338" y2="196" stroke="#4B5260" stroke-width="1.2"/><line x1="344" y1="184" x2="350" y2="196" stroke="#4B5260" stroke-width="1.2"/><circle cx="344" cy="177" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="1" data-a="TP" data-b="SES"><line x1="191" y1="207" x2="191" y2="217" stroke="#4B5260" stroke-width="1.2"/><line x1="197" y1="207" x2="197" y2="217" stroke="#4B5260" stroke-width="1.2"/><line x1="252" y1="212" x2="264" y2="218" stroke="#4B5260" stroke-width="1.2"/><line x1="252" y1="212" x2="264" y2="206" stroke="#4B5260" stroke-width="1.2"/><circle cx="245" cy="212" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="2" data-a="TCV" data-b="SES"><line x1="191" y1="313" x2="191" y2="323" stroke="#4B5260" stroke-width="1.2"/><line x1="197" y1="313" x2="197" y2="323" stroke="#4B5260" stroke-width="1.2"/><line x1="252" y1="228" x2="264" y2="234" stroke="#4B5260" stroke-width="1.2"/><line x1="252" y1="228" x2="264" y2="222" stroke="#4B5260" stroke-width="1.2"/><circle cx="245" cy="228" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="3" data-a="SES" data-b="CT"><line x1="349" y1="247" x2="339" y2="247" stroke="#4B5260" stroke-width="1.2"/><line x1="349" y1="253" x2="339" y2="253" stroke="#4B5260" stroke-width="1.2"/><line x1="344" y1="384" x2="338" y2="396" stroke="#4B5260" stroke-width="1.2"/><line x1="344" y1="384" x2="350" y2="396" stroke="#4B5260" stroke-width="1.2"/><circle cx="344" cy="377" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="4" data-a="CV" data-b="CT"><line x1="191" y1="413" x2="191" y2="423" stroke="#4B5260" stroke-width="1.2"/><circle cx="202" cy="418" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="252" y1="418" x2="264" y2="424" stroke="#4B5260" stroke-width="1.2"/><line x1="252" y1="418" x2="264" y2="412" stroke="#4B5260" stroke-width="1.2"/><circle cx="245" cy="418" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="5" data-a="SES" data-b="EA"><line x1="431" y1="227" x2="431" y2="237" stroke="#4B5260" stroke-width="1.2"/><line x1="437" y1="227" x2="437" y2="237" stroke="#4B5260" stroke-width="1.2"/><line x1="436" y1="508" x2="424" y2="502" stroke="#4B5260" stroke-width="1.2"/><line x1="436" y1="508" x2="424" y2="514" stroke="#4B5260" stroke-width="1.2"/><circle cx="443" cy="508" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="6" data-a="CT" data-b="EA"><line x1="349" y1="447" x2="339" y2="447" stroke="#4B5260" stroke-width="1.2"/><circle cx="344" cy="458" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="344" y1="484" x2="338" y2="496" stroke="#4B5260" stroke-width="1.2"/><line x1="344" y1="484" x2="350" y2="496" stroke="#4B5260" stroke-width="1.2"/><circle cx="344" cy="477" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="7" data-a="SP" data-b="EA"><line x1="191" y1="513" x2="191" y2="523" stroke="#4B5260" stroke-width="1.2"/><circle cx="202" cy="518" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="252" y1="518" x2="264" y2="524" stroke="#4B5260" stroke-width="1.2"/><line x1="252" y1="518" x2="264" y2="512" stroke="#4B5260" stroke-width="1.2"/><circle cx="245" cy="518" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="8" data-a="EX" data-b="EA"><line x1="191" y1="613" x2="191" y2="623" stroke="#4B5260" stroke-width="1.2"/><circle cx="202" cy="618" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="252" y1="532" x2="264" y2="538" stroke="#4B5260" stroke-width="1.2"/><line x1="252" y1="532" x2="264" y2="526" stroke="#4B5260" stroke-width="1.2"/><circle cx="245" cy="532" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="9" data-a="SES" data-b="AS"><line x1="431" y1="207" x2="431" y2="217" stroke="#4B5260" stroke-width="1.2"/><line x1="437" y1="207" x2="437" y2="217" stroke="#4B5260" stroke-width="1.2"/><line x1="492" y1="212" x2="504" y2="218" stroke="#4B5260" stroke-width="1.2"/><line x1="492" y1="212" x2="504" y2="206" stroke="#4B5260" stroke-width="1.2"/><circle cx="485" cy="212" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="10" data-a="CT" data-b="AS"><line x1="431" y1="405" x2="431" y2="415" stroke="#4B5260" stroke-width="1.2"/><circle cx="442" cy="410" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="544" y1="252" x2="550" y2="240" stroke="#4B5260" stroke-width="1.2"/><line x1="544" y1="252" x2="538" y2="240" stroke="#4B5260" stroke-width="1.2"/><circle cx="544" cy="259" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="11" data-a="RV" data-b="AS"><line x1="589" y1="147" x2="579" y2="147" stroke="#4B5260" stroke-width="1.2"/><line x1="589" y1="153" x2="579" y2="153" stroke="#4B5260" stroke-width="1.2"/><line x1="584" y1="184" x2="578" y2="196" stroke="#4B5260" stroke-width="1.2"/><line x1="584" y1="184" x2="590" y2="196" stroke="#4B5260" stroke-width="1.2"/><circle cx="584" cy="177" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="12" data-a="AS" data-b="SC"><line x1="671" y1="219" x2="671" y2="229" stroke="#4B5260" stroke-width="1.2"/><line x1="677" y1="219" x2="677" y2="229" stroke="#4B5260" stroke-width="1.2"/><line x1="732" y1="224" x2="744" y2="230" stroke="#4B5260" stroke-width="1.2"/><line x1="732" y1="224" x2="744" y2="218" stroke="#4B5260" stroke-width="1.2"/><circle cx="725" cy="224" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="13" data-a="AS" data-b="RR"><line x1="671" y1="199" x2="671" y2="209" stroke="#4B5260" stroke-width="1.2"/><circle cx="682" cy="204" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="732" y1="118" x2="744" y2="124" stroke="#4B5260" stroke-width="1.2"/><line x1="732" y1="118" x2="744" y2="112" stroke="#4B5260" stroke-width="1.2"/><circle cx="725" cy="118" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="14" data-a="SC" data-b="RR"><line x1="819" y1="189" x2="829" y2="189" stroke="#4B5260" stroke-width="1.2"/><line x1="819" y1="183" x2="829" y2="183" stroke="#4B5260" stroke-width="1.2"/><line x1="824" y1="152" x2="830" y2="140" stroke="#4B5260" stroke-width="1.2"/><line x1="824" y1="152" x2="818" y2="140" stroke="#4B5260" stroke-width="1.2"/><circle cx="824" cy="159" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="15" data-a="U" data-b="RR"><line x1="339" y1="89" x2="349" y2="89" stroke="#4B5260" stroke-width="1.2"/><line x1="339" y1="83" x2="349" y2="83" stroke="#4B5260" stroke-width="1.2"/><line x1="864" y1="84" x2="858" y2="96" stroke="#4B5260" stroke-width="1.2"/><line x1="864" y1="84" x2="870" y2="96" stroke="#4B5260" stroke-width="1.2"/><circle cx="864" cy="77" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="16" data-a="COMP" data-b="SC"><line x1="977" y1="223" x2="977" y2="213" stroke="#4B5260" stroke-width="1.2"/><line x1="971" y1="223" x2="971" y2="213" stroke="#4B5260" stroke-width="1.2"/><line x1="916" y1="218" x2="904" y2="212" stroke="#4B5260" stroke-width="1.2"/><line x1="916" y1="218" x2="904" y2="224" stroke="#4B5260" stroke-width="1.2"/><circle cx="923" cy="218" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="17" data-a="SC" data-b="SCE"><line x1="829" y1="247" x2="819" y2="247" stroke="#4B5260" stroke-width="1.2"/><line x1="829" y1="253" x2="819" y2="253" stroke="#4B5260" stroke-width="1.2"/><line x1="824" y1="384" x2="818" y2="396" stroke="#4B5260" stroke-width="1.2"/><line x1="824" y1="384" x2="830" y2="396" stroke="#4B5260" stroke-width="1.2"/><circle cx="824" cy="377" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="18" data-a="EA" data-b="SCE"><line x1="431" y1="523" x2="431" y2="533" stroke="#4B5260" stroke-width="1.2"/><line x1="437" y1="523" x2="437" y2="533" stroke="#4B5260" stroke-width="1.2"/><line x1="840" y1="452" x2="846" y2="440" stroke="#4B5260" stroke-width="1.2"/><line x1="840" y1="452" x2="834" y2="440" stroke="#4B5260" stroke-width="1.2"/><circle cx="840" cy="459" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-node" data-node="TP"><rect x="24" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="24" y="196" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="104.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">target_profiles</text><text x="104.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Hồ sơ mục tiêu</text></g>
<g class="dd-node" data-node="TCV"><rect x="24" y="296" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="24" y="296" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="104.0" y="332.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">target_context_versions</text><text x="104.0" y="318.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Phiên bản ngữ cảnh</text></g>
<g class="dd-node" data-node="CV"><rect x="24" y="396" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="24" y="396" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="104.0" y="432.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">content_versions</text><text x="104.0" y="418.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Phiên bản nội dung</text></g>
<g class="dd-node" data-node="SP"><rect x="24" y="496" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="24" y="496" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="104.0" y="532.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">session_problems</text><text x="104.0" y="518.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Bài trong phiên</text></g>
<g class="dd-node" data-node="EX"><rect x="24" y="596" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="24" y="596" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="104.0" y="632.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">executions</text><text x="104.0" y="618.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Lượt chạy mã</text></g>
<g class="dd-node" data-node="U"><rect x="264" y="96" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="264" y="96" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="344.0" y="132.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">users</text><text x="344.0" y="118.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Tài khoản</text></g>
<g class="dd-node" data-node="SES"><rect x="264" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="264" y="196" width="160" height="44" rx="6" fill="#c42b20" stroke="#C42B20" stroke-width="1" fill-opacity="0.08"/><text x="344.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">sessions</text><text x="344.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Phiên</text></g>
<g class="dd-node" data-node="CT"><rect x="264" y="396" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="264" y="396" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="344.0" y="432.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">conversation_turns</text><text x="344.0" y="418.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Lượt hội thoại</text></g>
<g class="dd-node" data-node="EA"><rect x="264" y="496" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="264" y="496" width="160" height="44" rx="6" fill="#c42b20" stroke="#C42B20" stroke-width="1" fill-opacity="0.08"/><text x="344.0" y="532.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">evidence_artifacts</text><text x="344.0" y="518.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Bằng chứng</text></g>
<g class="dd-node" data-node="RV"><rect x="504" y="96" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="504" y="96" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="584.0" y="132.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">rubric_versions</text><text x="584.0" y="118.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Phiên bản rubric</text></g>
<g class="dd-node" data-node="AS"><rect x="504" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="504" y="196" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="584.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">assessments</text><text x="584.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Bản đánh giá</text></g>
<g class="dd-node" data-node="RR"><rect x="744" y="96" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="744" y="96" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="824.0" y="132.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">reevaluation_requests</text><text x="824.0" y="118.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Yêu cầu đánh giá lại</text></g>
<g class="dd-node" data-node="SC"><rect x="744" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="744" y="196" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="824.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">assessment_scores</text><text x="824.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Điểm competency</text></g>
<g class="dd-node" data-node="SCE"><rect x="744" y="396" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="744" y="396" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="824.0" y="432.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">assessment_score_evidence</text><text x="824.0" y="418.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Bằng chứng của điểm</text></g>
<g class="dd-node" data-node="COMP"><rect x="984" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="984" y="196" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="1064.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">competencies</text><text x="1064.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Năng lực</text></g>
<line x1="24" y1="672" x2="1144" y2="672" stroke="#111418" stroke-width="0.8" stroke-opacity="0.1"/>
<text x="24" y="692" fill="#4B5260" font-size="8" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" letter-spacing="0.14em">CHÚ GIẢI</text>
<line x1="100" y1="688" x2="132" y2="688" stroke="#4B5260" stroke-width="1.2"/><line x1="125" y1="693" x2="125" y2="683" stroke="#4B5260" stroke-width="1.2"/><line x1="119" y1="693" x2="119" y2="683" stroke="#4B5260" stroke-width="1.2"/><text x="140" y="691" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">đúng một</text>
<line x1="216" y1="688" x2="248" y2="688" stroke="#4B5260" stroke-width="1.2"/><line x1="241" y1="693" x2="241" y2="683" stroke="#4B5260" stroke-width="1.2"/><circle cx="230" cy="688" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><text x="256" y="691" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">không hoặc một</text>
<line x1="372" y1="688" x2="404" y2="688" stroke="#4B5260" stroke-width="1.2"/><line x1="392" y1="688" x2="404" y2="694" stroke="#4B5260" stroke-width="1.2"/><line x1="392" y1="688" x2="404" y2="682" stroke="#4B5260" stroke-width="1.2"/><circle cx="385" cy="688" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><text x="412" y="691" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">không hoặc nhiều</text>
<rect x="536" y="682" width="20" height="12" rx="3" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="564" y="691" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">bảng ở sơ đồ khác</text>
<rect x="706" y="682" width="20" height="12" rx="3" fill="#c42b20" stroke="#C42B20" stroke-width="1" fill-opacity="0.08"/><text x="734" y="691" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">bảng trung tâm</text>
</svg>

*ERD: phiên, bằng chứng và đánh giá*

#### 4.2.4. Hồ sơ năng lực, lộ trình và tác vụ

<svg width="816" style="max-width:100%;height:auto" viewBox="0 56 816 472" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="du-lieu-nang-luc-lo-trinh-title du-lieu-nang-luc-lo-trinh-desc" data-diagram="du-lieu-nang-luc-lo-trinh" id="du-lieu-nang-luc-lo-trinh-root">
<title id="du-lieu-nang-luc-lo-trinh-title">Hồ sơ năng lực, lộ trình và tác vụ</title>
<desc id="du-lieu-nang-luc-lo-trinh-desc">Các bảng mức thành thạo theo competency và nguồn điểm, phiên bản lộ trình, mục lộ trình và bằng chứng, cùng tác vụ nền và nhật ký thao tác.</desc>
<defs>
<style>#du-lieu-nang-luc-lo-trinh-root { --color-paper: #F6F7F8; --color-ink: #111418; --color-muted: #4B5260; --font-sans: 'Geist', system-ui, 'Segoe UI', Roboto, 'Noto Sans', Arial, sans-serif; --font-serif: 'Instrument Serif', 'Noto Serif', Georgia, serif; --font-mono: 'Geist Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', monospace; }
#du-lieu-nang-luc-lo-trinh-root { font-family: var(--font-sans); color: var(--color-ink); }
#du-lieu-nang-luc-lo-trinh-root .diagram-container { width: 100%; overflow-x: auto; }
@media print {
#du-lieu-nang-luc-lo-trinh-root .diagram-container { overflow-x: visible; }
}</style>
<marker id="du-lieu-nang-luc-lo-trinh-du-lieu-nang-luc-lo-trinh-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4B5260"/></marker>
<marker id="du-lieu-nang-luc-lo-trinh-du-lieu-nang-luc-lo-trinh-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#C42B20"/></marker>
<marker id="du-lieu-nang-luc-lo-trinh-du-lieu-nang-luc-lo-trinh-arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#1B6B94"/></marker>
<marker id="du-lieu-nang-luc-lo-trinh-du-lieu-nang-luc-lo-trinh-arrow-open" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polyline points="0 0, 8 3, 0 6" fill="none" stroke="#4B5260" stroke-width="1.2"/></marker>
</defs>
<rect x="0" y="56" width="816" height="472" fill="#F6F7F8"/>
<g class="dd-zone"><rect x="308" y="72" width="440" height="84" rx="8" fill="#111418" stroke="#111418" stroke-width="0.8" fill-opacity="0.02" stroke-opacity="0.1"/><rect x="320" y="76" width="86" height="12" rx="2" fill="#F6F7F8"/><text x="363.0" y="85" fill="#57606F" font-size="7" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle" letter-spacing="0.14em">HỒ SƠ NĂNG LỰC</text></g>
<g class="dd-zone"><rect x="308" y="272" width="440" height="184" rx="8" fill="#111418" stroke="#111418" stroke-width="0.8" fill-opacity="0.02" stroke-opacity="0.1"/><rect x="320" y="276" width="54" height="12" rx="2" fill="#F6F7F8"/><text x="347.0" y="285" fill="#57606F" font-size="7" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle" letter-spacing="0.14em">LỘ TRÌNH</text></g>
<g class="dd-edge" data-edge="0" data-a="U" data-b="AJ"><path d="M 144,196 L 144,140" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="1" data-a="U" data-b="AE"><path d="M 144,240 L 144,296" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="2" data-a="U" data-b="UC"><path d="M 224,208 L 264,208 Q 272,208 272,200 L 272,126 Q 272,118 280,118 L 320,118" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="3" data-a="COMP" data-b="UC"><path d="M 400,196 L 400,140" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="4" data-a="UC" data-b="UCS"><path d="M 480,118 L 576,118" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="5" data-a="SC" data-b="UCS"><path d="M 656,196 L 656,140" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="6" data-a="COMP" data-b="RI"><path d="M 400,240 L 400,296" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="7" data-a="SC" data-b="RIE"><path d="M 656,240 L 656,296" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="8" data-a="RI" data-b="RIE"><path d="M 480,308 L 576,308" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="9" data-a="CV" data-b="RI"><path d="M 576,408 L 536,408 Q 528,408 528,400 L 528,336 Q 528,328 520,328 L 480,328" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="10" data-a="RV" data-b="RI"><path d="M 400,396 L 400,340" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-edge" data-edge="11" data-a="TP" data-b="RV"><path d="M 224,418 L 320,418" fill="none" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="0" data-a="U" data-b="AJ"><line x1="139" y1="189" x2="149" y2="189" stroke="#4B5260" stroke-width="1.2"/><circle cx="144" cy="178" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="144" y1="152" x2="150" y2="140" stroke="#4B5260" stroke-width="1.2"/><line x1="144" y1="152" x2="138" y2="140" stroke="#4B5260" stroke-width="1.2"/><circle cx="144" cy="159" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="1" data-a="U" data-b="AE"><line x1="149" y1="247" x2="139" y2="247" stroke="#4B5260" stroke-width="1.2"/><circle cx="144" cy="258" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="144" y1="284" x2="138" y2="296" stroke="#4B5260" stroke-width="1.2"/><line x1="144" y1="284" x2="150" y2="296" stroke="#4B5260" stroke-width="1.2"/><circle cx="144" cy="277" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="2" data-a="U" data-b="UC"><line x1="231" y1="203" x2="231" y2="213" stroke="#4B5260" stroke-width="1.2"/><line x1="237" y1="203" x2="237" y2="213" stroke="#4B5260" stroke-width="1.2"/><line x1="308" y1="118" x2="320" y2="124" stroke="#4B5260" stroke-width="1.2"/><line x1="308" y1="118" x2="320" y2="112" stroke="#4B5260" stroke-width="1.2"/><circle cx="301" cy="118" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="3" data-a="COMP" data-b="UC"><line x1="395" y1="189" x2="405" y2="189" stroke="#4B5260" stroke-width="1.2"/><line x1="395" y1="183" x2="405" y2="183" stroke="#4B5260" stroke-width="1.2"/><line x1="400" y1="152" x2="406" y2="140" stroke="#4B5260" stroke-width="1.2"/><line x1="400" y1="152" x2="394" y2="140" stroke="#4B5260" stroke-width="1.2"/><circle cx="400" cy="159" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="4" data-a="UC" data-b="UCS"><line x1="487" y1="113" x2="487" y2="123" stroke="#4B5260" stroke-width="1.2"/><line x1="493" y1="113" x2="493" y2="123" stroke="#4B5260" stroke-width="1.2"/><line x1="564" y1="118" x2="576" y2="124" stroke="#4B5260" stroke-width="1.2"/><line x1="564" y1="118" x2="576" y2="112" stroke="#4B5260" stroke-width="1.2"/><circle cx="557" cy="118" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="5" data-a="SC" data-b="UCS"><line x1="651" y1="189" x2="661" y2="189" stroke="#4B5260" stroke-width="1.2"/><line x1="651" y1="183" x2="661" y2="183" stroke="#4B5260" stroke-width="1.2"/><line x1="656" y1="152" x2="662" y2="140" stroke="#4B5260" stroke-width="1.2"/><line x1="656" y1="152" x2="650" y2="140" stroke="#4B5260" stroke-width="1.2"/><circle cx="656" cy="159" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="6" data-a="COMP" data-b="RI"><line x1="405" y1="247" x2="395" y2="247" stroke="#4B5260" stroke-width="1.2"/><circle cx="400" cy="258" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="400" y1="284" x2="394" y2="296" stroke="#4B5260" stroke-width="1.2"/><line x1="400" y1="284" x2="406" y2="296" stroke="#4B5260" stroke-width="1.2"/><circle cx="400" cy="277" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="7" data-a="SC" data-b="RIE"><line x1="661" y1="247" x2="651" y2="247" stroke="#4B5260" stroke-width="1.2"/><line x1="661" y1="253" x2="651" y2="253" stroke="#4B5260" stroke-width="1.2"/><line x1="656" y1="284" x2="650" y2="296" stroke="#4B5260" stroke-width="1.2"/><line x1="656" y1="284" x2="662" y2="296" stroke="#4B5260" stroke-width="1.2"/><circle cx="656" cy="277" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="8" data-a="RI" data-b="RIE"><line x1="487" y1="303" x2="487" y2="313" stroke="#4B5260" stroke-width="1.2"/><line x1="493" y1="303" x2="493" y2="313" stroke="#4B5260" stroke-width="1.2"/><line x1="564" y1="308" x2="576" y2="314" stroke="#4B5260" stroke-width="1.2"/><line x1="564" y1="308" x2="576" y2="302" stroke="#4B5260" stroke-width="1.2"/><circle cx="557" cy="308" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="9" data-a="CV" data-b="RI"><line x1="569" y1="413" x2="569" y2="403" stroke="#4B5260" stroke-width="1.2"/><circle cx="558" cy="408" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><line x1="492" y1="328" x2="480" y2="322" stroke="#4B5260" stroke-width="1.2"/><line x1="492" y1="328" x2="480" y2="334" stroke="#4B5260" stroke-width="1.2"/><circle cx="499" cy="328" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="10" data-a="RV" data-b="RI"><line x1="395" y1="389" x2="405" y2="389" stroke="#4B5260" stroke-width="1.2"/><line x1="395" y1="383" x2="405" y2="383" stroke="#4B5260" stroke-width="1.2"/><line x1="400" y1="352" x2="406" y2="340" stroke="#4B5260" stroke-width="1.2"/><line x1="400" y1="352" x2="394" y2="340" stroke="#4B5260" stroke-width="1.2"/><circle cx="400" cy="359" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-label" data-edge="11" data-a="TP" data-b="RV"><line x1="231" y1="413" x2="231" y2="423" stroke="#4B5260" stroke-width="1.2"/><line x1="237" y1="413" x2="237" y2="423" stroke="#4B5260" stroke-width="1.2"/><line x1="308" y1="418" x2="320" y2="424" stroke="#4B5260" stroke-width="1.2"/><line x1="308" y1="418" x2="320" y2="412" stroke="#4B5260" stroke-width="1.2"/><circle cx="301" cy="418" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/></g>
<g class="dd-node" data-node="AJ"><rect x="64" y="96" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="64" y="96" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="144.0" y="132.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">async_jobs</text><text x="144.0" y="118.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Tác vụ nền</text></g>
<g class="dd-node" data-node="U"><rect x="64" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="64" y="196" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="144.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">users</text><text x="144.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Tài khoản</text></g>
<g class="dd-node" data-node="AE"><rect x="64" y="296" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="64" y="296" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="144.0" y="332.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">audit_events</text><text x="144.0" y="318.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Nhật ký thao tác</text></g>
<g class="dd-node" data-node="TP"><rect x="64" y="396" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="64" y="396" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="144.0" y="432.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">target_profiles</text><text x="144.0" y="418.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Hồ sơ mục tiêu</text></g>
<g class="dd-node" data-node="UC"><rect x="320" y="96" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="320" y="96" width="160" height="44" rx="6" fill="#c42b20" stroke="#C42B20" stroke-width="1" fill-opacity="0.08"/><text x="400.0" y="132.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">user_competencies</text><text x="400.0" y="118.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Mức thành thạo</text></g>
<g class="dd-node" data-node="COMP"><rect x="320" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="320" y="196" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="400.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">competencies</text><text x="400.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Năng lực</text></g>
<g class="dd-node" data-node="RI"><rect x="320" y="296" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="320" y="296" width="160" height="44" rx="6" fill="#c42b20" stroke="#C42B20" stroke-width="1" fill-opacity="0.08"/><text x="400.0" y="332.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">roadmap_items</text><text x="400.0" y="318.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Mục lộ trình</text></g>
<g class="dd-node" data-node="RV"><rect x="320" y="396" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="320" y="396" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="400.0" y="432.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">roadmap_versions</text><text x="400.0" y="418.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Phiên bản lộ trình</text></g>
<g class="dd-node" data-node="UCS"><rect x="576" y="96" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="576" y="96" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="656.0" y="132.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">user_competency_sources</text><text x="656.0" y="118.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Nguồn mức thành thạo</text></g>
<g class="dd-node" data-node="SC"><rect x="576" y="196" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="576" y="196" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="656.0" y="232.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">assessment_scores</text><text x="656.0" y="218.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Điểm competency</text></g>
<g class="dd-node" data-node="RIE"><rect x="576" y="296" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="576" y="296" width="160" height="44" rx="6" fill="#ffffff" stroke="#111418" stroke-width="1"/><text x="656.0" y="332.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">roadmap_item_evidence</text><text x="656.0" y="318.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Bằng chứng của mục</text></g>
<g class="dd-node" data-node="CV"><rect x="576" y="396" width="160" height="44" rx="6" fill="#F6F7F8"/><rect x="576" y="396" width="160" height="44" rx="6" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="656.0" y="432.0" fill="#4B5260" font-size="9" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" text-anchor="middle">content_versions</text><text x="656.0" y="418.0" fill="#111418" font-size="12" font-weight="600" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif" text-anchor="middle">Phiên bản nội dung</text></g>
<line x1="24" y1="480" x2="792" y2="480" stroke="#111418" stroke-width="0.8" stroke-opacity="0.1"/>
<text x="24" y="500" fill="#4B5260" font-size="8" font-family="&#x27;Geist Mono&#x27;, ui-monospace, SFMono-Regular, Menlo, Consolas, &#x27;DejaVu Sans Mono&#x27;, monospace" letter-spacing="0.14em">CHÚ GIẢI</text>
<line x1="100" y1="496" x2="132" y2="496" stroke="#4B5260" stroke-width="1.2"/><line x1="125" y1="501" x2="125" y2="491" stroke="#4B5260" stroke-width="1.2"/><line x1="119" y1="501" x2="119" y2="491" stroke="#4B5260" stroke-width="1.2"/><text x="140" y="499" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">đúng một</text>
<line x1="216" y1="496" x2="248" y2="496" stroke="#4B5260" stroke-width="1.2"/><line x1="241" y1="501" x2="241" y2="491" stroke="#4B5260" stroke-width="1.2"/><circle cx="230" cy="496" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><text x="256" y="499" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">không hoặc một</text>
<line x1="372" y1="496" x2="404" y2="496" stroke="#4B5260" stroke-width="1.2"/><line x1="392" y1="496" x2="404" y2="502" stroke="#4B5260" stroke-width="1.2"/><line x1="392" y1="496" x2="404" y2="490" stroke="#4B5260" stroke-width="1.2"/><circle cx="385" cy="496" r="4" fill="#F6F7F8" stroke="#4B5260" stroke-width="1.2"/><text x="412" y="499" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">không hoặc nhiều</text>
<rect x="536" y="490" width="20" height="12" rx="3" fill="#111418" stroke="#111418" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.3"/><text x="564" y="499" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">bảng ở sơ đồ khác</text>
<rect x="706" y="490" width="20" height="12" rx="3" fill="#c42b20" stroke="#C42B20" stroke-width="1" fill-opacity="0.08"/><text x="734" y="499" fill="#4B5260" font-size="9" font-family="&#x27;Geist&#x27;, system-ui, &#x27;Segoe UI&#x27;, Roboto, &#x27;Noto Sans&#x27;, Arial, sans-serif">bảng trung tâm</text>
</svg>

*ERD: hồ sơ năng lực, lộ trình và tác vụ*

### 4.3. Đặc tả dữ liệu

#### A. Tài khoản và hồ sơ mục tiêu — 10 bảng

**1. `users` — tài khoản và quyền truy cập**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `email` | `varchar(254)` NN; UQ trên `lower(email)` | Email chuẩn hóa; không dùng để xác định vị trí nghề nghiệp. |
| `display_name` | `varchar(120)` NN | Tên hiển thị. |
| `account_role` | `varchar(16)` NN; `candidate/admin` | Quyền ứng viên hoặc quản trị viên. |
| `status` | `varchar(20)` NN DEFAULT `active`; `active/disabled/deleting` | Khóa truy cập hoặc tiến trình xóa. |
| `created_at`, `updated_at` | `timestamptz` NN | Thời điểm tạo/cập nhật. |

**2. `auth_identities` — phương thức xác thực**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `user_id` | `uuid` NN FK → `users`; CASCADE | Tài khoản được xác thực. |
| `provider` | `varchar(16)` NN; `email/google/github` | Nhà cung cấp. |
| `subject` | `varchar(255)` NN | Định danh đã xác minh từ provider; với email là email chuẩn hóa. |
| `password_hash` | `text` N | Bắt buộc khi provider=`email`, phải NULL với OAuth; chỉ lưu hash mật khẩu. |
| `created_at` | `timestamptz` NN | Ngày liên kết. |

UQ(`provider`,`subject`), UQ(`user_id`,`provider`). OAuth phải xác minh token/code ở server; không nhận email tự khai làm bằng chứng đăng nhập. Token đặt lại mật khẩu và token làm mới được lưu dạng hash trong `auth_tokens`; Redis chỉ là cache/thu hồi nhanh, không thay CSDL làm nguồn dữ liệu chính thức.

**3. `auth_tokens` — token xác thực có vòng đời**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `user_id` | `uuid` NN FK → `users`; CASCADE | Chủ token; xóa tài khoản thì xóa token. |
| `purpose` | `varchar(24)` NN; `password_reset/refresh` | Phân biệt mục đích, không dùng reset token để đăng nhập trực tiếp. |
| `token_hash` | `char(64)` NN UQ | Hash token ngẫu nhiên đủ entropy; không lưu token gốc. |
| `created_at`, `expires_at` | `timestamptz` NN | Hết hạn bắt buộc sau thời điểm tạo. |
| `consumed_at`, `revoked_at` | `timestamptz` N | Reset chỉ dùng một lần; refresh có rotation và thu hồi. |

Đổi mật khẩu sử dụng và vô hiệu hóa reset token trong cùng transaction cập nhật password hash và thu hồi refresh tokens. Dùng khóa hàng/CAS để hai request đồng thời không dùng cùng một token hai lần. Thời hạn token là cấu hình bảo mật; phản hồi quên mật khẩu không tiết lộ email có tồn tại. OAuth state được tạo ngẫu nhiên, lưu ngắn hạn và chỉ dùng một lần; authorization code/provider subject được xác minh phía server trước khi liên kết identity.

**4. `role_families` — nhóm vị trí nghề nghiệp**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `code`, `name` | `varchar(40)`, `varchar(120)` NN; code UQ | Ví dụ Software Development, Data & AI. |
| `is_active` | `boolean` NN DEFAULT true | Ngừng dùng mà không xóa lịch sử. |

**5. `career_roles` — vị trí ứng tuyển**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `family_id` | `uuid` NN FK → `role_families` | Nhóm nghề nghiệp. |
| `code`, `name` | `varchar(40)`, `varchar(120)` NN; code UQ | Backend, Frontend, Fullstack, Mobile, AI Engineer, Data Engineer, Data Analyst. |
| `is_active` | `boolean` NN DEFAULT true | Khác với `users.account_role`. |

**6. `experience_levels` — cấp độ kinh nghiệm**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `code` | `varchar(16)` NN UQ; `intern/fresher/junior` | Phạm vi nghiệm thu. |
| `name` | `varchar(40)` NN | Tên hiển thị. |
| `sort_order` | `smallint` NN UQ CHECK ≥0 | Thứ tự cấp độ. |

**7. `target_profiles` — hồ sơ mục tiêu của ứng viên**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `user_id` | `uuid` NN FK → `users`; CASCADE | Chủ sở hữu. |
| `role_id`, `level_id` | `uuid` NN FK → `career_roles`, `experience_levels` | Vị trí và cấp độ đang nhắm tới. |
| `company_name` | `varchar(200)` N | Công ty tùy chọn. |
| `is_active` | `boolean` NN DEFAULT false | Chỉ một hồ sơ hoạt động trên mỗi ứng viên. |
| `created_at`, `updated_at` | `timestamptz` NN | Thời điểm tạo/cập nhật. |

Partial UQ trên `user_id WHERE is_active`; UQ(`id`,`user_id`) hỗ trợ kiểm tra quyền sở hữu xuyên bảng. Chuyển mục tiêu hoạt động trong một giao dịch khóa hàng tài khoản, bỏ cờ cũ rồi bật cờ mới.

**8. `stored_files` — metadata tệp riêng tư**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `user_id` | `uuid` NN FK → `users`; CASCADE | Chủ sở hữu; UQ(`id`,`user_id`). |
| `kind` | `varchar(16)` NN; `cv/audio` | Loại tệp. |
| `storage_key` | `text` NN UQ | Khóa trong kho tệp riêng; không phải URL công khai. |
| `mime_type`, `size_bytes` | `varchar(100)` NN, `bigint` NN CHECK ≥0 | Loại và dung lượng đã xác minh ở server. |
| `sha256` | `char(64)` NN | Kiểm tra toàn vẹn. |
| `state` | `varchar(20)` NN; `available/delete_pending/deleted` | Trạng thái xóa vật lý. |
| `created_at`, `expires_at`, `deleted_at` | `timestamptz` NN, N, N | Audio giữ lại phải có hạn ≤30 ngày; audio tạm xóa sau STT. |

CV giới hạn 5 MB, PDF/DOCX; kiểm tra chữ ký tệp ngoài phần mở rộng. Tệp mã hóa khi lưu; khóa mã hóa nằm ngoài CSDL. File phục vụ qua URL ngắn hạn có kiểm tra chủ sở hữu.

**9. `target_context_versions` — phiên bản ngữ cảnh CV/JD**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `target_profile_id`, `user_id` | `uuid` NN; FK ghép → `target_profiles(id,user_id)`; CASCADE | Ngăn tham chiếu mục tiêu người khác. |
| `version_no` | `integer` NN CHECK >0 | UQ(`target_profile_id`,`version_no`). |
| `cv_file_id` | `uuid` N FK → `stored_files`; SET NULL | Tệp CV cùng chủ sở hữu, loại `cv`. |
| `jd_ciphertext` | `bytea` N | JD mã hóa ở tầng ứng dụng; không ghi vào log. |
| `analysis_metadata` | `jsonb` NN DEFAULT `{}` | Nhà cung cấp/model, phiên bản parser, trạng thái phân tích; không chứa CV nguyên văn. |
| `created_at` | `timestamptz` NN | Mỗi lần sửa JD hoặc phân tích lại tạo phiên bản. |

UQ(`id`,`target_profile_id`,`user_id`) để session giữ đúng phiên bản thuộc hồ sơ. Kỹ năng trích xuất chỉ trở thành ngữ cảnh dùng chính thức sau khi ứng viên xác nhận.

**10. `target_skills` — kỹ năng trong ngữ cảnh mục tiêu**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `context_version_id` | `uuid` NN FK → `target_context_versions`; CASCADE | Phiên bản nguồn. |
| `competency_id` | `uuid` N FK → `competencies` | Liên kết chuẩn hóa nếu tìm được. |
| `name` | `varchar(160)` NN | Cho phép kỹ năng chưa có trong taxonomy. |
| `source` | `varchar(16)` NN; `cv/jd/both/manual` | Nguồn của kỹ năng. |
| `match_status` | `varchar(16)` NN; `matched/missing/unknown` | Thiếu CV không được tự nhận là khớp. |
| `priority` | `varchar(16)` NN; `required/preferred` | Mức yêu cầu. |
| `confirmed_at` | `timestamptz` N | NULL khi còn là gợi ý trích xuất. |

UQ theo context và tên chuẩn hóa. Không sửa kỹ năng thuộc context đã được sử dụng; tạo context version mới.

#### B. Danh mục tri thức — 5 bảng

**11. `domains` — miền tri thức**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `code`, `name` | `varchar(60)`, `varchar(160)` NN; code UQ | Định danh ổn định và tên miền. |
| `description` | `text` NN DEFAULT `''` | Mô tả. |
| `is_active`, `sort_order` | `boolean` NN DEFAULT true, `integer` NN DEFAULT 0 CHECK ≥0 | Hiển thị và thứ tự. |

**12. `topics` — chủ đề**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `domain_id` | `uuid` NN FK → `domains` | Mỗi topic có đúng một cha. |
| `code`, `name` | `varchar(60)`, `varchar(160)` NN | Code UQ; UQ tên chuẩn hóa trong cùng domain. |
| `description` | `text` NN DEFAULT `''` | Mô tả. |
| `is_active`, `sort_order` | `boolean` NN DEFAULT true, `integer` NN DEFAULT 0 CHECK ≥0 | Không chứa điểm/số lần luyện. |

**13. `competencies` — năng lực có thể đánh giá**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `topic_id` | `uuid` NN FK → `topics` | Mỗi competency có đúng một topic cha. |
| `code`, `name` | `varchar(80)`, `varchar(160)` NN | Code UQ; UQ tên chuẩn hóa trong cùng topic. |
| `description` | `text` NN DEFAULT `''` | Ý nghĩa năng lực, không phải điểm người học. |
| `is_active`, `sort_order` | `boolean` NN DEFAULT true, `integer` NN DEFAULT 0 CHECK ≥0 | Ẩn thay vì xóa khi đã được tham chiếu. |

**14. `role_level_competencies` — chuẩn năng lực theo vị trí/cấp độ**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `role_id`, `level_id`, `competency_id` | `uuid` NN FK → các danh mục tương ứng; PK ghép ba cột | Quan hệ nhiều–nhiều có cấp độ. |
| `target_score` | `numeric(4,2)` NN CHECK 0..10 | Mức kỳ vọng, không phải điểm cá nhân. |
| `priority_weight` | `numeric(6,3)` NN DEFAULT 1 CHECK >0 | Trọng số cấu hình được hiệu chỉnh. |

Role/Level của Domain/Topic được suy ra từ các competency con để tránh lưu các bộ ánh xạ mâu thuẫn nhau.

**15. `competency_prerequisites` — quan hệ tiên quyết**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `competency_id`, `prerequisite_id` | `uuid` NN FK → `competencies`; PK ghép | Năng lực phụ thuộc và năng lực phải có trước. |
| `minimum_score` | `numeric(4,2)` NN CHECK 0..10 | Ngưỡng gợi ý mở nội dung tiếp theo. |

CHECK hai ID khác nhau; trigger kiểm tra không tạo chu trình bằng truy vấn đệ quy trong giao dịch cập nhật taxonomy.

#### C. Nội dung và kiểm duyệt — 7 bảng

**16. `content_items` — định danh nội dung ổn định**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `kind` | `varchar(16)` NN; `question/problem` | Câu hỏi hoặc bài lập trình. |
| `slug` | `varchar(160)` NN UQ | Đường dẫn ổn định qua nhiều phiên bản. |
| `created_by` | `uuid` N FK → `users`; SET NULL | Người tạo, có thể là nội dung đề xuất bằng AI. |
| `created_at` | `timestamptz` NN | Ngày tạo định danh. |

**17. `content_versions` — nội dung được kiểm duyệt theo phiên bản**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `content_item_id` | `uuid` NN FK → `content_items` | Nội dung gốc. |
| `version_no` | `integer` NN CHECK >0; UQ cùng item | Số phiên bản. |
| `title`, `body` | `varchar(200)` NN, `text` NN | Tiêu đề, đề bài/câu hỏi. |
| `reference_answer`, `criteria` | `text` N, `jsonb` NN DEFAULT `[]` | Đáp án tham chiếu, tiêu chí; chỉ server/admin đọc phần bí mật. |
| `difficulty` | `varchar(8)` NN; `easy/medium/hard` | Mức độ khó. |
| `status` | `varchar(16)` NN; `draft/pending/approved/retired` | Vòng đời kiểm duyệt. |
| `payload` | `jsonb` NN DEFAULT `{}` | Schema version, ví dụ, ràng buộc, starter code/harness theo bốn ngôn ngữ, giới hạn sandbox. |
| `source` | `varchar(16)` NN; `admin/ai/import` | Nguồn tạo bản nháp. |
| `created_at`, `approved_at` | `timestamptz` NN, N | Duyệt bắt buộc có thời điểm và review chấp thuận. |

Partial UQ(`content_item_id`) khi status=`approved`: chỉ một bản được phân phối mới; duyệt bản mới chuyển bản cũ sang `retired` trong cùng giao dịch. Bản retired vẫn phục vụ lịch sử và chấm lại. Payload/test/quan hệ gán competency của bản đã duyệt bị khóa chỉnh sửa; muốn sửa phải sao chép thành bản nháp mới.

**18. `content_competencies` — năng lực được nội dung đánh giá**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `content_version_id`, `competency_id` | `uuid` NN FK; PK ghép | Một phiên bản gắn nhiều competency, không giới hạn cùng topic. |
| `weight` | `numeric(6,3)` NN DEFAULT 1 CHECK >0 | Mức đóng góp cấu hình khi đánh giá. |

**19. `content_audiences` — đối tượng phù hợp**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `content_version_id`, `role_id`, `level_id` | `uuid` NN FK; PK ghép | Gán nội dung với các cặp vị trí/cấp độ. |

Không dùng chuỗi role tự do. Ngân hàng chính thức lọc `approved`, Role/Level, competency và độ khó trước khi đề xuất.

**20. `test_cases` — bộ kiểm thử của đúng phiên bản bài**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `content_version_id` | `uuid` NN FK → `content_versions` | Trigger bảo đảm nội dung loại problem. |
| `ordinal` | `integer` NN CHECK >0; UQ cùng version | Thứ tự test. |
| `input_data`, `expected_output` | `jsonb` NN | Dữ liệu vào và kết quả chuẩn theo schema của harness. |
| `visibility` | `varchar(8)` NN; `sample/hidden` | Run dùng test mẫu; Submit/final dùng bộ đầy đủ. |
| `weight` | `numeric(6,3)` NN DEFAULT 1 CHECK >0 | Trọng số chấm tính đúng, lưu trong phiên bản. |

UQ(`id`,`content_version_id`) bảo đảm kết quả không trỏ test của phiên bản khác. Test ẩn và expected output không được gửi qua API ứng viên.

**21. `moderation_reviews` — lần kiểm duyệt nội dung**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `content_version_id` | `uuid` NN FK → `content_versions` | Bản được duyệt. |
| `reviewer_id` | `uuid` N FK → `users`; SET NULL | Quản trị viên thực hiện. |
| `decision` | `varchar(20)` NN; `approve/reject/request_revision` | Từ chối trả về draft, không thêm trạng thái công bố riêng. |
| `reason` | `text` N | Bắt buộc, không được để trống khi reject/request_revision. |
| `created_at` | `timestamptz` NN | Nhật ký bất biến của từng quyết định. |

**22. `audit_events` — nhật ký quản trị/vận hành đã tối giản**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `actor_id` | `uuid` N FK → `users`; SET NULL | Người thao tác; xóa tài khoản thì bỏ liên kết. |
| `action`, `resource_type` | `varchar(80)`, `varchar(40)` NN | Loại hành động và đối tượng. |
| `resource_key` | `text` N | ID nội dung dùng chung; không giữ ID cá nhân sau quy trình xóa. |
| `metadata` | `jsonb` NN DEFAULT `{}` | Chỉ whitelist thay đổi kỹ thuật, không transcript/code/JD/audio/email. |
| `created_at` | `timestamptz` NN | Thời điểm sự kiện. |

#### D. Phiên, thực thi và bằng chứng — 6 bảng

**23. `sessions` — phiên luyện tập hoặc phỏng vấn**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `user_id`, `target_profile_id`, `context_version_id` | `uuid` NN, NN, N; FK ghép đến hồ sơ/context cùng owner | Context có thể trống khi chưa dùng CV/JD. |
| `mode` | `varchar(16)` NN; `voice/coding/hr/technical` | Voice là luyện kiến thức, coding là nhóm lượt luyện code độc lập; HR/Technical là phỏng vấn. |
| `status` | `varchar(20)` NN; `configured/active/completed/interrupted` | Báo cáo chờ chấm được quản lý ở assessment/job, không giả thành phiên lỗi. |
| `duration_minutes` | `smallint` N; 15/30/45 với HR/Technical, NULL với voice/coding | Cấu hình thời lượng. |
| `difficulty` | `varchar(8)` NN; `easy/medium/hard` | Độ khó. |
| `context_snapshot` | `jsonb` NN | Tên role/level, kỹ năng đã xác nhận, ngữ cảnh mục tiêu tối giản tại lúc bắt đầu; không sao chép CV/JD nguyên văn. |
| `audio_retention_opt_in` | `boolean` NN DEFAULT false | Lựa chọn lưu bản ghi trước phiên. |
| `started_at`, `deadline_at`, `ended_at` | `timestamptz` N | Server ghi; voice/coding không có deadline, phỏng vấn active phải có deadline. |
| `end_reason` | `varchar(40)` N | Hết giờ, chủ động kết thúc, lỗi dịch vụ hoặc thiếu dữ liệu. |
| `finalization_key` | `uuid` N UQ | Khóa idempotency do server quản lý; một lần đóng phiên hợp lệ. |
| `created_at` | `timestamptz` NN | Tạo cấu hình phiên. |

CHECK ended_at không trước started_at; deadline của phỏng vấn bằng started_at cộng duration. Phiên phỏng vấn active chỉ nhận dữ liệu được server tiếp nhận trước deadline; phiên voice/coding nhận khi active và không áp thời hạn phỏng vấn. Trigger khóa `context_snapshot` và cấu hình sau bắt đầu; phiên đã đóng không mở lại. Thao tác “Luyện tiếp” tạo phiên hoặc lượt luyện mới.

Phiên coding là thực thể kỹ thuật nhóm một lần làm bài độc lập, không phải phiên phỏng vấn: không hard-stop, mỗi Run/Submit vẫn là execution riêng. Khi Submit hợp lệ hoặc người học kết thúc lần làm, chốt bằng chứng và tạo đánh giá code trong cùng pipeline. Run mẫu không tự nâng điểm năng lực. Session coding không tạo turn hội thoại; nghiệp vụ nhiều bài Technical giữ nguyên.

**24. `conversation_turns` — lượt hội thoại theo thứ tự**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `session_id` | `uuid` NN FK → `sessions`; CASCADE | Phiên sở hữu. |
| `sequence_no` | `integer` NN CHECK >0; UQ cùng session | Thứ tự chính thức do server xác định. |
| `client_event_id` | `uuid` N; UQ cùng session khi khác NULL | Chống gửi lại tạo trùng. |
| `speaker` | `varchar(12)` NN; `candidate/ai` | Chủ thể nói. |
| `source` | `varchar(16)` NN; `stt/typed/generated/bank` | Phân biệt transcript nhận dạng và câu trả lời nhập tay. |
| `text` | `text` NN DEFAULT `''` | Nội dung đã xác nhận; rỗng khi chờ STT, không coi là câu trả lời 0 điểm. |
| `processing_status` | `varchar(16)` NN; `pending_stt/ready/failed` | Phân biệt lượt đã nhận audio với transcript hoàn tất. |
| `content_version_id` | `uuid` N FK → `content_versions` | Câu hỏi chính thức; NULL với câu AI sinh trong phiên. |
| `generation_metadata` | `jsonb` NN DEFAULT `{}` | Model/prompt-version khi sinh câu hỏi; không tạo ngầm content item. |
| `audio_file_id` | `uuid` N FK → `stored_files`; SET NULL | Audio cùng chủ sở hữu, đúng loại và còn hạn. |
| `feedback` | `jsonb` N | Phản hồi tức thì; điểm có căn cứ lưu tại assessment_scores. |
| `received_at` | `timestamptz` NN DEFAULT now() | Mốc server nhận audio/văn bản để xét hạn, không phải lúc STT xong. |
| `transcript_completed_at` | `timestamptz` N | Lúc hoàn tất transcript; có thể sau deadline nếu audio đã nhận hợp lệ trước hạn. |

Server tiếp nhận audio hợp lệ trước hạn bằng lượt pending_stt. STT được điền text đúng một lần khi chuyển ready kể cả sau deadline; không chấp nhận audio mới sau hạn. Chỉ chốt evidence transcript khi ready; worker đánh giá chờ hữu hạn các lượt pending, nếu thất bại không tự thay bằng văn bản giả hay 0 điểm. Khi chấm một câu trả lời, evidence xác định được cả câu hỏi đi trước và câu trả lời. Sửa transcript sau chốt không ghi đè bằng chứng; yêu cầu sửa là đầu vào cho đánh giá lại.

**25. `session_problems` — bài coding được gán trong phiên**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `session_id`, `content_version_id` | `uuid` NN FK → `sessions`, `content_versions` | Phiên coding hoặc technical, phiên bản bài approved khi gán. |
| `ordinal` | `integer` NN CHECK >0; UQ cùng session | Mô hình nhiều bài, nghiệm thu mặc định một bài. |
| `language` | `varchar(16)` NN; `python/javascript/cpp/java` | Môi trường được ánh xạ bằng allowlist server. |
| `draft_code` | `text` NN DEFAULT `''` | Bản editor được server autosave. |
| `draft_revision` | `integer` NN DEFAULT 0 CHECK ≥0 | Kiểm soát cập nhật lạc thứ tự. |
| `saved_at` | `timestamptz` N | Thời điểm server nhận code cuối. |

UQ(`id`,`content_version_id`); trigger kiểm tra session coding/technical. Khi đóng phiên, sao chép draft hợp lệ cuối vào evidence code bất biến; draft không được sửa sau đó.

**26. `executions` — mỗi lần Run/Submit/chấm code cuối**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `user_id` | `uuid` NN FK → `users`; CASCADE | Người chạy mã. |
| `content_version_id` | `uuid` NN FK → `content_versions` | Phiên bản đề và test cố định. |
| `session_problem_id` | `uuid` N; FK ghép cùng content version → `session_problems` | Luyện độc lập cũng trỏ bài trong session mode=coding; NULL chỉ dành cho dữ liệu legacy chưa đối soát, không tạo mới ở luồng nghiệm thu. Owner phải trùng session. |
| `purpose` | `varchar(12)` NN; `run/submit/final` | Final chỉ do server tạo từ snapshot đã chốt. |
| `idempotency_key` | `uuid` NN; UQ cùng user | Chống nhân đôi khi retry HTTP/worker. |
| `language`, `code` | `varchar(16)` NN trong bốn ngôn ngữ; `text` NN | Bản code thực sự đã được đưa đi chạy. |
| `status` | `varchar(16)` NN; `queued/running/succeeded/failed` | Lỗi hạ tầng khác với verdict của mã nguồn. |
| `verdict` | `varchar(16)` N; `AC/WA/TLE/MLE/RE/CE` | NULL khi chưa có kết quả hợp lệ. |
| `runtime_ms`, `memory_kb` | `bigint` N CHECK ≥0 | Giá trị đo thực, NULL nếu chưa đo được. |
| `runner_metadata` | `jsonb` NN DEFAULT `{}` | Digest image, phiên bản harness, giới hạn thực thi. |
| `created_at`, `finished_at` | `timestamptz` NN, N | Thời điểm đưa job/chốt kết quả. |

UQ(`id`,`content_version_id`); partial UQ(`session_problem_id`) khi purpose=`final` bảo đảm một execution chính thức mỗi bài đã chốt. Retry cùng execution, không tạo lần chấm khác. Chấm lại giữ nguyên kết quả code gốc, trừ khi có quy trình tái chạy minh bạch từ cùng snapshot/harness.

**27. `execution_test_results` — kết quả từng test**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `execution_id`, `test_case_id`, `content_version_id` | `uuid` NN; PK(`execution_id`,`test_case_id`); FK ghép đến execution và test cùng version | Không chấm nhầm bộ test. |
| `verdict` | `varchar(16)` NN; `AC/WA/TLE/MLE/RE/CE` | Trạng thái test. |
| `runtime_ms`, `memory_kb` | `bigint` N CHECK ≥0 | Số đo theo test. |
| `actual_output`, `diagnostic` | `text` N | Output/log bị giới hạn kích thước và lọc nội dung; không lộ test ẩn cho ứng viên. |

**28. `evidence_artifacts` — bằng chứng đã chốt**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `session_id` | `uuid` NN FK → `sessions`; CASCADE | Phiên của bằng chứng. |
| `kind` | `varchar(16)` NN; `transcript/code/execution` | Loại bằng chứng. |
| `turn_id`, `session_problem_id`, `execution_id` | `uuid` N FK đến nguồn tương ứng | Đúng một nguồn theo kind; tất cả phải thuộc cùng session. |
| `payload` | `jsonb` NN | Bản chốt nội dung lượt nói, code cuối hoặc kết quả thực thi; có schema version. |
| `sha256` | `char(64)` NN | Hash payload chuẩn hóa để phát hiện thay đổi. |
| `sealed_at` | `timestamptz` NN | Thời điểm chốt. |

Bằng chứng transcript được chốt khi lượt ready để hỗ trợ feedback; code chốt khi đóng phiên; execution artifact được thêm khi worker final hoàn tất. Chỉ cho INSERT, không UPDATE nội dung sau sealed_at. Khi xóa dữ liệu cá nhân, xóa cả bản gốc và bản sao trong payload.

#### E. Đánh giá và hồ sơ năng lực — 7 bảng

**29. `rubric_versions` — tiêu chí chấm có phiên bản**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `code`, `version_no` | `varchar(80)` NN, `integer` NN CHECK >0; UQ ghép | Định danh bộ tiêu chí và số phiên bản. |
| `mode` | `varchar(16)` NN; `voice/coding/hr/technical` | Ngữ cảnh chấm. |
| `criteria` | `jsonb` NN | Tiêu chí, anchor 0–10, dimension, yêu cầu bằng chứng và cấu hình trọng số. |
| `status` | `varchar(16)` NN; `draft/published/retired` | Published không được sửa nội dung. |
| `created_at` | `timestamptz` NN | Ngày tạo. |

**30. `assessments` — phiên bản báo cáo/đánh giá**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `session_id` | `uuid` NN FK → `sessions`; CASCADE | Phiên được đánh giá. |
| `turn_id` | `uuid` N FK → `conversation_turns` | Có giá trị khi feedback/chấm theo lượt; NULL là báo cáo cả phiên. |
| `version_no` | `integer` NN CHECK >0 | Thứ tự trong cùng phạm vi session/turn. |
| `base_assessment_id` | `uuid` N FK → `assessments` | Bản gốc khi đánh giá lại; cùng session/phạm vi. |
| `rubric_version_id` | `uuid` NN FK → `rubric_versions` | Tiêu chí bất biến đã dùng. |
| `status` | `varchar(16)` NN; `proposed/accepted/superseded/rejected` | Chỉ bản accepted là hiện hành. |
| `provenance` | `jsonb` NN | Provider, model ID/version có sẵn, prompt version, cấu hình; code score ghi engine deterministic. Không lưu chain-of-thought. |
| `summary` | `jsonb` NN DEFAULT `{}` | Điểm mạnh/yếu, đề xuất, giải thích ngắn được phép hiển thị. |
| `reviewer_id` | `uuid` N FK → `users`; SET NULL | Quản trị viên chốt bản chấm lại; lần đầu có thể chấp nhận tự động sau validation. |
| `created_at`, `accepted_at` | `timestamptz` NN, N | Mốc tạo/chấp nhận. |

Hai bộ partial UQ: (`session_id`,`version_no`) khi turn_id NULL; (`session_id`,`turn_id`,`version_no`) khi turn_id khác NULL. Tương tự chỉ một status=`accepted` trong mỗi phạm vi. Trigger kiểm tra turn/rubric mode phù hợp. Trạng thái “Chờ đánh giá” trên UI được suy ra từ phiên đã đóng nhưng job đánh giá chưa thành công, không dựng báo cáo điểm giả.

**31. `assessment_scores` — điểm competency theo chiều đánh giá**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `assessment_id`, `competency_id` | `uuid` NN FK → `assessments`, `competencies` | Đối tượng chấm chuẩn hóa. |
| `dimension` | `varchar(20)` NN; `code/reasoning/content/communication/star` | Chấm code và lập luận độc lập. |
| `originating_score_id` | `uuid` N FK → `assessment_scores` | Điểm nguồn khi sao chép mục không đổi vào phiên bản đánh giá mới; NULL với điểm chấm mới. |
| `rubric_version_id` | `uuid` NN FK → `rubric_versions` | Rubric thực sự dùng cho mục điểm, kể cả khi khác rubric mặc định của báo cáo chấm lại. |
| `provenance` | `jsonb` NN | Model/prompt hoặc engine thực sự đã tạo điểm; điểm sao chép giữ nguyên provenance gốc. |
| `score` | `numeric(4,2)` N CHECK 0..10 | NULL khi insufficient_evidence. |
| `outcome` | `varchar(24)` NN; `scored/insufficient_evidence` | CHECK outcome phù hợp score NULL/NN. |
| `explanation` | `text` NN | Giải thích kết quả dựa trên rubric; không suy diễn từ số từ. |

UQ(`assessment_id`,`competency_id`,`dimension`). `originating_score_id` chỉ trỏ điểm thuộc phiên bản đánh giá trước của cùng session/phạm vi, competency và dimension, không tự trỏ hoặc tạo chu trình. Không có cột overall chung HR/Technical. Điểm code tính từ test/weight trong phiên bản bài và hiển thị kèm số test đạt/tổng.

**32. `assessment_score_evidence` — liên kết điểm với bằng chứng**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `score_id`, `evidence_id` | `uuid` NN FK → `assessment_scores`, `evidence_artifacts`; PK ghép | Bằng chứng phải thuộc cùng session với điểm. |
| `locator` | `jsonb` NN DEFAULT `{}` | Vị trí trích dẫn: số lượt, khoảng ký tự transcript, dòng code hoặc test. |

Điểm outcome=`scored` cần ít nhất một bằng chứng khi chấp nhận assessment; enforced bằng deferred constraint trigger/giao dịch kiểm tra trước commit.

**33. `reevaluation_requests` — yêu cầu đánh giá lại từng mục**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `user_id`, `session_id` | `uuid` NN FK → `users`, `sessions`; CASCADE | Chủ sở hữu bắt buộc khớp session. |
| `original_score_id` | `uuid` NN FK → `assessment_scores` | Mục điểm gốc. |
| `scope_key`, `competency_id`, `dimension` | `text` NN, `uuid` NN FK, `varchar(20)` NN | scope_key là `session` hoặc ID turn chuẩn hóa; trigger đối chiếu original_score. |
| `reason`, `reason_hash` | `text` NN không được để trống, `char(64)` NN | Lý do mới; hash chuẩn hóa ngăn gửi lại cùng lý do cho cùng mục. |
| `status` | `varchar(16)` NN; `pending/processing/approved/rejected` | Hai trạng thái đầu được tính đang xử lý. |
| `proposed_assessment_id` | `uuid` N FK → `assessments` | Kết quả AI đề xuất từ bằng chứng gốc. |
| `reviewer_id`, `resolution` | `uuid` N FK → `users` SET NULL, `text` N | Quản trị viên chốt và giải thích; bắt buộc khi đã giải quyết. |
| `created_at`, `resolved_at` | `timestamptz` NN, N | Thời điểm tiếp nhận/chốt. |

Partial UQ(`session_id`,`scope_key`,`competency_id`,`dimension`) khi pending/processing; UQ cùng khóa mục và reason_hash. Không khóa vĩnh viễn một mục sau một lần yêu cầu. Chấm lại tạo assessment version đầy đủ bằng cách sao chép điểm không đổi và thay điểm mục tiêu. Mỗi điểm sao chép ghi originating_score_id cùng rubric/provenance gốc và liên kết evidence cũ; chỉ mục được chấm mới ghi rubric/provenance của lần chấm lại. Không quy mọi điểm trong bản báo cáo mới cho một model mới chưa từng chấm chúng.

**34. `user_competencies` — mức năng lực cá nhân được tổng hợp**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `user_id`, `competency_id`, `dimension` | `uuid` NN FK, `uuid` NN FK, `varchar(20)` NN; UQ ghép | Mỗi ứng viên có mức riêng theo năng lực/chiều chấm. |
| `score` | `numeric(4,2)` N CHECK 0..10 | Không có bằng chứng hợp lệ thì NULL. |
| `sample_count` | `integer` NN DEFAULT 0 CHECK ≥0 | Số nguồn bằng chứng hiện hành hợp lệ. |
| `aggregation_version` | `varchar(40)` NN | Phiên bản cấu hình tổng hợp, không mặc định công thức tùy ý. |
| `updated_at` | `timestamptz` NN | Lần tổng hợp gần nhất. |

Đây là read model có thể tái dựng; không phải nguồn dữ liệu chính thức thay cho điểm và bằng chứng. Lọc phiên completed, assessment accepted; tránh tính hai lần cùng câu trả lời xuất hiện ở cả đánh giá lượt và báo cáo tổng hợp bằng khóa nguồn bằng chứng chuẩn hóa.

**35. `user_competency_sources` — nguồn góp vào mức năng lực**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `user_competency_id`, `score_id` | `uuid` NN FK → `user_competencies`, `assessment_scores`; PK ghép | Điểm phải cùng owner, competency và dimension. |
| `effective_weight` | `numeric(8,4)` NN CHECK >0 | Trọng số cấu hình áp dụng tại lần tổng hợp. |
| `evidence_key` | `text` NN | Khóa nguồn chuẩn hóa để loại bỏ trùng lặp; UQ cùng user_competency. |

#### F. Lộ trình và tác vụ — 4 bảng

**36. `roadmap_versions` — lịch sử lộ trình của mục tiêu**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `target_profile_id` | `uuid` NN FK → `target_profiles`; CASCADE | Mục tiêu sở hữu lộ trình. |
| `version_no` | `integer` NN CHECK >0; UQ cùng profile | Phiên bản tăng dần. |
| `context_version_id` | `uuid` N FK → `target_context_versions` | Context cùng target dùng để tính JD gap. |
| `is_current` | `boolean` NN DEFAULT false | Partial UQ target khi true. |
| `algorithm_version`, `configuration` | `varchar(40)` NN, `jsonb` NN | Quy tắc, cửa sổ dữ liệu và trọng số đã áp dụng. |
| `created_at` | `timestamptz` NN | Chỉ công bố bản đã sinh thành công. |

Giữ bản current trước nếu job mới lỗi; không xóa bản cũ trước khi tính xong. Đổi role/level vẫn giữ bối cảnh tóm tắt tương ứng trong configuration để giải thích lịch sử.

**37. `roadmap_items` — nội dung được đề xuất**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `roadmap_version_id` | `uuid` NN FK → `roadmap_versions`; CASCADE | Phiên bản lộ trình. |
| `ordinal` | `integer` NN CHECK >0; UQ cùng roadmap | Thứ tự ưu tiên. |
| `kind` | `varchar(16)` NN; `topic/voice/problem/interview` | Loại hoạt động. |
| `competency_id`, `content_version_id` | `uuid` N FK → danh mục/nội dung | Competency cho ôn/luyện nói; bài cụ thể dùng content version; interview có thể không có cả hai. |
| `priority`, `difficulty` | `varchar(8)` NN trong `high/medium/low`; `varchar(8)` NN trong `easy/medium/hard` | Mức đề xuất. |
| `reason_code`, `reason_text` | `varchar(40)` NN, `text` NN | Ví dụ JD_REQUIRED_NO_EVIDENCE, LOW_SCORE, PREREQUISITE; trường hợp thiếu bằng chứng phải nói rõ. |
| `status` | `varchar(16)` NN DEFAULT `todo`; `todo/in_progress/done` | Trạng thái thực hiện trong bản lộ trình. |

**38. `roadmap_item_evidence` — căn cứ đề xuất**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `roadmap_item_id`, `score_id` | `uuid` NN FK → `roadmap_items`, `assessment_scores`; PK ghép | Điểm cùng chủ sở hữu của mục tiêu. |

Mục thiếu bằng chứng có thể không có dòng nguồn điểm; lý do và context JD vẫn được lưu ở roadmap. Khi bản chấm mới thay thế bản cũ, lộ trình mới dùng điểm mới; lộ trình lịch sử tiếp tục giữ căn cứ cũ.

**39. `async_jobs` — tác vụ bền vững và cơ chế phát lại**

| Thuộc tính | Kiểu / ràng buộc | Diễn giải |
|---|---|---|
| `user_id` | `uuid` N FK → `users`; SET NULL | Chủ dữ liệu; NULL cho tác vụ hệ thống/dọn tệp sau xóa. |
| `kind` | `varchar(32)` NN | `execute_code/evaluate/reevaluate/build_roadmap/delete_file/purge_user`. |
| `aggregate_type`, `aggregate_id` | `varchar(40)` NN, `uuid` N | Tham chiếu thực thể job xử lý; server kiểm tra loại tồn tại và cùng owner. |
| `idempotency_key` | `varchar(200)` NN UQ | Một công việc logic chỉ được chốt một lần. |
| `payload` | `jsonb` NN DEFAULT `{}` | Chỉ ID và tham số tối thiểu; không chứa code/transcript/CV nguyên văn. |
| `status` | `varchar(16)` NN; `pending/running/succeeded/failed/cancelled` | PostgreSQL là nguồn trạng thái chính thức. |
| `attempt_count`, `max_attempts` | `integer` NN DEFAULT 0 CHECK ≥0; `integer` NN DEFAULT 3 CHECK >0 | Giới hạn retry là cấu hình vận hành, không đổi điểm/phiên. |
| `available_at`, `lease_until`, `finished_at` | `timestamptz` NN DEFAULT now(), N, N | Lịch retry, lease worker và kết thúc. |
| `error_code` | `varchar(80)` N | Mã lỗi đã lọc; không lưu request/provider response nhạy cảm. |
| `created_at` | `timestamptz` NN | Mốc tạo job. |

Redis chuyển tín hiệu hàng đợi/cache; mất Redis không làm mất job. Worker claim bằng khóa hàng/lease, chạy ngoài transaction, chốt kết quả idempotent. Job pending được phát lại từ PostgreSQL sau lỗi broker. Xóa tài khoản hủy job xử lý dữ liệu, scrub payload và chỉ giữ delete jobs với khóa kho tệp tối thiểu đến khi xóa xong.

### 4.4. Ràng buộc nghiệp vụ và giao dịch trọng yếu

| Tình huống | Cơ chế bảo đảm |
|---|---|
| Chuyển hồ sơ mục tiêu hoạt động | Khóa hàng user; cập nhật hai cờ trong một transaction; partial unique index ngăn hai hồ sơ active kể cả request đồng thời. |
| Bắt đầu phiên | Xác minh owner và context thuộc target; chốt role/level/kỹ năng tối giản; server ghi started_at/deadline_at. Không lấy deadline từ đồng hồ client. |
| Nhận turn/code | Khóa hoặc kiểm tra phiên active và thời hạn ở server; `client_event_id` chống trùng; code autosave dùng revision tăng dần; request quá hạn bị từ chối. |
| Hard-stop/đóng phiên nhiều lần | Khóa session `FOR UPDATE`; nếu đã đóng trả cùng kết quả. Trong cùng transaction chốt code snapshot từ dữ liệu server đã nhận, ghi ended_at, tạo final executions và async_jobs bằng khóa duy nhất. Scheduler và nút kết thúc dùng cùng một đường xử lý. Audio đã nhận đúng hạn được STT hoàn tất rồi chốt transcript một lần; không sửa sealed evidence và không mở lại phiên. |
| Worker chạy code hoàn tất | Chốt kết quả đúng execution/test version và tạo execution evidence một lần. Lỗi hệ thống không tự quy thành WA/0; job được retry. |
| Công bố báo cáo đầu tiên | Kiểm tra bằng chứng, rubric và schema output; chưa có test final thì báo chờ đánh giá. Chỉ phiên completed được đóng góp năng lực; coding chỉ tính Submit đầy đủ, không tính Run mẫu. Feedback voice chấm từng lượt nhưng chỉ tổng hợp khi phiên kết thúc hợp lệ. |
| Chấp nhận chấm lại | Khóa phạm vi assessment; kiểm tra phiên bản nguồn chưa bị thay thế ngoài dự kiến; chuyển bản accepted cũ thành superseded, bản đề xuất thành accepted và chốt request trong cùng transaction. Ghi job cập nhật mastery/roadmap. Nếu bản nguồn đã cũ, yêu cầu người duyệt xem lại trên bản hiện hành. |
| Tính lại năng lực | Chỉ lấy accepted scores có evidence hợp lệ, đúng owner, không từ phiên interrupted; loại bỏ nguồn trùng lặp. Lưu cấu hình và danh sách nguồn; retry không cộng dồn điểm thêm lần nữa. |
| Duyệt phiên bản nội dung | Kiểm tra đủ competency, đối tượng, rubric/tiêu chí và test/harness bốn ngôn ngữ khi là problem. Khóa item, retire bản cũ rồi approve bản mới. Các references lịch sử không đổi. |
| Xóa dữ liệu | Xóa mọi bản sao cá nhân trong turn, evidence, assessment, context, code, roadmap và cache; xếp job xóa tệp trước khi mất khóa kho tệp. Quy trình chi tiết ở mục 4.5. |

Chỉ mục truy vấn chính: `sessions(user_id,created_at DESC)`, `conversation_turns(session_id,sequence_no)`, `executions(user_id,created_at DESC)`, `content_versions(status,difficulty)`, `target_skills(context_version_id,confirmed_at)`, `assessment_scores(competency_id,dimension)`, `async_jobs(status,available_at)` và các FK dùng join thường xuyên. Không lập chỉ mục toàn văn lên CV/JD chưa có nhu cầu và cơ chế bảo vệ thích hợp.

### 4.5. Vòng đời, quyền truy cập và xóa dữ liệu

1. **Phân quyền:** mọi truy vấn dữ liệu cá nhân lọc owner từ danh tính xác thực, không tin user_id do client gửi. Quản trị viên chỉ truy cập bằng chứng cần thiết cho yêu cầu đánh giá lại được xử lý; ghi audit không sao chép nội dung. Quyền quản trị nội dung không mặc nhiên cho phép tải toàn bộ CV/audio người học.
2. **CV/JD:** giữ trong ngữ cảnh mục tiêu cho đến khi được thay/xóa hoặc tài khoản bị xóa. Xóa CV đặt metadata vào delete_pending và hủy tham chiếu tệp; snapshot phiên chỉ giữ kỹ năng/ngữ cảnh tối giản, không giữ bản CV để yêu cầu xóa luôn được thực hiện đầy đủ. JD được mã hóa, không đưa nguyên văn vào audit hoặc payload job.
3. **Audio:** mặc định chỉ tồn tại tạm cho STT, xóa ngay sau xử lý hoặc sau cleanup lỗi. Bật lưu bản ghi trước phiên mới được giữ tới tối đa 30 ngày từ khi tạo tệp; `expires_at` và cleanup job thực thi cả với tệp không còn tham chiếu. Xóa audio không xóa transcript/báo cáo.
4. **Lịch sử:** transcript, code, điểm, nguồn bằng chứng và roadmap được giữ khi tài khoản còn tồn tại, phục vụ xem lại/chấm lại. Xóa riêng dữ liệu bằng chứng phải xóa cả payload sao chép, loại nguồn khỏi mastery và tạo lại roadmap; báo cáo liên quan hiển thị bằng chứng đã xóa/chưa đủ dữ liệu, không tự tạo nội dung thay thế.
5. **Xóa tài khoản:** xác thực lại, đặt `users.status=deleting`, thu hồi phiên đăng nhập, dừng nhận job mới và hủy job đang chờ. Lấy danh sách storage keys vào delete jobs tối giản, xóa dữ liệu cá nhân theo chuỗi phụ thuộc (gồm snapshot/evidence/assessment); scrub cache, job và audit rồi xóa user. Không dùng dữ liệu đó cho lần gọi AI tiếp theo. Worker đang chạy phải kiểm tra trạng thái xóa trước khi công bố kết quả; không phục hồi dữ liệu đã bị xóa.
6. **Xóa vật lý và backup:** job dọn tệp có retry, ghi nhận hoàn thành; không báo đã xóa tệp nếu chỉ mới xóa metadata. Backup mã hóa hết hạn tối đa 30 ngày. Khi khôi phục backup phải áp lại danh sách yêu cầu xóa trước khi đưa hệ thống phục vụ. Tích hợp AI/STT/TTS phải dùng cấu hình không huấn luyện từ dữ liệu gửi và chính sách lưu phù hợp; không khẳng định xóa được bản sao phía nhà cung cấp nếu hợp đồng/API chưa bảo đảm.
7. **Nội dung dùng chung:** vô hiệu hóa/retire khi đã được tham chiếu; xóa bản nháp chưa dùng phải xóa test và bảng nối tương ứng. Không cascade xóa taxonomy vào lịch sử cá nhân. Đổi tên hiển thị không làm đổi mã định danh của competency.

### 4.6. Đối chiếu với CSDL hiện tại và hướng chuyển đổi

| Hiện trạng SQLite | Thiết kế nghiệm thu | Chuyển đổi cần thực hiện |
|---|---|---|
| `users` chứa role/level/company trực tiếp | users + auth_identities + target_profiles + context versions | Tách quyền tài khoản khỏi career role; tạo hồ sơ mục tiêu ban đầu cho người dùng hiện hữu. OAuth phải tích hợp xác minh thật. |
| `user_skills` chỉ giữ danh sách mới nhất | target_skills theo context version | Gán dữ liệu cũ vào một phiên bản nhập; ghi nguồn unknown khi không truy được CV/JD. |
| `taxonomy_domains/topics/competencies` có role JSON và điểm global | domains/topics/competencies + role-level mapping + user_competencies | Chuẩn hóa mapping. **Không chia điểm global cho mọi user**; chỉ tái dựng tiến độ khi có bằng chứng gắn đúng người. |
| `taxonomy_logs` | audit_events | Chuyển nội dung phù hợp, lọc thông tin cá nhân; ghi nhận nguồn legacy. |
| `problems` và test nằm trong runner | content_items/versions, test_cases, content mappings | Nhập phiên bản đề/test/harness, giữ nguồn và kiểm duyệt; không tự gán approved nếu chưa chứng minh được trạng thái cũ. |
| `submissions` chứa result JSON | executions + execution_test_results | Chuẩn hóa ngôn ngữ/verdict, giữ phép đo có thật; thiếu phép đo ghi NULL. |
| `interview_sessions` chứa turns JSON | sessions + conversation_turns + session_problems | Tách lượt và draft; bổ sung deadline server và owner constraints. Phiên legacy thiếu căn cứ không giả thành bằng chứng chuẩn mới. |
| `reports` chứa transcript/code/competency JSON | evidence_artifacts + assessments + scores + score_evidence | Gắn competency thật, giữ nguồn legacy; không nâng cấp công thức từ khóa thành nhãn “AI đánh giá ngữ nghĩa”. |
| `reevaluations` unique vĩnh viễn theo report/competency | reevaluation_requests theo mục, chỉ unique khi đang xử lý | Giữ yêu cầu cũ và lý do; bổ sung kết quả, người duyệt, phiên bản chấm. |
| `moderation_queue`, `moderation_history` | content_versions + moderation_reviews | Giữ liên kết nội dung/phiên bản, tác giả và quyết định thay vì lịch sử rời rạc. |
| Roadmap sinh trực tiếp, không lưu | roadmap_versions/items/evidence | Chỉ có phiên bản đầu sau khi chạy thuật toán mới; không tự tạo lịch sử lộ trình. |
| Chạy subprocess đồng bộ | persisted async_jobs + worker Docker | Không xem timeout subprocess hiện tại là đạt BR3; phải triển khai và kiểm chứng container không mạng, read-only root, tài nguyên giới hạn. |

Thứ tự chuyển đổi đề xuất: tạo danh mục và schema → nhập dữ liệu gốc có provenance → tạo hồ sơ mục tiêu → chuyển nội dung/test → chuyển phiên/bằng chứng có kiểm chứng → tái dựng năng lực/lộ trình từ nguồn hợp lệ → đối soát số lượng và thử các giao dịch đồng thời/xóa dữ liệu. Đây là **kế hoạch kỹ thuật**, chưa phải migration đã chạy.
