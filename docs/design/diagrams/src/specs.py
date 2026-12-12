"""Diagram specifications for Template2_Design (hand-placed, 4px grid)."""

from ddkit import Diagram

ER_LEGEND = [
    {"kind": "card", "sym": "1", "text": "đúng một", "w": 116},
    {"kind": "card", "sym": "0..1", "text": "không hoặc một", "w": 156},
    {"kind": "card", "sym": "0..*", "text": "không hoặc nhiều", "w": 164},
    {"kind": "focal", "text": "khái niệm trung tâm", "w": 170},
]


def eer_goal_knowledge():
    d = Diagram("eer-muc-tieu-tri-thuc", "Sơ đồ EER: mục tiêu và tri thức",
                "Các thực thể về hồ sơ mục tiêu của ứng viên, định hướng nghề nghiệp, cây tri thức và ngân hàng nội dung cùng lực lượng của từng quan hệ.",
                1112, 640, "Mô hình quan niệm · 2.2", legend=ER_LEGEND, oy=40)
    d.zone(16, 60, 352, 356, "Mục tiêu cá nhân")
    d.zone(384, 60, 448, 272, "Định hướng nghề nghiệp")
    d.zone(640, 380, 200, 188, "Ngân hàng nội dung")
    d.zone(888, 60, 208, 412, "Cây tri thức")
    W, H = 152, 40
    d.node("UV", 32, 96, W, H, "Ứng viên")
    d.node("HS", 32, 216, W, H, "Hồ sơ mục tiêu", kind="focal")
    d.node("TL", 32, 356, W, H, "Tài liệu CV/JD")
    d.node("KN", 200, 356, W, H, "Kỹ năng đã xác nhận")
    d.node("ROLE", 408, 148, W, H, "Role nghề nghiệp")
    d.node("LEVEL", 408, 268, W, H, "Level")
    d.node("YC", 664, 92, W, H, "Yêu cầu năng lực")
    d.node("PB", 664, 412, W, H, "Phiên bản nội dung")
    d.node("ND", 664, 508, W, H, "Nội dung ngân hàng")
    d.node("DOMAIN", 912, 92, W, H, "Domain")
    d.node("TOPIC", 912, 192, W, H, "Topic")
    d.node("COMP", 912, 292, W, H, "Competency", kind="focal")
    d.node("QH", 912, 412, W, H, "Quan hệ tiên quyết")

    d.edge("UV", "HS", [(108, 136), (108, 216)], "sở hữu", cards=("1", "0..*"))
    d.edge("HS", "TL", [(72, 256), (72, 356)], "có ngữ cảnh", lab=(0, "right", 0.44), cards=("1", "0..*"))
    d.edge("HS", "KN", [(160, 256), (160, 316), (276, 316), (276, 356)], "xác nhận", lab=(1, "above"), cards=("1", "0..*"))
    d.edge("HS", "ROLE", [(184, 228), (296, 228), (296, 168), (408, 168)], "được chọn", lab=(2, "above"), cards=("0..*", "1"))
    d.edge("HS", "LEVEL", [(184, 244), (280, 244), (280, 288), (408, 288)], "được chọn", lab=(2, "above"), cards=("0..*", "1"))
    d.edge("ROLE", "YC", [(484, 148), (484, 104), (664, 104)], "quy định", lab=(1, "above"), cards=("1", "0..*"))
    d.edge("LEVEL", "YC", [(560, 280), (628, 280), (628, 120), (664, 120)], "áp dụng", lab=(1, "right", 0.325), cards=("1", "0..*"))
    d.edge("ROLE", "PB", [(560, 176), (592, 176), (592, 424), (664, 424)], "phù hợp", lab=(1, "right", 0.726), cards=("0..*", "0..*"))
    d.edge("LEVEL", "PB", [(484, 308), (484, 440), (664, 440)], "phù hợp", lab=(1, "above", 0.3), cards=("0..*", "0..*"))
    d.edge("COMP", "YC", [(912, 304), (848, 304), (848, 112), (816, 112)], "được yêu cầu", lab=(1, "left", 0.55), cards=("1", "0..*"))
    d.edge("COMP", "PB", [(912, 320), (880, 320), (880, 432), (816, 432)], "đánh giá", lab=(1, "left", 0.45), cards=("0..*", "0..*"))
    d.edge("DOMAIN", "TOPIC", [(988, 132), (988, 192)], "phân cấp", cards=("1", "0..*"))
    d.edge("TOPIC", "COMP", [(988, 232), (988, 292)], "phân cấp", cards=("1", "0..*"))
    d.edge("COMP", "QH", [(984, 332), (984, 412)], "tiên quyết", lab=(0, "left", 0.5), cards=("1", "0..*"),
           title="Competency (1 — 0..*) Quan hệ tiên quyết: là năng lực tiên quyết")
    d.edge("COMP", "QH", [(1024, 332), (1024, 412)], "phụ thuộc", lab=(0, "right", 0.5), cards=("1", "0..*"),
           title="Competency (1 — 0..*) Quan hệ tiên quyết: là năng lực phụ thuộc")
    d.edge("ND", "PB", [(740, 508), (740, 452)], "có lịch sử", cards=("1", "0..*"))
    return d


def zh(p, q, mx):
    """Horizontal exit, vertical run at mx, horizontal entry."""
    return [p, (mx, p[1]), (mx, q[1]), q]


def zv(p, q, my):
    """Vertical exit, horizontal run at my, vertical entry."""
    return [p, (p[0], my), (q[0], my), q]


