#!/usr/bin/env python3
"""
Script tạo file PowerPoint (.pptx) GIỮ NGUYÊN NỘI DUNG GỐC của nhóm CSC.NHT - EGDELAB
và CHÈN THÊM 4 SLIDE MỚI để đáp ứng đầy đủ các câu hỏi trong Slide mẫu của BTC.

Cách chạy trên macOS:
    source .venv_pptx/bin/activate && python3 generate_slides.py
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

BG_LIGHT = RGBColor(246, 249, 252)
DARK_NAVY = RGBColor(15, 35, 66)
PRIMARY_TEAL = RGBColor(16, 138, 114)
ACCENT_BLUE = RGBColor(28, 100, 242)
ACCENT_AMBER = RGBColor(217, 119, 6)
TEXT_DARK = RGBColor(30, 41, 59)
TEXT_MUTED = RGBColor(100, 116, 139)
WHITE = RGBColor(255, 255, 255)
CARD_BG = RGBColor(255, 255, 255)
CARD_BORDER = RGBColor(203, 213, 225)
SOFT_TEAL_BG = RGBColor(230, 247, 242)
SOFT_BLUE_BG = RGBColor(235, 243, 255)

FONT_MAIN = "Arial"


def set_slide_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, section_tag, title_text, slide_num, total_slides, is_new=False):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.15))
    bar.fill.solid()
    bar.fill.fore_color.rgb = DARK_NAVY
    bar.line.fill.background()

    tb_tag = slide.shapes.add_textbox(Inches(0.6), Inches(0.14), Inches(10.5), Inches(0.32))
    tf_tag = tb_tag.text_frame
    tf_tag.word_wrap = True
    p_tag = tf_tag.paragraphs[0]
    p_tag.text = section_tag.upper()
    p_tag.font.name = FONT_MAIN
    p_tag.font.size = Pt(12)
    p_tag.font.bold = True
    p_tag.font.color.rgb = RGBColor(253, 224, 71) if is_new else RGBColor(110, 231, 183)

    tb_title = slide.shapes.add_textbox(Inches(0.6), Inches(0.42), Inches(11.8), Inches(0.6))
    tf_title = tb_title.text_frame
    tf_title.word_wrap = True
    p_title = tf_title.paragraphs[0]
    p_title.text = title_text
    p_title.font.name = FONT_MAIN
    p_title.font.size = Pt(22)
    p_title.font.bold = True
    p_title.font.color.rgb = WHITE

    tb_foot = slide.shapes.add_textbox(Inches(0.6), Inches(7.1), Inches(9.5), Inches(0.3))
    p_foot = tb_foot.text_frame.paragraphs[0]
    p_foot.text = "HS3.57  |  CSC.NHT - EGDELAB  |  THPT Nguyễn Hữu Tiến"
    p_foot.font.name = FONT_MAIN
    p_foot.font.size = Pt(10)
    p_foot.font.color.rgb = TEXT_MUTED

    tb_num = slide.shapes.add_textbox(Inches(12.0), Inches(7.1), Inches(0.8), Inches(0.3))
    p_num = tb_num.text_frame.paragraphs[0]
    p_num.alignment = PP_ALIGN.RIGHT
    p_num.text = f"{slide_num}/{total_slides}"
    p_num.font.name = FONT_MAIN
    p_num.font.size = Pt(10)
    p_num.font.bold = True
    p_num.font.color.rgb = TEXT_MUTED


def add_card(slide, left, top, width, height, title, bullets, bg_color=CARD_BG, accent_color=PRIMARY_TEAL, title_size=16, body_size=13.5):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_color
    shape.line.color.rgb = CARD_BORDER
    shape.line.width = Pt(1)

    stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(0.08))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = accent_color
    stripe.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.22), Inches(top + 0.18), Inches(width - 0.44), Inches(height - 0.3))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = FONT_MAIN
    p0.font.size = Pt(title_size)
    p0.font.bold = True
    p0.font.color.rgb = DARK_NAVY
    p0.space_after = Pt(8)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"• {b}" if not b.startswith("−") and not b.startswith("  ") else b
        p.font.name = FONT_MAIN
        p.font.size = Pt(body_size)
        p.font.color.rgb = TEXT_DARK
        p.space_after = Pt(5)


def add_kpi_card(slide, left, top, width, height, big_value, label, sublabel, accent_color=PRIMARY_TEAL):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.06
    shape.fill.solid()
    shape.fill.fore_color.rgb = WHITE
    shape.line.color.rgb = accent_color
    shape.line.width = Pt(2)

    tb = slide.shapes.add_textbox(Inches(left + 0.15), Inches(top + 0.18), Inches(width - 0.3), Inches(height - 0.28))
    tf = tb.text_frame
    tf.word_wrap = True

    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.text = big_value
    p1.font.name = FONT_MAIN
    p1.font.size = Pt(32)
    p1.font.bold = True
    p1.font.color.rgb = accent_color
    p1.space_after = Pt(4)

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.text = label
    p2.font.name = FONT_MAIN
    p2.font.size = Pt(14)
    p2.font.bold = True
    p2.font.color.rgb = DARK_NAVY
    p2.space_after = Pt(3)

    p3 = tf.add_paragraph()
    p3.alignment = PP_ALIGN.CENTER
    p3.text = sublabel
    p3.font.name = FONT_MAIN
    p3.font.size = Pt(11.5)
    p3.font.color.rgb = TEXT_MUTED


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def build_presentation(output_path="EcoZone_AI_Presentation.pptx"):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    TOTAL = 14  # 10 slide gốc của nhóm + 4 slide mới bổ sung theo mẫu BTC

    # =========================================================
    # SLIDE 1 (GỐC): BÌA & THÔNG TIN NHÓM DỰ THI
    # =========================================================
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, DARK_NAVY)

    tb1 = s1.shapes.add_textbox(Inches(0.8), Inches(0.55), Inches(11.7), Inches(1.5))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    p1 = tf1.paragraphs[0]
    p1.text = "THAM GIA CUỘC THI THIẾT KẾ VI MẠCH CHO ĐÔ THỊ THÔNG MINH – LẦN 3 NĂM 2026\nBẢNG HỌC SINH"
    p1.font.name = FONT_MAIN
    p1.font.size = Pt(16)
    p1.font.bold = True
    p1.font.color.rgb = RGBColor(110, 231, 183)
    p1.space_after = Pt(10)

    p2 = tf1.add_paragraph()
    p2.text = "SẢN PHẨM/GIẢI PHÁP ECO-ZONE: Hệ thống quản lý năng lượng thông minh tích hợp AI"
    p2.font.name = FONT_MAIN
    p2.font.size = Pt(24)
    p2.font.bold = True
    p2.font.color.rgb = WHITE

    # Bảng thành viên giữ nguyên từ slide gốc
    rows, cols = 6, 4
    table_shape = s1.shapes.add_table(rows, cols, Inches(0.8), Inches(3.25), Inches(11.7), Inches(3.5))
    table = table_shape.table
    table.columns[0].width = Inches(0.8)
    table.columns[1].width = Inches(3.6)
    table.columns[2].width = Inches(4.3)
    table.columns[3].width = Inches(3.0)

    headers = ["TT", "Họ và tên", "Lớp / Trường", "Vai trò"]
    members = [
        ["1", "Mai Tấn Phát", "12A03 – THPT Nguyễn Hữu Tiến", "Nhóm trưởng"],
        ["2", "Trần Minh Triết", "12A03 – THPT Nguyễn Hữu Tiến", "Thành viên"],
        ["3", "Nguyễn Anh Minh", "12A06 – THPT Nguyễn Hữu Tiến", "Thành viên"],
        ["4", "Đào Quang Nhật", "10C10 – THPT Nguyễn Hữu Tiến", "Thành viên"],
        ["5", "Dương Lý Thùy Tiên", "11B02 – THPT Nguyễn Hữu Tiến", "Thành viên"],
    ]
    for c, h in enumerate(headers):
        cell = table.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = PRIMARY_TEAL
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.name = FONT_MAIN
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = WHITE

    for r_idx, row_data in enumerate(members, start=1):
        for c_idx, val in enumerate(row_data):
            cell = table.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(23, 50, 92) if r_idx % 2 == 1 else RGBColor(30, 60, 108)
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_MAIN
            p.font.size = Pt(12.5)
            p.font.color.rgb = WHITE

    tb_meta = s1.shapes.add_textbox(Inches(0.8), Inches(2.0), Inches(11.7), Inches(1.1))
    tf_meta = tb_meta.text_frame
    tf_meta.word_wrap = True
    pm = tf_meta.paragraphs[0]
    pm.text = (
        "Mã số: HS3.57   |   Tên tác giả/nhóm: CSC.NHT - EGDELAB\n"
        "Đơn vị đăng ký: Trường THPT Nguyễn Hữu Tiến   |   Tỉnh/Thành phố: Thành phố Hồ Chí Minh\n"
        "Giáo viên hướng dẫn: Huỳnh Lê Nghi, Lê Đức Tuấn Hưng"
    )
    pm.font.name = FONT_MAIN
    pm.font.size = Pt(14)
    pm.font.color.rgb = RGBColor(226, 232, 240)

    # =========================================================
    # SLIDE 2 (GỐC): 1. LÝ DO CHỌN ĐỀ TÀI
    # =========================================================
    s2 = prs.slides.add_slide(blank)
    set_slide_bg(s2, BG_LIGHT)
    add_header(s2, "Slide gốc của nhóm • Mục 1", "1. LÝ DO CHỌN ĐỀ TÀI", 2, TOTAL)

    add_card(
        s2, 0.6, 1.45, 5.9, 5.3,
        "VẤN ĐỀ THỰC TIỄN",
        [
            "Lãng phí năng lượng",
            "Cảm biến chuyển động kém hiệu quả",
            "Hẹn giờ lãng phí",
            "Chiếu sáng dư thừa",
        ],
        bg_color=WHITE, accent_color=ACCENT_AMBER, body_size=15
    )
    add_card(
        s2, 6.8, 1.45, 5.9, 5.3,
        "KẾT QUẢ MONG MUỐN",
        [
            "Tiết kiệm năng lượng: Giảm từ 40% đến 60% lượng điện tiêu thụ tại các tòa nhà/trường học.",
            "Tối ưu trải nghiệm sống: Tạo môi trường học tập và làm việc tiện nghi, tự động hóa.",
            "Bảo vệ môi trường: Góp phần giảm lượng phát thải carbon, hướng tới mô hình trường học xanh và đô thị thông minh bền vững.",
        ],
        bg_color=SOFT_TEAL_BG, accent_color=PRIMARY_TEAL, body_size=14
    )

    # =========================================================
    # SLIDE 3 (GỐC): 2. MÔ TẢ SẢN PHẨM/GIẢI PHÁP (Nguồn gốc ý tưởng)
    # =========================================================
    s3 = prs.slides.add_slide(blank)
    set_slide_bg(s3, BG_LIGHT)
    add_header(s3, "Slide gốc của nhóm • Mục 2", "2. MÔ TẢ SẢN PHẨM/GIẢI PHÁP (NGUỒN GỐC Ý TƯỞNG)", 3, TOTAL)

    add_card(
        s3, 0.6, 1.5, 12.1, 5.2,
        "NGUỒN GỐC Ý TƯỞNG",
        [
            "Ý tưởng xuất phát từ quan sát thực tế tại hội trường và khu tự học trường THPT Nguyễn Hữu Tiến, nơi hệ thống đèn và quạt thường xuyên bật toàn bộ phòng dù học sinh chỉ ngồi tập trung ở một vài dãy bàn.",
            "Đồng thời đến từ thực tế tình trạng các gia đình có người lớn tuổi thường bật đèn quạt thường xuyên gây lãng phí tiền điện.",
        ],
        bg_color=WHITE, accent_color=ACCENT_BLUE, body_size=16
    )

    # =========================================================
    # SLIDE 4 (GỐC): 2. MÔ TẢ SẢN PHẨM/GIẢI PHÁP (Mục đích & Công nghệ cốt lõi)
    # =========================================================
    s4 = prs.slides.add_slide(blank)
    set_slide_bg(s4, BG_LIGHT)
    add_header(s4, "Slide gốc của nhóm • Mục 2", "2. MÔ TẢ SẢN PHẨM/GIẢI PHÁP (CÁCH THỨC HOẠT ĐỘNG)", 4, TOTAL)

    add_card(
        s4, 0.6, 1.4, 12.1, 1.35,
        "MỤC ĐÍCH",
        ["Tự động hóa việc điều khiển thiết bị điện theo vị trí người dùng thực tế và cung cấp giao diện giám sát năng lượng thời gian thực cho quản lý tòa nhà."],
        bg_color=SOFT_BLUE_BG, accent_color=ACCENT_BLUE, body_size=13.5
    )
    add_card(
        s4, 0.6, 2.95, 3.85, 3.85,
        "ĐẦU VÀO",
        ["Cụm camera gửi hình ảnh về bộ xử lý trung tâm; Cảm biến DHT11 đo trực tiếp nhiệt độ và độ ẩm."],
        bg_color=WHITE, accent_color=PRIMARY_TEAL, body_size=14
    )
    add_card(
        s4, 4.72, 2.95, 3.85, 3.85,
        "BỘ PHẬN TRUNG TÂM",
        ["Mạch Raspberry Pi tiếp nhận hình ảnh → áp dụng thuật toán → định vị tọa độ và tính toán số người → tính toán mức độ quay cho quạt và gửi dữ liệu để truyền lên trang quản lý."],
        bg_color=WHITE, accent_color=ACCENT_BLUE, body_size=13.5
    )
    add_card(
        s4, 8.85, 2.95, 3.85, 3.85,
        "ĐẦU RA",
        ["Mạch xuất tín hiệu chỉ bật các cụm đèn; xuất xung PWM điều khiển quạt; trang Dashboard hiển thị số nhiệt độ, tốc độ quạt để giám sát."],
        bg_color=SOFT_TEAL_BG, accent_color=PRIMARY_TEAL, body_size=14
    )

    # =========================================================
    # SLIDE 5 (GỐC): 2. MÔ TẢ SẢN PHẨM/GIẢI PHÁP (Các khối)
    # =========================================================
    s5 = prs.slides.add_slide(blank)
    set_slide_bg(s5, BG_LIGHT)
    add_header(s5, "Slide gốc của nhóm • Mục 2", "2. MÔ TẢ SẢN PHẨM/GIẢI PHÁP (CÁC KHỐI CHỨC NĂNG)", 5, TOTAL)

    add_card(
        s5, 0.6, 1.4, 5.95, 2.6,
        "KHỐI THU THẬP & XỬ LÝ TRUNG TÂM",
        [
            "Khối thu thập dữ liệu: KIT Camera AI Version 2 liên tục thu thập hình ảnh; Cảm biến DHT11 thu thập thông số nhiệt độ và độ ẩm trong phòng.",
            "Khối xử lý trung tâm: Raspberry Pi 4 nhận dữ liệu hình ảnh, chạy thuật toán AI xác định vị trí người dùng, đưa ra quyết định và vận hành trang quản lý nội bộ.",
        ],
        bg_color=WHITE, accent_color=ACCENT_BLUE, body_size=12.5
    )
    add_card(
        s5, 6.75, 1.4, 5.95, 2.6,
        "KHỐI ĐIỀU KHIỂN",
        [
            "6 cụm đèn LED.",
            "Mạch điều khiển L298N: Nhận tín hiệu để thay đổi tốc độ quạt quay theo nhu cầu thực tế.",
        ],
        bg_color=WHITE, accent_color=PRIMARY_TEAL, body_size=13.5
    )
    add_card(
        s5, 0.6, 4.2, 5.95, 2.6,
        "KHỐI HIỂN THỊ",
        ["Trang Web Dashboard: Màn hình giám sát dữ liệu thời gian thực, hiển thị sơ đồ 6 vùng, cùng các con số nhiệt độ và tốc độ quạt."],
        bg_color=SOFT_BLUE_BG, accent_color=ACCENT_BLUE, body_size=13.5
    )
    add_card(
        s5, 6.75, 4.2, 5.95, 2.6,
        "KHỐI NGUỒN",
        ["Nguồn tổ ong (5V - 10A): Cung cấp năng lượng cho toàn bộ thiết bị."],
        bg_color=SOFT_TEAL_BG, accent_color=PRIMARY_TEAL, body_size=14
    )

    # =========================================================
    # SLIDE 6 (SLIDE MỚI 1 - BỔ SUNG MỤC 2 BTC):
    # PHẦN NHÓM TỰ THỰC HIỆN & KHẢ NĂNG VẬN HÀNH THỰC TẾ
    # =========================================================
    s6 = prs.slides.add_slide(blank)
    set_slide_bg(s6, BG_LIGHT)
    add_header(s6, "SLIDE MỚI BỔ SUNG • Đáp ứng yêu cầu Mục 2 BTC", "PHẦN NHÓM TỰ THỰC HIỆN & KHẢ NĂNG VẬN HÀNH THỰC TẾ", 6, TOTAL, is_new=True)

    add_kpi_card(s6, 0.6, 1.4, 3.85, 1.95, "< 20 ms", "Độ trễ Web Dashboard", "Truyền dữ liệu thời gian thực qua SSE", ACCENT_BLUE)
    add_kpi_card(s6, 4.72, 1.4, 3.85, 1.95, "6 Vùng", "Đóng/ngắt độc lập", "Chính xác kể cả khi người ngồi yên", PRIMARY_TEAL)
    add_kpi_card(s6, 8.85, 1.4, 3.85, 1.95, "40–60%", "Tiết kiệm điện năng", "Giảm công suất đèn & quạt dư thừa", ACCENT_AMBER)

    add_card(
        s6, 0.6, 3.55, 5.9, 3.3,
        "PHẦN NHÓM TỰ THIẾT KẾ & THỬ NGHIỆM",
        [
            "Cấu hình thành công ESP32-S3 phát video trực tuyến qua mạng IP nội bộ độ trễ thấp, khung hình ổn định.",
            "Xuất tín hiệu GPIO đóng/ngắt 6 cụm đèn LED và băm xung PWM điều tốc quạt qua L298N.",
            "Lập trình hoàn chỉnh hệ thống xử lý ảnh, AI cục bộ và Web Dashboard bằng Python.",
        ],
        bg_color=WHITE, accent_color=ACCENT_BLUE, body_size=12.5
    )
    add_card(
        s6, 6.8, 3.55, 5.9, 3.3,
        "ĐỘ ỔN ĐỊNH KHI VẬN HÀNH THỰC TẾ",
        [
            "Không nhấp nháy đèn: Cài đặt giữ trễ 3 giây (Hold-time) trước khi tắt khi người rời đi.",
            "Chống nhiễu điện: Tách riêng dây nguồn vi xử lý và tải đèn/quạt, nối chung đường âm (GND).",
            "Tự phục hồi: Tự kết nối lại khi camera mất WiFi hoặc cảm biến DHT11 đọc hụt.",
        ],
        bg_color=SOFT_TEAL_BG, accent_color=PRIMARY_TEAL, body_size=12.5
    )
    add_notes(s6, "[SLIDE MỚI BỔ SUNG CHO MỤC 2 BTC] Nhấn mạnh các phần nhóm đã tự cấu hình, lập trình, thử nghiệm thành công và độ ổn định khi chạy thực tế.")

    # =========================================================
    # SLIDE 7 (GỐC): 3. DANH MỤC THIẾT BỊ, VẬT LIỆU, CÔNG NGHỆ (1-7)
    # =========================================================
    s7 = prs.slides.add_slide(blank)
    set_slide_bg(s7, BG_LIGHT)
    add_header(s7, "Slide gốc của nhóm • Mục 3", "3. DANH MỤC THIẾT BỊ, VẬT LIỆU, CÔNG NGHỆ SỬ DỤNG (1/2)", 7, TOTAL)

    t1_shape = s7.shapes.add_table(8, 3, Inches(0.6), Inches(1.4), Inches(12.1), Inches(5.4))
    t1 = t1_shape.table
    t1.columns[0].width = Inches(0.8)
    t1.columns[1].width = Inches(4.3)
    t1.columns[2].width = Inches(7.0)
    t1_data = [
        ["TT", "Tên thiết bị, vật liệu hoặc phần mềm", "Chức năng sử dụng"],
        ["1", "Raspberry Pi 4", "Nhận diện vị trí người, nắn hình ảnh, xử lý logic điều khiển và vận hành máy chủ"],
        ["2", "KIT Camera AI Version 2", "Thu thập luồng hình ảnh toàn cảnh về bộ xử lý trung tâm"],
        ["3", "Cảm biến nhiệt độ và độ ẩm DHT11", "Thu thập dữ liệu nhiệt độ và độ ẩm thực tế"],
        ["4", "6 cụm đèn LED", "Mô phỏng hệ thống chiếu sáng phân vùng độc lập"],
        ["5", "Motor quạt DC (5V)", "Mô phỏng hệ thống làm mát"],
        ["6", "Mạch điều khiển L298N", "Nhận tín hiệu điều chế xung từ Raspberry Pi để thay đổi tốc độ quạt"],
        ["7", "Bộ nguồn tổ ong (5V - 10A)", "Cung cấp năng lượng cho hệ thống"],
    ]
    for r, row in enumerate(t1_data):
        for c, val in enumerate(row):
            cell = t1.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = PRIMARY_TEAL if r == 0 else (WHITE if r % 2 == 1 else SOFT_BLUE_BG)
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_MAIN
            p.font.size = Pt(13 if r == 0 else 12)
            p.font.bold = (r == 0)
            p.font.color.rgb = WHITE if r == 0 else TEXT_DARK

    # =========================================================
    # SLIDE 8 (GỐC): 3. DANH MỤC THIẾT BỊ, VẬT LIỆU, CÔNG NGHỆ (8-12)
    # =========================================================
    s8 = prs.slides.add_slide(blank)
    set_slide_bg(s8, BG_LIGHT)
    add_header(s8, "Slide gốc của nhóm • Mục 3", "3. DANH MỤC THIẾT BỊ, VẬT LIỆU, CÔNG NGHỆ SỬ DỤNG (2/2)", 8, TOTAL)

    t2_shape = s8.shapes.add_table(6, 3, Inches(0.6), Inches(1.45), Inches(12.1), Inches(5.1))
    t2 = t2_shape.table
    t2.columns[0].width = Inches(0.8)
    t2.columns[1].width = Inches(4.5)
    t2.columns[2].width = Inches(6.8)
    t2_data = [
        ["TT", "Tên thiết bị, vật liệu hoặc phần mềm", "Chức năng sử dụng"],
        ["8", "Linh kiện bảo vệ (Diode 1N4007 & Tụ hóa 1000uF)", "Triệt tiêu dòng điện cảm ứng ngược, lọc nhiễu, bù áp, giúp bảo vệ mạch"],
        ["9", "Vật liệu thi công mô hình (Tấm Fomex 5mm, mô hình người nhựa, dây nối, bo mạch cắm)", "Dùng để dựng sa bàn mô phỏng"],
        ["10", "Khung ứng dụng Web Flask (Python) và Giao thức Server-Sent Events (SSE)", "Xây dựng máy chủ cục bộ và truyền dữ liệu"],
        ["11", "Mô hình Trí tuệ nhân tạo YOLOv8", "Thuật toán AI giúp phát hiện người và xác định vị trí người trong phòng."],
        ["12", "Thuật toán Biến đổi phối cảnh", "Nắn bức ảnh góc nghiêng thu được từ camera trần nhà thành sơ đồ mặt phẳng 2D để chia tọa độ 6 ô chính"],
    ]
    for r, row in enumerate(t2_data):
        for c, val in enumerate(row):
            cell = t2.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = PRIMARY_TEAL if r == 0 else (WHITE if r % 2 == 1 else SOFT_BLUE_BG)
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_MAIN
            p.font.size = Pt(13 if r == 0 else 12)
            p.font.bold = (r == 0)
            p.font.color.rgb = WHITE if r == 0 else TEXT_DARK

    # =========================================================
    # SLIDE 9 (SLIDE MỚI 2 - BỔ SUNG MỤC 3 BTC):
    # GIẢI PHÁP KỸ THUẬT: LÝ DO CHỌN LINH KIỆN & PHỐI HỢP
    # =========================================================
    s9 = prs.slides.add_slide(blank)
    set_slide_bg(s9, BG_LIGHT)
    add_header(s9, "SLIDE MỚI BỔ SUNG • Đáp ứng yêu cầu Mục 3 BTC", "GIẢI PHÁP KỸ THUẬT: LÝ DO CHỌN LINH KIỆN & PHỐI HỢP HỆ THỐNG", 9, TOTAL, is_new=True)

    add_card(
        s9, 0.6, 1.45, 6.1, 5.3,
        "VÌ SAO CHỌN CÁCH LÀM & LINH KIỆN NÀY?",
        [
            "Camera ESP32-S3 + Raspberry Pi 4 thay cho cảm biến PIR & AI Cloud:",
            "  – Không tự tắt đèn khi người dùng ngồi yên học tập.",
            "  – Xử lý AI 100% cục bộ: không tốn phí Cloud, không cần Internet, bảo mật hình ảnh.",
            "Mạch L298N + Diode 1N4007 + Tụ 1000µF + Nguồn 5V-10A:",
            "  – L298N giúp chỉnh tốc độ quạt linh hoạt 0–100% bằng xung PWM.",
            "  – Diode dập dòng cảm ứng ngược từ motor; Tụ hóa lọc nhiễu bảo vệ vi xử lý tránh sụt áp, cháy mạch.",
        ],
        bg_color=WHITE, accent_color=ACCENT_BLUE, body_size=13
    )
    add_card(
        s9, 6.95, 1.45, 5.75, 5.3,
        "PHỐI HỢP PHẦN CỨNG ↔ PHẦN MỀM",
        [
            "1. Thu thập: ESP32-S3 phát video MJPEG qua IP nội bộ; DHT11 đo nhiệt/ẩm gửi về chân GPIO 4.",
            "2. Xử lý: Phần mềm Python trên Raspberry Pi nắn ảnh 2D, chạy AI đếm người theo 6 vùng và tính tốc độ quạt.",
            "3. Chấp hành: Xuất tín hiệu số GPIO bật/tắt 6 cụm LED; xuất xung PWM 1000Hz qua L298N điều khiển quạt.",
            "4. Hiển thị: Đẩy dữ liệu JSON theo thời gian thực lên Web Flask qua giao thức SSE.",
        ],
        bg_color=SOFT_TEAL_BG, accent_color=PRIMARY_TEAL, body_size=13
    )
    add_notes(s9, "[SLIDE MỚI BỔ SUNG CHO MỤC 3 BTC] Giải thích vì sao chọn linh kiện này và cách phần cứng – phần mềm phối hợp.")

    # =========================================================
    # SLIDE 10 (SLIDE MỚI 3 - BỔ SUNG MỤC 3 BTC):
    # CÁCH XỬ LÝ DỮ LIỆU & CƠ CHẾ CHỐNG LỖI
    # =========================================================
    s10 = prs.slides.add_slide(blank)
    set_slide_bg(s10, BG_LIGHT)
    add_header(s10, "SLIDE MỚI BỔ SUNG • Đáp ứng yêu cầu Mục 3 BTC", "XỬ LÝ DỮ LIỆU & CƠ CHẾ LẬP TRÌNH GIÚP CHẠY TRƠN TRU, ÍT LỖI", 10, TOTAL, is_new=True)

    add_card(
        s10, 0.6, 1.45, 12.1, 2.3,
        "QUY TRÌNH XỬ LÝ DỮ LIỆU TRONG CHƯƠNG TRÌNH PYTHON",
        [
            "Nắn phẳng góc nhìn (Perspective Transform): Bấm 4 góc bàn trên Web → biến đổi ảnh camera nghiêng thành mặt phẳng 2D chuẩn 600×400 px, chia đều 6 ô.",
            "Nhận diện kép (AI / Color): Dùng YOLOv8 tối ưu OpenVINO (lấy điểm dưới chân người thật) hoặc lọc màu HSV (cho mô hình sa bàn).",
            "Tính tốc độ quạt tự động: 0 người → 0%; có người → tính theo công thức dựa trên Nhiệt độ (DHT11) + Số người.",
        ],
        bg_color=SOFT_BLUE_BG, accent_color=ACCENT_BLUE, body_size=13
    )
    add_card(
        s10, 0.6, 3.95, 5.9, 2.85,
        "CHỐNG NHIỄU HÌNH ẢNH & ĐÈN",
        [
            "Giữ trễ 3 giây (Hold-time): Bật ngay khi thấy người, chờ 3 giây mới tắt khi rời đi để tránh nhấp nháy đèn.",
            "Phục hồi vùng chói (Glare Recovery): Tự bù vùng bị ánh đèn chiếu lóa trên sa bàn.",
        ],
        bg_color=WHITE, accent_color=PRIMARY_TEAL, body_size=13
    )
    add_card(
        s10, 6.8, 3.95, 5.9, 2.85,
        "AN TOÀN PHẦN CỨNG & TỰ PHỤC HỒI",
        [
            "Tự tìm camera (UDP Beacon): Tự cập nhật lại IP nếu ESP32 mất WiFi hoặc đổi mạng.",
            "Khóa an toàn & Retry: Khóa không bật đèn/quạt theo ảnh giả khi mất camera; DHT11 đọc lỗi tự thử lại 3 lần.",
        ],
        bg_color=WHITE, accent_color=ACCENT_AMBER, body_size=13
    )
    add_notes(s10, "[SLIDE MỚI BỔ SUNG CHO MỤC 3 BTC] Trả lời câu hỏi BTC: Nhóm viết chương trình/thu thập và xử lý dữ liệu ra sao để chạy trơn tru, ít lỗi?")

    # =========================================================
    # SLIDE 11 (GỐC): 4. TÍNH SÁNG TẠO
    # =========================================================
    s11 = prs.slides.add_slide(blank)
    set_slide_bg(s11, BG_LIGHT)
    add_header(s11, "Slide gốc của nhóm • Mục 4", "4. TÍNH SÁNG TẠO", 11, TOTAL)

    add_card(
        s11, 0.6, 1.45, 12.1, 5.3,
        "ĐIỂM SÁNG TẠO CỦA DỰ ÁN ECOZONE AI",
        [
            "Không bị ngắt quãng: Nhận diện theo hình dáng người bằng AI nên duy trì chính xác trạng thái bật đèn.",
            "Xử lý AI cục bộ: 100% dữ liệu được tính toán ngay tại bo mạch, không mất chi phí duy trì máy chủ Cloud, không lo lộ hình ảnh riêng tư và vận hành mượt mà không cần Internet.",
            "Tối ưu trên phần cứng: Tối ưu thành công mô hình để chạy mượt trên vi mạch giới hạn với mức tiêu thụ điện thấp.",
            "Kinh tế: Chi phí sản xuất và triển khai thực tế rẻ hơn so với các hệ thống AI thông thường.",
        ],
        bg_color=SOFT_TEAL_BG, accent_color=PRIMARY_TEAL, body_size=15
    )

    # =========================================================
    # SLIDE 12 (SLIDE MỚI 4 - BỔ SUNG MỤC 4 BTC):
    # LỢI ÍCH HIỆN TẠI, QUYỀN RIÊNG TƯ & ĐỘ BỀN THỰC TẾ
    # =========================================================
    s12 = prs.slides.add_slide(blank)
    set_slide_bg(s12, BG_LIGHT)
    add_header(s12, "SLIDE MỚI BỔ SUNG • Đáp ứng yêu cầu Mục 4 BTC", "KHẢ NĂNG ỨNG DỤNG: LỢI ÍCH HIỆN TẠI, RIÊNG TƯ & ĐỘ BỀN", 12, TOTAL, is_new=True)

    add_card(
        s12, 0.6, 1.45, 3.85, 5.3,
        "1. LỢI ÍCH HIỆN TẠI",
        [
            "Giảm 40% – 60% tiền điện chiếu sáng & làm mát tại phòng học, khu tự học, gia đình.",
            "Dễ lắp đặt nâng cấp trực tiếp lên hệ thống đèn/quạt sẵn có với chi phí thấp.",
        ],
        bg_color=SOFT_TEAL_BG, accent_color=PRIMARY_TEAL, body_size=14
    )
    add_card(
        s12, 4.72, 1.45, 3.85, 5.3,
        "2. BẢO VỆ QUYỀN RIÊNG TƯ",
        [
            "Hình ảnh chỉ xử lý tức thời trong RAM rồi xóa ngay, không lưu vào thẻ nhớ.",
            "Không gửi video lên Internet; AI chỉ đếm người theo dáng đứng, không nhận diện khuôn mặt.",
        ],
        bg_color=SOFT_BLUE_BG, accent_color=ACCENT_BLUE, body_size=14
    )
    add_card(
        s12, 8.85, 1.45, 3.85, 5.3,
        "3. ĐỘ BỀN & ỔN ĐỊNH",
        [
            "Diode 1N4007 & Tụ 1000µF bảo vệ vi xử lý khỏi dòng ngược motor và sụt áp.",
            "Tách đường nguồn công suất và giữ trễ 3 giây giúp tăng tuổi thọ linh kiện đóng/ngắt.",
        ],
        bg_color=WHITE, accent_color=ACCENT_AMBER, body_size=14
    )
    add_notes(s12, "[SLIDE MỚI BỔ SUNG CHO MỤC 4 BTC] Trả lời ý 1 của Mục 4 BTC: Lợi ích hiện tại & độ bền/ổn định khi chạy thực tế.")

    # =========================================================
    # SLIDE 13 (GỐC): 5. ĐỊNH HƯỚNG PHÁT TRIỂN VÀ HOÀN THIỆN SẢN PHẨM
    # =========================================================
    s13 = prs.slides.add_slide(blank)
    set_slide_bg(s13, BG_LIGHT)
    add_header(s13, "Slide gốc của nhóm • Mục 5", "5. ĐỊNH HƯỚNG PHÁT TRIỂN VÀ HOÀN THIỆN SẢN PHẨM", 13, TOTAL)

    add_card(
        s13, 0.6, 1.4, 12.1, 1.15,
        "TÌNH TRẠNG CỦA SẢN PHẨM",
        ["Đang ở giai đoạn ý tưởng, hoàn thiện mô hình sản phẩm."],
        bg_color=SOFT_BLUE_BG, accent_color=ACCENT_BLUE, body_size=14
    )
    add_card(
        s13, 0.6, 2.75, 12.1, 4.05,
        "ĐỊNH HƯỚNG PHÁT TRIỂN",
        [
            "Tối ưu hóa phần cứng: Thiết kế bo mạch thay thế hệ thống dây nối, đảm bảo thẩm mỹ và đạt độ bền công nghiệp.",
            "Nâng cấp thuật toán AI: Tích hợp thêm thuật toán theo dõi chuyển động dự đoán hướng di chuyển người dùng, giúp bật đèn ở vùng nơi người dùng sắp bước tới.",
            "Thử nghiệm thực tế: Triển khai mô hình tại phòng học của trường THPT Nguyễn Hữu Tiến để đo đạc số liệu, đánh giá tỷ lệ điện tiết kiệm so với hệ thống truyền thống.",
            "Kết nối Đô thị thông minh: Tích hợp IoT để kết nối thiết bị vào mạng lưới quản lý, hướng tới việc đồng bộ dữ liệu vào hệ sinh thái.",
        ],
        bg_color=WHITE, accent_color=PRIMARY_TEAL, body_size=13.5
    )

    # =========================================================
    # SLIDE 14 (GỐC): PHÁC THẢO MÔ HÌNH
    # =========================================================
    s14 = prs.slides.add_slide(blank)
    set_slide_bg(s14, DARK_NAVY)

    tb14 = s14.shapes.add_textbox(Inches(0.8), Inches(0.8), Inches(11.7), Inches(1.0))
    p14 = tb14.text_frame.paragraphs[0]
    p14.alignment = PP_ALIGN.CENTER
    p14.text = "PHÁC THẢO MÔ HÌNH & DEMO SẢN PHẨM"
    p14.font.name = FONT_MAIN
    p14.font.size = Pt(28)
    p14.font.bold = True
    p14.font.color.rgb = RGBColor(110, 231, 183)

    box = s14.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.2), Inches(2.0), Inches(10.9), Inches(4.5))
    box.adjustments[0] = 0.04
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(23, 50, 92)
    box.line.color.rgb = PRIMARY_TEAL
    box.line.width = Pt(1.5)

    tb_box = s14.shapes.add_textbox(Inches(1.6), Inches(3.2), Inches(10.1), Inches(2.0))
    tf_box = tb_box.text_frame
    tf_box.word_wrap = True
    pb1 = tf_box.paragraphs[0]
    pb1.alignment = PP_ALIGN.CENTER
    pb1.text = "Chèn ảnh Phác thảo mô hình 3D (Camera ESP32-S3, Raspberry Pi, 6 Đèn, Quạt)\nvà Sơ đồ khối hệ thống từ slide gốc của nhóm / trang 7 file PDF vào đây"
    pb1.font.name = FONT_MAIN
    pb1.font.size = Pt(18)
    pb1.font.color.rgb = WHITE

    prs.save(output_path)
    print(f"Đã tạo thành công file PowerPoint: {output_path}")


if __name__ == "__main__":
    build_presentation()