def eer_activity_evidence():
    d = Diagram("eer-hoat-dong-bang-chung", "Sơ đồ EER: hoạt động và bằng chứng",
                "Các phiên phỏng vấn và luyện kiến thức, lượt hội thoại, bài trong phiên và lượt chạy mã cùng nguồn tạo ra bằng chứng đã chốt.",
                1040, 480, "Mô hình quan niệm · 2.3", legend=ER_LEGEND[:3] + [{"kind": "ref", "text": "khái niệm của sơ đồ khác", "w": 190}], oy=24)
    W, H = 168, 40
    d.node("UV", 24, 96, W, H, "Ứng viên", "xem 2.2", kind="ref")
    d.node("HS", 24, 224, W, H, "Hồ sơ mục tiêu", "xem 2.2", kind="ref")
    d.node("PPV", 288, 96, W, H, "Phiên phỏng vấn")
    d.node("PLKT", 288, 216, W, H, "Phiên luyện kiến thức")
    d.node("BTP", 552, 96, W, H, "Bài trong phiên")
    d.node("PBND", 816, 96, W, H, "Phiên bản nội dung", "xem 2.2", kind="ref")
    d.node("LHT", 552, 216, W, H, "Lượt hội thoại")
    d.node("LCM", 816, 216, W, H, "Lượt chạy mã")
    d.node("BC", 552, 336, W, H, "Bằng chứng", kind="focal")
    d.edge("UV", "PPV", [(192, 108), (288, 108)], "tham gia", cards=("1", "0..*"))
    d.edge("UV", "PLKT", zh((192, 124), (288, 224), 224), "luyện tập", lab=(1, "left", 0.5), cards=("1", "0..*"))
    d.edge("HS", "PPV", zh((192, 236), (288, 124), 256), "ngữ cảnh", lab=(1, "right", 0.45), cards=("1", "0..*"))
    d.edge("HS", "PLKT", [(192, 248), (288, 248)], "ngữ cảnh", lab=(0, "below"), cards=("1", "0..*"))
    d.edge("PPV", "BTP", [(456, 104), (552, 104)], "giao bài", cards=("1", "0..*"))
    d.edge("PPV", "LHT", zh((456, 116), (552, 228), 520), "ghi nhận", lab=(1, "right", 0.5), cards=("1", "0..*"))
    d.edge("PPV", "BC", zh((456, 128), (552, 348), 488), "chốt", lab=(1, "left", 0.78), cards=("1", "0..*"))
    d.edge("PLKT", "LHT", [(456, 244), (552, 244)], None, cards=("1", "0..*"),
           title="Phiên luyện kiến thức (1 — 0..*) Lượt hội thoại: ghi nhận")
    d.edge("PLKT", "BC", [(372, 256), (372, 364), (552, 364)], "ghi nhận", lab=(1, "below"), cards=("1", "0..*"))
    d.edge("PBND", "BTP", [(816, 116), (720, 116)], "phiên bản", cards=("1", "0..*"))
    d.edge("BTP", "LCM", zh((720, 128), (816, 236), 768), "khi phỏng vấn", lab=(1, "right", 0.5), cards=("0..1", "0..*"))
    d.edge("PBND", "LCM", [(900, 136), (900, 216)], "bộ test", cards=("1", "0..*"))
    d.edge("UV", "LCM", [(108, 96), (108, 56), (1016, 56), (1016, 236), (984, 236)], "chạy mã", lab=(1, "above"), cards=("1", "0..*"))
    d.edge("LCM", "BC", [(900, 256), (900, 356), (720, 356)], "coding độc lập", lab=(1, "above"), cards=("1", "0..*"))
    return d


def eer_assessment():
    d = Diagram("eer-danh-gia-ca-nhan-hoa", "Sơ đồ EER: đánh giá và cá nhân hóa",
                "Báo cáo, phiên bản đánh giá, điểm competency, yêu cầu đánh giá lại cùng hồ sơ năng lực và lộ trình của từng ứng viên.",
                960, 620, "Mô hình quan niệm · 2.3", legend=ER_LEGEND[:3] + [{"kind": "ref", "text": "khái niệm của sơ đồ khác", "w": 190}], oy=40)
    d.zone(12, 64, 936, 212, "Đánh giá và đánh giá lại")
    d.zone(12, 344, 936, 196, "Cá nhân hóa")
    W, H = 176, 40
    d.node("PPV", 24, 96, W, H, "Phiên phỏng vấn", "xem 2.3a", kind="ref")
    d.node("BCAO", 272, 96, W, H, "Báo cáo")
    d.node("PBDG", 520, 96, W, H, "Phiên bản đánh giá", kind="focal")
    d.node("BC", 768, 96, W, H, "Bằng chứng", "xem 2.3a", kind="ref")
    d.node("QTV", 24, 216, W, H, "Quản trị viên")
    d.node("YC", 272, 216, W, H, "Yêu cầu đánh giá lại")
    d.node("DC", 520, 216, W, H, "Điểm competency")
    d.node("COMP", 768, 216, W, H, "Competency", "xem 2.2", kind="ref")
    d.node("HS", 24, 376, W, H, "Hồ sơ mục tiêu", "xem 2.2", kind="ref")
    d.node("PBLT", 272, 376, W, H, "Phiên bản lộ trình", kind="focal")
    d.node("MLT", 520, 376, W, H, "Mục lộ trình")
    d.node("UV", 24, 480, W, H, "Ứng viên", "xem 2.2", kind="ref")
    d.node("HSNL", 768, 480, W, H, "Hồ sơ năng lực")
    d.edge("PPV", "BCAO", [(200, 116), (272, 116)], "sau phiên", cards=("1", "0..1"))
    d.edge("BCAO", "PBDG", [(448, 116), (520, 116)], "lịch sử", cards=("1", "0..*"))
    d.edge("PBDG", "BC", [(696, 116), (768, 116)], "dựa trên", cards=("0..*", "0..*"))
    d.edge("PBDG", "DC", [(648, 136), (648, 216)], "chi tiết", cards=("1", "0..*"))
    d.edge("COMP", "DC", [(768, 236), (696, 236)], "được chấm", cards=("1", "0..*"))
    d.edge("PBDG", "YC", zv((568, 136), (360, 216), 176), "xem xét", lab=(1, "above"), cards=("1", "0..*"))
    d.edge("QTV", "YC", [(200, 236), (272, 236)], "xử lý", cards=("0..1", "0..*"))
    d.edge("COMP", "HSNL", [(856, 256), (856, 480)], "tổng hợp", lab=(0, "right", 0.62), cards=("1", "0..*"))
    d.edge("UV", "HSNL", [(200, 500), (768, 500)], "mức riêng", lab=(0, "above", 0.5), cards=("1", "0..*"))
    d.edge("UV", "PBLT", [(112, 480), (112, 448), (360, 448), (360, 416)], "nhận đề xuất", lab=(1, "above"), cards=("1", "0..*"))
    d.edge("HS", "PBLT", [(200, 396), (272, 396)], "định hướng", cards=("1", "0..*"))
    d.edge("PBLT", "MLT", [(448, 396), (520, 396)], "gồm", cards=("1", "0..*"))
    return d


def state_session():
    d = Diagram("trang-thai-phien", "Vòng đời phiên và kết quả đánh giá",
                "Trạng thái của một phiên từ lúc bắt đầu, đóng phiên, chờ đánh giá, có kết quả, xem xét đánh giá lại và nhánh gián đoạn.",
                1024, 360, "Mô hình quan niệm · 2.5", oy=56)
    SW, SH = 136, 48
    d.node("START", 24, 136, 16, 16, "", shape="start")
    d.node("S1", 152, 120, SW, SH, "Đang diễn ra", shape="state")
    d.node("S2", 376, 120, SW, SH, "Đã đóng", shape="state")
    d.node("S3", 600, 120, SW, SH, "Chờ đánh giá", shape="state")
    d.node("S4", 824, 120, SW, SH, "Có kết quả", kind="focal", shape="state")
    d.node("S5", 824, 280, SW, SH, "Chờ xem xét", shape="state")
    d.node("S6", 152, 280, SW, SH, "Gián đoạn", shape="state")
    d.node("END", 376, 296, 16, 16, "", shape="end")
    a = dict(arrow=True)
    d.edge("START", "S1", [(40, 144), (152, 144)], "bắt đầu phiên", **a, title="Bắt đầu phiên, chốt ngữ cảnh → Đang diễn ra")
    d.edge("S1", "S1", [(184, 120), (184, 96), (256, 96), (256, 120)], "mất kết nối", **a, title="Đang diễn ra → Đang diễn ra: mất kết nối, nối lại khi còn giờ")
    d.edge("S1", "S2", [(288, 144), (376, 144)], "hết giờ/dừng", **a, title="Đang diễn ra → Đã đóng: hết giờ hoặc kết thúc sớm")
    d.edge("S1", "S6", [(220, 168), (220, 280)], "thiếu chứng cứ", **a, title="Đang diễn ra → Gián đoạn: sự cố làm thiếu bằng chứng")
    d.edge("S2", "S3", [(512, 144), (600, 144)], "chốt dữ liệu", **a, title="Đã đóng → Chờ đánh giá: chốt code và transcript")
    d.edge("S3", "S3", [(632, 120), (632, 96), (704, 96), (704, 120)], "thử lại có hạn", **a, title="Chờ đánh giá → Chờ đánh giá: tác vụ chấm lỗi, thử lại có giới hạn")
    d.edge("S3", "S4", [(736, 144), (824, 144)], "chấm xong", arrow=True, color="accent", title="Chờ đánh giá → Có kết quả: đánh giá thành công")
    d.edge("S4", "S5", [(856, 168), (856, 280)], "xin chấm lại", lab=(0, "left"), **a, title="Có kết quả → Chờ xem xét: yêu cầu đánh giá lại có lý do")
    d.edge("S5", "S4", [(928, 280), (928, 168)], "quản trị chốt", lab=(0, "right"), **a, title="Chờ xem xét → Có kết quả: quản trị viên chốt phiên bản")
    d.edge("S6", "END", [(288, 304), (376, 304)], "xem lại", **a, title="Gián đoạn → kết thúc: chỉ xem lại, không cập nhật năng lực")
    return d


def tree_system():
    d = Diagram("cay-phan-ra-he-thong", "Cây phân rã hệ thống DevOrDead",
                "Hệ thống chia thành kênh tương tác, ứng dụng nghiệp vụ FastAPI với bảy module, xử lý nền và lưu trữ vận hành.",
                1008, 640, "Thiết kế kiến trúc · 3.1", oy=24)
    from ddkit import MUTED
    d.node("ROOT", 416, 40, 176, 44, "DevOrDead", "hệ thống", kind="focal")
    cols = [
        ("UX", "Kênh tương tác", "frontend", [("Landing Three.js", "trang /"), ("Ứng dụng React", "ứng viên · quản trị")]),
        ("APP", "Ứng dụng nghiệp vụ", "FastAPI · module", [
            ("Tài khoản, phân quyền", "UC01"), ("Hồ sơ mục tiêu, CV/JD", "UC02–03"), ("Tri thức, luyện kiến thức", "UC04–06"),
            ("Bài tập, chấm code", "UC07–09"), ("Điều phối phỏng vấn", "UC10–13"), ("Báo cáo, lộ trình", "UC14–16"), ("Danh mục, kiểm duyệt", "UC17–18")]),
        ("WORK", "Xử lý nền", "worker", [("Worker sandbox", "Docker · chấm code"), ("Worker đánh giá", "AI · STT · TTS"), ("Tác vụ vòng đời", "thời hạn · lưu trữ · xóa")]),
        ("DATA", "Lưu trữ, vận hành", "hạ tầng", [("PostgreSQL", "dữ liệu chính thức"), ("Redis", "hàng đợi · cache phiên"), ("Kho tệp riêng tư", "CV · audio")]),
    ]
    paths = []
    bus_y = 112
    xs = []
    for i, (cid, name, sub, leaves) in enumerate(cols):
        x = 16 + i * 248
        bx = x + 116
        xs.append(bx)
        d.node(cid, x, 140, 232, 44, name, sub, kind="backend")
        spine = x + 20
        for j, (ln, ls) in enumerate(leaves):
            y = 212 + j * 56
            d.node(f"{cid}{j}", x + 40, y, 192, 44, ln, ls, kind="store" if cid == "DATA" else "backend")
            if j < len(leaves) - 1:
                paths.append(f"M {spine},{y + 22} H {x + 40}")
        last = 212 + (len(leaves) - 1) * 56 + 22
        paths.append(f"M {spine},184 V {last - 8} Q {spine},{last} {spine + 8},{last} H {x + 40}")
    paths.append(f"M 504,84 V {bus_y}")
    paths.append(f"M {xs[0]},140 V {bus_y + 8} Q {xs[0]},{bus_y} {xs[0] + 8},{bus_y} H {xs[-1] - 8} Q {xs[-1]},{bus_y} {xs[-1]},{bus_y + 8} V 140")
    for bx in xs[1:-1]:
        paths.append(f"M {bx},{bus_y} V 140")
    d.extra_back.append("".join(f'<path d="{p}" fill="none" stroke="{MUTED}" stroke-width="1"/>' for p in paths))
    return d


def architecture_runtime():
    d = Diagram("kien-truc-trien-khai", "Kiến trúc triển khai và ranh giới tin cậy",
                "Trình duyệt đi qua reverse proxy tới FastAPI; dữ liệu nằm ở PostgreSQL, Redis và kho tệp; worker AI và worker chấm code xử lý nền, mã ứng viên chạy trong container cô lập.",
                880, 800, "Thiết kế kiến trúc · 3.2",
                legend=[{"kind": "edge", "arrow": True, "color": "link", "text": "HTTP/API, gọi ra ngoài", "w": 190},
                        {"kind": "edge", "arrow": True, "text": "luồng nội bộ", "w": 140},
                        {"kind": "security", "text": "vùng cô lập", "w": 120},
                        {"kind": "store", "text": "lưu trữ", "w": 100}], oy=32)
    W, H = 176, 44
    d.zone(216, 124, 208, 188, "Máy chủ ứng dụng")
    d.zone(8, 364, 624, 96, "Lưu trữ")
    d.zone(8, 504, 200, 224, "Môi trường chạy mã")
    d.node("B", 232, 56, W, H, "Trình duyệt", "React · Monaco", kind="input")
    d.node("EDGE", 232, 156, W, H, "Reverse proxy", "TLS · HTTPS/WSS")
    d.node("API", 232, 256, W, H, "FastAPI", "REST + WebSocket", kind="focal")
    d.node("EXT", 648, 256, W, H, "Nhà cung cấp AI", "LLM · STT · TTS", kind="external")
    d.node("DB", 24, 396, W, H, "PostgreSQL", "dữ liệu chính thức", kind="store")
    d.node("R", 232, 396, W, H, "Redis", "cache · hàng đợi", kind="store")
    d.node("F", 440, 396, W, H, "Kho tệp riêng tư", "mã hóa khi lưu", kind="store")
    d.node("SW", 24, 536, W, H, "Worker chấm code", "tạo container")
    d.node("AW", 440, 536, W, H, "Worker AI", "báo cáo · lộ trình")
    d.node("BOX", 24, 656, W, H, "Container tạm", "không mạng · non-root", kind="security")
    d.edge("B", "EDGE", [(320, 100), (320, 156)], "https · wss", lab=(0, "right"), arrow=True, color="link")
    d.edge("EDGE", "API", [(320, 200), (320, 256)], "rest · ws", lab=(0, "right"), arrow=True, color="link")
    d.edge("API", "EXT", [(408, 276), (648, 276)], "gọi ai", arrow=True, color="link")
    d.edge("API", "DB", zv((264, 300), (112, 396), 336), "sql", lab=(1, "above"), arrow=True)
    d.edge("API", "R", [(320, 300), (320, 396)], "đẩy job", lab=(0, "right", 0.7), arrow=True)
    d.edge("API", "F", zv((376, 300), (528, 396), 336), "lưu tệp", lab=(1, "above"), arrow=True)
    d.edge("R", "SW", zv((272, 440), (112, 536), 496), "job", lab=(1, "above"), arrow=True)
    d.edge("R", "AW", zv((368, 440), (504, 536), 496), "job", lab=(1, "above"), arrow=True)
    d.edge("SW", "BOX", [(112, 580), (112, 656)], "tạo container", lab=(0, "right"), arrow=True)
    d.edge("SW", "DB", [(64, 536), (64, 440)], "kết quả test", lab=(0, "right", 0.8), arrow=True)
    d.edge("AW", "DB", [(440, 568), (216, 568), (216, 424), (200, 424)], "lưu kết quả", lab=(0, "above", 0.4), arrow=True)
    d.edge("AW", "F", [(584, 536), (584, 440)], "đọc tệp", lab=(0, "right"), arrow=True)
    d.edge("AW", "EXT", [(616, 556), (736, 556), (736, 300)], "gọi ai", lab=(1, "right", 0.5), arrow=True, color="link")
    return d


def sequence_finalize():
    d = Diagram("trinh-tu-ket-thuc-phien", "Kết thúc và đánh giá phiên Technical",
                "Thứ tự thông điệp từ lúc ứng viên gửi lượt, server chốt phiên khi hết giờ, phát job chấm code và đánh giá, đến khi báo cáo sẵn sàng.",
                960, 640, "Thiết kế kiến trúc · 3.5",
                legend=[{"kind": "edge", "arrow": True, "text": "gọi", "w": 90},
                        {"kind": "edge", "arrow": True, "dashed": True, "text": "phản hồi", "w": 120},
                        {"kind": "edge", "arrow": True, "color": "accent", "text": "kết quả chính", "w": 140}], oy=24)
    from ddkit import ink, PAPER, SERIF, MUTED, e
    lanes = [("U", "Ứng viên", "input"), ("A", "API · điều phối", "focal"), ("P", "PostgreSQL", "store"),
             ("Q", "Hàng đợi", "store"), ("S", "Sandbox worker", "backend"), ("L", "Worker đánh giá", "backend")]
    X = {}
    for i, (k, name, kind) in enumerate(lanes):
        cx = 88 + i * 156
        X[k] = cx
        d.node(k, cx - 68, 40, 136, 44, name, kind=kind)
        d.extra_back.append(f'<line x1="{cx}" y1="84" x2="{cx}" y2="580" stroke="{ink(0.20)}" stroke-width="1" stroke-dasharray="3,3"/>')
    msgs = [
        ("U", "A", "gửi lượt/code", "solid", "Ứng viên gửi lượt nói hoặc bản code kèm event_id"),
        ("A", "P", "lưu trước hạn", "solid", "API lưu bản đã nhận trước deadline"),
        ("A", "U", "ack + sequence", "return", "API trả ACK và sequence đã lưu"),
        None,
        ("A", "P", "chốt snapshot", "solid", "Khóa phiên; chốt snapshot và job trong một transaction"),
        ("A", "U", "phiên đã đóng", "return", "Báo phiên đã đóng, báo cáo chờ đánh giá"),
        ("A", "Q", "phát job", "solid", "Phân phối job đã ghi bền vững"),
        ("Q", "S", "chấm code", "solid", "Chấm snapshot code đúng phiên bản bài"),
        ("S", "P", "kết quả test", "solid", "Lưu kết quả từng test và giới hạn tài nguyên"),
        ("Q", "L", "đánh giá", "solid", "Đánh giá transcript và bằng chứng đã chốt"),
        ("L", "P", "điểm + rubric", "solid", "Lưu điểm code/lập luận riêng, rubric và model"),
        ("L", "P", "kích hoạt", "solid", "Kích hoạt bản đánh giá; cập nhật năng lực và lộ trình hợp lệ"),
        ("A", "U", "report.ready", "accent", "Thông báo report.ready hoặc report.pending"),
    ]
    y = 124
    for m in msgs:
        if m is None:
            x0, x1 = X["A"] - 56, X["P"] + 56
            d.extra_back.append(f'<rect x="{x0}" y="{y - 12}" width="{x1 - x0}" height="32" rx="4" fill="{ink(0.04)}" stroke="{ink(0.22)}" stroke-width="1"/>'
                                f'<text x="{(x0 + x1) / 2}" y="{y + 8}" fill="{MUTED}" font-size="13" font-style="italic" font-family="{e(SERIF)}" text-anchor="middle">Hết giờ server hoặc kết thúc sớm</text>')
            y += 44
            continue
        a, b, text, kind, title = m
        sgn = 1 if X[b] > X[a] else -1
        pts = [(X[a] + 4 * sgn, y), (X[b] - 4 * sgn, y)]
        d.edge(a, b, pts, text, lab=(0, "above"), arrow=True, free=True, dashed=(kind == "return"),
               color="accent" if kind == "accent" else "muted", title=title)
        y += 36
    return d


def data_accounts():
    d = Diagram("du-lieu-tai-khoan-tri-thuc", "Tài khoản, mục tiêu và tri thức",
                "Các bảng tài khoản, xác thực, tệp, hồ sơ mục tiêu, ngữ cảnh CV/JD, danh mục nghề nghiệp và cây tri thức cùng khóa ngoại giữa chúng.",
                976, 620, "Thiết kế dữ liệu · 4.2.1", legend=ER_LEGEND[:3] + [{"kind": "focal", "text": "bảng trung tâm", "w": 140}], oy=56)
    W, H = 160, 44
    d.zone(12, 64, 440, 396, "Tài khoản và mục tiêu")
    d.zone(524, 64, 440, 288, "Danh mục nghề nghiệp")
    d.zone(524, 364, 440, 196, "Cây tri thức")
    d.node("AI", 24, 96, W, H, "Phương thức xác thực", "auth_identities")
    d.node("AT", 280, 96, W, H, "Token xác thực", "auth_tokens")
    d.node("U", 24, 196, W, H, "Tài khoản", "users")
    d.node("TP", 280, 196, W, H, "Hồ sơ mục tiêu", "target_profiles", kind="focal")
    d.node("SF", 24, 296, W, H, "Tệp lưu trữ", "stored_files")
    d.node("TCV", 280, 296, W, H, "Phiên bản ngữ cảnh", "target_context_versions")
    d.node("TS", 280, 396, W, H, "Kỹ năng mục tiêu", "target_skills")
    d.node("RF", 536, 96, W, H, "Nhóm nghề", "role_families")
    d.node("CR", 536, 196, W, H, "Vị trí nghề nghiệp", "career_roles")
    d.node("EL", 536, 296, W, H, "Cấp độ kinh nghiệm", "experience_levels")
    d.node("RLC", 792, 196, W, 56, "Chuẩn năng lực", "role_level_competencies")
    d.node("C", 536, 396, W, H, "Năng lực", "competencies", kind="focal")
    d.node("T", 536, 496, W, H, "Chủ đề", "topics")
    d.node("D", 792, 496, W, H, "Miền tri thức", "domains")
    d.node("PR", 792, 396, W, H, "Quan hệ tiên quyết", "competency_prerequisites")
    d.edge("U", "AI", [(104, 196), (104, 140)], None, cards=("1", "0..*"))
    d.edge("U", "AT", zh((184, 208), (280, 118), 232), None, cards=("1", "0..*"))
    d.edge("U", "TP", [(184, 228), (280, 228)], None, cards=("1", "0..*"))
    d.edge("U", "SF", [(104, 240), (104, 296)], None, cards=("1", "0..*"))
    d.edge("SF", "TCV", [(184, 318), (280, 318)], None, cards=("0..1", "0..*"))
    d.edge("TP", "TCV", [(360, 240), (360, 296)], None, cards=("1", "0..*"))
    d.edge("TCV", "TS", [(360, 340), (360, 396)], None, cards=("1", "0..*"))
    d.edge("C", "TS", [(536, 418), (440, 418)], None, cards=("0..1", "0..*"))
    d.edge("RF", "CR", [(616, 140), (616, 196)], None, cards=("1", "0..*"))
    d.edge("CR", "TP", [(536, 208), (440, 208)], None, cards=("1", "0..*"))
    d.edge("EL", "TP", zh((536, 308), (440, 228), 488), None, cards=("1", "0..*"))
    d.edge("CR", "RLC", [(696, 204), (792, 204)], None, cards=("1", "0..*"))
    d.edge("EL", "RLC", zh((696, 318), (792, 224), 728), None, cards=("1", "0..*"))
    d.edge("C", "RLC", zh((696, 404), (792, 244), 760), None, cards=("1", "0..*"))
    d.edge("C", "PR", [(696, 418), (792, 418)], None, cards=("1", "0..*"), title="Năng lực (1 — 0..*) Quan hệ tiên quyết: năng lực phụ thuộc")
    d.edge("C", "PR", [(696, 432), (792, 432)], None, cards=("1", "0..*"), title="Năng lực (1 — 0..*) Quan hệ tiên quyết: năng lực tiên quyết")
    d.edge("T", "C", [(616, 496), (616, 440)], None, cards=("1", "0..*"))
    d.edge("D", "T", [(792, 518), (696, 518)], None, cards=("1", "0..*"))
    return d


DB_LEGEND = ER_LEGEND[:3] + [{"kind": "ref", "text": "bảng ở sơ đồ khác", "w": 170},
                             {"kind": "focal", "text": "bảng trung tâm", "w": 140}]


def data_content():
    d = Diagram("du-lieu-noi-dung-thuc-thi", "Ngân hàng nội dung và thực thi code",
                "Các bảng nội dung, phiên bản, phân loại, ca kiểm thử, kiểm duyệt cùng bài trong phiên, lượt chạy mã và kết quả từng test.",
                1016, 620, "Thiết kế dữ liệu · 4.2.2", legend=DB_LEGEND, oy=56)
    W, H = 160, 44
    d.zone(268, 64, 696, 292, "Ngân hàng nội dung")
    d.zone(268, 380, 696, 176, "Thực thi code")
    d.node("COMP", 24, 96, W, H, "Năng lực", "competencies", kind="ref")
    d.node("CR", 24, 196, W, H, "Vị trí nghề nghiệp", "career_roles", kind="ref")
    d.node("EL", 24, 296, W, H, "Cấp độ kinh nghiệm", "experience_levels", kind="ref")
    d.node("SES", 24, 396, W, H, "Phiên", "sessions", kind="ref")
    d.node("CC", 280, 96, W, H, "Năng lực đánh giá", "content_competencies")
    d.node("CA", 280, 196, W, H, "Đối tượng phù hợp", "content_audiences")
    d.node("SP", 280, 396, W, H, "Bài trong phiên", "session_problems")
    d.node("CI", 536, 96, W, H, "Mục nội dung", "content_items")
    d.node("CV", 536, 196, W, H, "Phiên bản nội dung", "content_versions", kind="focal")
    d.node("EX", 536, 396, W, H, "Lượt chạy mã", "executions", kind="focal")
    d.node("ETR", 536, 496, W, H, "Kết quả từng test", "execution_test_results")
    d.node("MR", 792, 196, W, H, "Lượt kiểm duyệt", "moderation_reviews")
    d.node("TC", 792, 296, W, H, "Ca kiểm thử", "test_cases")
    d.node("USR", 792, 396, W, H, "Tài khoản", "users", kind="ref")
    d.edge("CI", "CV", [(616, 140), (616, 196)], None, cards=("1", "1..*"))
    d.edge("CV", "CC", zh((536, 204), (440, 118), 488), None, cards=("1", "0..*"))
    d.edge("COMP", "CC", [(184, 118), (280, 118)], None, cards=("1", "0..*"))
    d.edge("CV", "CA", [(536, 218), (440, 218)], None, cards=("1", "0..*"))
    d.edge("CR", "CA", [(184, 208), (280, 208)], None, cards=("1", "0..*"))
    d.edge("EL", "CA", zh((184, 318), (280, 228), 232), None, cards=("1", "0..*"))
    d.edge("CV", "TC", [(696, 232), (744, 232), (744, 318), (792, 318)], None, cards=("1", "0..*"))
    d.edge("CV", "MR", [(696, 208), (792, 208)], None, cards=("1", "0..*"))
    d.edge("USR", "MR", [(952, 418), (984, 418), (984, 218), (952, 218)], None, cards=("0..1", "0..*"),
           title="Tài khoản quản trị (0..1 — 0..*) Lượt kiểm duyệt")
    d.edge("SES", "SP", [(184, 418), (280, 418)], None, cards=("1", "0..*"))
    d.edge("CV", "SP", [(536, 232), (500, 232), (500, 408), (440, 408)], None, cards=("1", "0..*"))
    d.edge("USR", "EX", [(792, 418), (696, 418)], None, cards=("1", "0..*"))
    d.edge("SP", "EX", [(440, 428), (536, 428)], None, cards=("0..1", "0..*"))
    d.edge("CV", "EX", [(616, 240), (616, 396)], None, cards=("1", "0..*"))
    d.edge("EX", "ETR", [(616, 440), (616, 496)], None, cards=("1", "0..*"))
    d.edge("TC", "ETR", [(792, 330), (760, 330), (760, 508), (696, 508)], None, cards=("1", "0..*"))
    return d


def data_sessions():
    d = Diagram("du-lieu-phien-danh-gia", "Phiên, bằng chứng và đánh giá",
                "Các bảng phiên, lượt hội thoại, bằng chứng đã chốt, bản đánh giá, rubric, điểm competency, liên kết bằng chứng và yêu cầu đánh giá lại.",
                1168, 720, "Thiết kế dữ liệu · 4.2.3", legend=DB_LEGEND, oy=32)
    W, H = 160, 44
    d.zone(252, 176, 184, 380, "Phiên")
    d.zone(492, 72, 424, 384, "Đánh giá")
    d.node("TP", 24, 196, W, H, "Hồ sơ mục tiêu", "target_profiles", kind="ref")
    d.node("TCV", 24, 296, W, H, "Phiên bản ngữ cảnh", "target_context_versions", kind="ref")
    d.node("CV", 24, 396, W, H, "Phiên bản nội dung", "content_versions", kind="ref")
    d.node("SP", 24, 496, W, H, "Bài trong phiên", "session_problems", kind="ref")
    d.node("EX", 24, 596, W, H, "Lượt chạy mã", "executions", kind="ref")
    d.node("U", 264, 96, W, H, "Tài khoản", "users", kind="ref")
    d.node("SES", 264, 196, W, H, "Phiên", "sessions", kind="focal")
    d.node("CT", 264, 396, W, H, "Lượt hội thoại", "conversation_turns")
    d.node("EA", 264, 496, W, H, "Bằng chứng", "evidence_artifacts", kind="focal")
    d.node("RV", 504, 96, W, H, "Phiên bản rubric", "rubric_versions")
    d.node("AS", 504, 196, W, H, "Bản đánh giá", "assessments")
    d.node("RR", 744, 96, W, H, "Yêu cầu đánh giá lại", "reevaluation_requests")
    d.node("SC", 744, 196, W, H, "Điểm competency", "assessment_scores")
    d.node("SCE", 744, 396, W, H, "Bằng chứng của điểm", "assessment_score_evidence")
    d.node("COMP", 984, 196, W, H, "Năng lực", "competencies", kind="ref")
    d.edge("U", "SES", [(344, 140), (344, 196)], None, cards=("1", "0..*"))
    d.edge("TP", "SES", [(184, 212), (264, 212)], None, cards=("1", "0..*"))
    d.edge("TCV", "SES", zh((184, 318), (264, 228), 224), None, cards=("1", "0..*"))
    d.edge("SES", "CT", [(344, 240), (344, 396)], None, cards=("1", "0..*"))
    d.edge("CV", "CT", [(184, 418), (264, 418)], None, cards=("0..1", "0..*"),
           title="Phiên bản nội dung (0..1 — 0..*) Lượt hội thoại: câu hỏi chính thức")
    d.edge("SES", "EA", [(424, 232), (464, 232), (464, 508), (424, 508)], None, cards=("1", "0..*"))
    d.edge("CT", "EA", [(344, 440), (344, 496)], None, cards=("0..1", "0..*"))
    d.edge("SP", "EA", [(184, 518), (264, 518)], None, cards=("0..1", "0..*"))
    d.edge("EX", "EA", zh((184, 618), (264, 532), 224), None, cards=("0..1", "0..*"))
    d.edge("SES", "AS", [(424, 212), (504, 212)], None, cards=("1", "0..*"))
    d.edge("CT", "AS", [(424, 410), (544, 410), (544, 240)], None, cards=("0..1", "0..*"))
    d.edge("RV", "AS", [(584, 140), (584, 196)], None, cards=("1", "0..*"))
    d.edge("AS", "SC", [(664, 224), (744, 224)], None, cards=("1", "0..*"))
    d.edge("AS", "RR", [(664, 204), (704, 204), (704, 118), (744, 118)], None, cards=("0..1", "0..*"),
           title="Bản đánh giá (0..1 — 0..*) Yêu cầu đánh giá lại: kết quả đề xuất")
    d.edge("SC", "RR", [(824, 196), (824, 140)], None, cards=("1", "0..*"))
    d.edge("U", "RR", [(344, 96), (344, 56), (864, 56), (864, 96)], None, cards=("1", "0..*"))
    d.edge("COMP", "SC", [(984, 218), (904, 218)], None, cards=("1", "0..*"))
    d.edge("SC", "SCE", [(824, 240), (824, 396)], None, cards=("1", "0..*"))
    d.edge("EA", "SCE", [(424, 528), (840, 528), (840, 440)], None, cards=("1", "0..*"))
    return d


def data_mastery():
    d = Diagram("du-lieu-nang-luc-lo-trinh", "Hồ sơ năng lực, lộ trình và tác vụ",
                "Các bảng mức thành thạo theo competency và nguồn điểm, phiên bản lộ trình, mục lộ trình và bằng chứng, cùng tác vụ nền và nhật ký thao tác.",
                816, 528, "Thiết kế dữ liệu · 4.2.4", legend=DB_LEGEND, oy=56)
    W, H = 160, 44
    d.zone(308, 72, 440, 84, "Hồ sơ năng lực")
    d.zone(308, 272, 440, 184, "Lộ trình")
    d.node("AJ", 64, 96, W, H, "Tác vụ nền", "async_jobs")
    d.node("U", 64, 196, W, H, "Tài khoản", "users", kind="ref")
    d.node("AE", 64, 296, W, H, "Nhật ký thao tác", "audit_events")
    d.node("TP", 64, 396, W, H, "Hồ sơ mục tiêu", "target_profiles", kind="ref")
    d.node("UC", 320, 96, W, H, "Mức thành thạo", "user_competencies", kind="focal")
    d.node("COMP", 320, 196, W, H, "Năng lực", "competencies", kind="ref")
    d.node("RI", 320, 296, W, H, "Mục lộ trình", "roadmap_items", kind="focal")
    d.node("RV", 320, 396, W, H, "Phiên bản lộ trình", "roadmap_versions")
    d.node("UCS", 576, 96, W, H, "Nguồn mức thành thạo", "user_competency_sources")
    d.node("SC", 576, 196, W, H, "Điểm competency", "assessment_scores", kind="ref")
    d.node("RIE", 576, 296, W, H, "Bằng chứng của mục", "roadmap_item_evidence")
    d.node("CV", 576, 396, W, H, "Phiên bản nội dung", "content_versions", kind="ref")
    d.edge("U", "AJ", [(144, 196), (144, 140)], None, cards=("0..1", "0..*"))
    d.edge("U", "AE", [(144, 240), (144, 296)], None, cards=("0..1", "0..*"))
    d.edge("U", "UC", zh((224, 208), (320, 118), 272), None, cards=("1", "0..*"))
    d.edge("COMP", "UC", [(400, 196), (400, 140)], None, cards=("1", "0..*"))
    d.edge("UC", "UCS", [(480, 118), (576, 118)], None, cards=("1", "0..*"))
    d.edge("SC", "UCS", [(656, 196), (656, 140)], None, cards=("1", "0..*"))
    d.edge("COMP", "RI", [(400, 240), (400, 296)], None, cards=("0..1", "0..*"))
    d.edge("SC", "RIE", [(656, 240), (656, 296)], None, cards=("1", "0..*"))
    d.edge("RI", "RIE", [(480, 308), (576, 308)], None, cards=("1", "0..*"))
    d.edge("CV", "RI", [(576, 408), (528, 408), (528, 328), (480, 328)], None, cards=("0..1", "0..*"))
    d.edge("RV", "RI", [(400, 396), (400, 340)], None, cards=("1", "0..*"))
    d.edge("TP", "RV", [(224, 418), (320, 418)], None, cards=("1", "0..*"))
    return d


def flow_navigation():
    d = Diagram("dieu-huong-man-hinh", "Điều hướng và hành trình chính",
                "Ứng viên đi từ trang giới thiệu, đăng nhập và hồ sơ mục tiêu tới trang tổng quan; từ đó vào luyện kiến thức, bài tập hoặc phỏng vấn; kết quả dẫn tới báo cáo và lộ trình, lộ trình đưa ngược về các hoạt động luyện tập. Quản trị viên có ba màn hình riêng.",
                1104, 1048, "Thiết kế giao diện · 5.3",
                legend=[{"kind": "edge", "arrow": True, "text": "chuyển màn hình", "w": 150},
                        {"kind": "edge", "arrow": True, "dashed": True, "text": "quay lại, gợi ý tiếp", "w": 170},
                        {"kind": "focal", "text": "màn hình trung tâm", "w": 160}], oy=40)
    W, H = 160, 48
    d.zone(12, 56, 184, 268, "Khởi đầu")
    d.zone(236, 244, 408, 224, "Luyện tập")
    d.zone(236, 536, 856, 292, "Phỏng vấn và kết quả")
    d.zone(12, 840, 856, 132, "Quản trị")
    d.node("LAND", 24, 72, W, H, "Trang giới thiệu", "/")
    d.node("LOGIN", 24, 168, W, H, "Đăng nhập", "/login")
    d.node("PROF", 24, 264, W, H, "Hồ sơ mục tiêu", "/profile")
    d.node("DASH", 24, 408, W, H, "Tổng quan", "/dashboard", kind="focal")
    d.node("KNOW", 248, 264, W, H, "Kho tri thức", "/knowledge")
    d.node("VOICE", 472, 264, W, H, "Luyện kiến thức", "/practice/voice")
    d.node("PROB", 248, 408, W, H, "Ngân hàng bài tập", "/problems")
    d.node("EDIT", 472, 408, W, H, "Coding workbench", "/problems/:id")
    d.node("ROAD", 696, 336, W, H, "Lộ trình học", "/roadmap", kind="focal")
    d.node("SETUP", 248, 552, W, H, "Cấu hình phỏng vấn", "/interview/setup")
    d.node("HR", 472, 552, W, H, "Phòng HR", "/interview/hr")
    d.node("TECH", 472, 696, W, H, "Phòng Technical", "/interview/technical")
    d.node("END", 696, 624, W, H, "Kết thúc, snapshot", "/interview/ended")
    d.node("PRAC", 696, 768, W, H, "Luyện tiếp", "ngữ cảnh mới")
    d.node("REP", 920, 624, W, H, "Báo cáo", "/reports/:id")
    d.node("REV", 920, 768, W, H, "Đánh giá lại", "yêu cầu kèm lý do")
    d.node("ADMIN", 24, 864, W, H, "Quản trị viên", "vai trò admin", kind="input")
    d.node("TAX", 248, 864, W, H, "Quản lý tri thức", "/admin/taxonomy")
    d.node("MOD", 472, 864, W, H, "Kiểm duyệt nội dung", "/admin/moderation")
    d.node("RADM", 696, 864, W, H, "Xem xét yêu cầu", "chế độ trên báo cáo")
    A = dict(arrow=True)
    B = dict(arrow=True, dashed=True)
    d.edge("LAND", "LOGIN", [(104, 120), (104, 168)], **A)
    d.edge("LOGIN", "PROF", [(104, 216), (104, 264)], **A)
    d.edge("PROF", "DASH", [(104, 312), (104, 408)], **A)
    d.edge("DASH", "KNOW", [(184, 416), (216, 416), (216, 288), (248, 288)], **A)
    d.edge("DASH", "PROB", [(184, 432), (248, 432)], **A)
    d.edge("DASH", "SETUP", [(104, 456), (104, 576), (248, 576)], **A)
    d.edge("KNOW", "VOICE", [(408, 288), (472, 288)], **A)
    d.edge("PROB", "EDIT", [(408, 432), (472, 432)], **A)
    d.edge("VOICE", "ROAD", [(632, 288), (776, 288), (776, 336)], **A)
    d.edge("EDIT", "ROAD", [(632, 432), (776, 432), (776, 384)], **A)
    d.edge("ROAD", "KNOW", [(816, 336), (816, 232), (328, 232), (328, 264)], **B)
    d.edge("ROAD", "PROB", [(816, 384), (816, 488), (328, 488), (328, 456)], **B)
    d.edge("ROAD", "SETUP", [(840, 384), (840, 520), (392, 520), (392, 552)], **B)
    d.edge("SETUP", "HR", [(408, 576), (472, 576)], **A)
    d.edge("SETUP", "TECH", [(328, 600), (328, 720), (472, 720)], **A)
    d.edge("HR", "END", [(632, 576), (776, 576), (776, 624)], **A)
    d.edge("TECH", "END", [(632, 720), (776, 720), (776, 672)], **A)
    d.edge("END", "REP", [(856, 648), (920, 648)], **A)
    d.edge("END", "PRAC", [(816, 672), (816, 768)], **A)
    d.edge("REP", "REV", [(980, 672), (980, 768)], **A)
    d.edge("REV", "REP", [(1020, 768), (1020, 672)], **B)
    d.edge("REP", "ROAD", [(1000, 624), (1000, 360), (856, 360)], **A)
    d.edge("ADMIN", "TAX", [(184, 888), (248, 888)], **A)
    d.edge("ADMIN", "MOD", [(120, 912), (120, 944), (552, 944), (552, 912)], **A)
    d.edge("ADMIN", "RADM", [(88, 912), (88, 956), (792, 956), (792, 912)], **A)
    return d


ALL = [eer_goal_knowledge, eer_activity_evidence, eer_assessment, state_session, tree_system,
       architecture_runtime, sequence_finalize, data_accounts, data_content, data_sessions,
       data_mastery, flow_navigation]
