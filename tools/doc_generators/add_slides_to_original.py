#!/usr/bin/env python3
"""
Chèn thêm 3 slide mới vào file PowerPoint gốc THUYET_MINH_CSCNHT_EDGELAB.pptx
theo ĐÚNG PHONG CÁCH của Slide "4. TÍNH SÁNG TẠO":
- Không vẽ ô/hình chữ nhật bao quanh nội dung.
- Chữ trắng trực tiếp trên nền tối của Slide Master.
- Tiêu đề, đề mục, in đậm phần nhấn mạnh, font chữ & cỡ chữ đồng bộ 100% với slide gốc.

Cách chạy:
    cd /Users/maingocphuongthuy/C.S.C---EdgeLab-main
    source .venv_pptx/bin/activate && python3 add_slides_to_original.py
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

INPUT_FILE = "THUYET_MINH_CSCNHT_EDGELAB.pptx"
OUTPUT_FILE = "THUYET_MINH_CSCNHT_EDGELAB_FULL.pptx"

WHITE = RGBColor(255, 255, 255)


def get_slide_text(slide):
    return "\n".join(s.text_frame.text for s in slide.shapes if s.has_text_frame)


def find_slide_index(prs, keywords):
    for idx, slide in enumerate(prs.slides):
        txt = get_slide_text(slide).lower()
        if all(k.lower() in txt for k in keywords):
            return idx
    return None


def extract_reference_style(ref_slide):
    """Lấy chính xác font, cỡ chữ, vị trí từ slide mẫu '4. TÍNH SÁNG TẠO'."""
    style = {
        "title_font": "Arial",
        "title_size": Pt(28),
        "title_left": Inches(0.8),
        "title_top": Inches(0.65),
        "body_font": "Arial",
        "body_size": Pt(18),
        "body_left": Inches(0.8),
        "body_top": Inches(1.55),
    }
    text_shapes = [s for s in ref_slide.shapes if s.has_text_frame and s.text_frame.text.strip()]
    text_shapes.sort(key=lambda s: s.top)

    if text_shapes:
        ts = text_shapes[0]
        style["title_left"] = ts.left
        style["title_top"] = ts.top
        for p in ts.text_frame.paragraphs:
            if p.font.name:
                style["title_font"] = p.font.name
            if p.font.size:
                style["title_size"] = p.font.size
            for r in p.runs:
                if r.font.name:
                    style["title_font"] = r.font.name
                if r.font.size:
                    style["title_size"] = r.font.size
                break
            break

    if len(text_shapes) > 1:
        bs = text_shapes[1]
        style["body_left"] = bs.left
        style["body_top"] = bs.top
        for p in bs.text_frame.paragraphs:
            if p.font.name:
                style["body_font"] = p.font.name
            if p.font.size:
                style["body_size"] = p.font.size
            for r in p.runs:
                if r.font.name:
                    style["body_font"] = r.font.name
                if r.font.size:
                    style["body_size"] = r.font.size
                break
            if p.text.strip():
                break

    return style


def clear_all_placeholders(slide):
    for ph in list(slide.placeholders):
        sp = ph._element
        sp.getparent().remove(sp)


def add_title_and_bullets(slide, prs, style, title_text, bullets, body_size_pt=None):
    """
    Trình bày giống hệt Slide '4. TÍNH SÁNG TẠO':
    - Tiêu đề trắng in đậm ở trên.
    - Các gạch đầu dòng chữ trắng trực tiếp lên nền, in đậm cụm từ khóa đầu dòng.
    """
    w = prs.slide_width
    left = style["title_left"]
    width = w - left * 2

    # Tiêu đề chính (màu trắng, in đậm)
    tb_title = slide.shapes.add_textbox(left, style["title_top"], width, Inches(0.75))
    tf_t = tb_title.text_frame
    tf_t.word_wrap = True
    pt = tf_t.paragraphs[0]
    pt.text = title_text
    pt.font.name = style["title_font"]
    pt.font.size = style["title_size"]
    pt.font.bold = True
    pt.font.color.rgb = WHITE

    # Khối nội dung chữ trắng trực tiếp lên nền (không khung)
    body_top = max(style["body_top"], style["title_top"] + Inches(0.85))
    tb_body = slide.shapes.add_textbox(style["body_left"], body_top, width, prs.slide_height - body_top - Inches(0.4))
    tf_b = tb_body.text_frame
    tf_b.word_wrap = True

    b_size = Pt(body_size_pt) if body_size_pt else style["body_size"]

    for idx, (lead, desc) in enumerate(bullets):
        p = tf_b.paragraphs[0] if idx == 0 else tf_b.add_paragraph()
        p.space_after = Pt(12)

        r_dash = p.add_run()
        r_dash.text = "- "
        r_dash.font.name = style["body_font"]
        r_dash.font.size = b_size
        r_dash.font.bold = True
        r_dash.font.color.rgb = WHITE

        if lead:
            r_lead = p.add_run()
            r_lead.text = lead + " "
            r_lead.font.name = style["body_font"]
            r_lead.font.size = b_size
            r_lead.font.bold = True
            r_lead.font.color.rgb = WHITE

        if desc:
            r_desc = p.add_run()
            r_desc.text = desc
            r_desc.font.name = style["body_font"]
            r_desc.font.size = b_size
            r_desc.font.bold = False
            r_desc.font.color.rgb = WHITE


def move_slide(prs, old_index, new_index):
    slides = prs.slides._sldIdLst
    slide_id = slides[old_index]
    slides.remove(slide_id)
    slides.insert(new_index, slide_id)


def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Không tìm thấy file {INPUT_FILE}!")
        return

    prs = Presentation(INPUT_FILE)

    # Lấy đúng phong cách từ Slide "4. TÍNH SÁNG TẠO"
    creative_idx = find_slide_index(prs, ["TÍNH SÁNG TẠO"])
    ref_slide = prs.slides[creative_idx] if creative_idx is not None else prs.slides[1]
    style = extract_reference_style(ref_slide)

    # Dùng layout của chính slide "4. TÍNH SÁNG TẠO" (hoặc layout trống nhất)
    blank_layout = min(prs.slide_layouts, key=lambda l: len(l.placeholders))

    # Vị trí chèn:
    blocks_idx = find_slide_index(prs, ["Khối thu thập"])
    insert_m2 = (blocks_idx + 1) if blocks_idx is not None else 5

    equip2_idx = find_slide_index(prs, ["DANH MỤC THIẾT BỊ", "YOLOv8"])
    if equip2_idx is None:
        insert_m3 = creative_idx if creative_idx is not None else len(prs.slides)
    else:
        insert_m3 = equip2_idx + 1

    # ---------------------------------------------------------
    # SLIDE MỚI 1 (MỤC 2): VAI TRÒ & KHẢ NĂNG PHỐI HỢP CÁC KHỐI
    # ---------------------------------------------------------
    s_m2 = prs.slides.add_slide(blank_layout)
    clear_all_placeholders(s_m2)
    add_title_and_bullets(
        s_m2, prs, style,
        "2. MÔ TẢ SẢN PHẨM/GIẢI PHÁP (PHỐI HỢP CÁC KHỐI)",
        [
            ("Khối thu thập dữ liệu (ESP32-S3 & DHT11):", "Camera quay toàn cảnh phòng truyền qua WiFi nội bộ; DHT11 đo nhiệt độ, độ ẩm thực tế và gửi liên tục về khối xử lý."),
            ("Khối xử lý trung tâm (Raspberry Pi 4):", "Nắn phẳng ảnh 2D, chạy AI định vị người theo 6 vùng, tính tốc độ quạt và điều phối toàn bộ hệ thống."),
            ("Khối điều khiển & chấp hành (LED, L298N, Diode, Tụ):", "Nhận lệnh GPIO bật/tắt đúng vùng đèn LED; nhận xung PWM chỉnh tốc độ quạt; Diode & Tụ bảo vệ mạch."),
            ("Khối hiển thị & Khối nguồn (Web & Nguồn 5V-10A):", "Web Dashboard hiển thị 6 vùng, nhiệt độ, quạt tức thì (< 20 ms); Nguồn tách tải công suất và chung GND chống nhiễu."),
            ("Khả năng phối hợp đồng bộ:", "Thu thập → Xử lý AI & Logic → Chấp hành đèn/quạt tức thì → Giám sát thời gian thực theo chu trình khép kín."),
        ],
        body_size_pt=16
    )

    # ---------------------------------------------------------
    # SLIDE MỚI 2 (MỤC 3.1): LÝ DO CHỌN LINH KIỆN & PHỐI HỢP
    # ---------------------------------------------------------
    s_m3a = prs.slides.add_slide(blank_layout)
    clear_all_placeholders(s_m3a)
    add_title_and_bullets(
        s_m3a, prs, style,
        "3. GIẢI PHÁP KỸ THUẬT VÀ CÔNG NGHỆ (1/2)",
        [
            ("Vì sao chọn Camera ESP32-S3 + Raspberry Pi 4:", "Khắc phục nhược điểm cảm biến PIR hay tắt đèn khi ngồi yên; xử lý AI 100% cục bộ không tốn phí Cloud, không cần Internet và bảo mật hình ảnh."),
            ("Vì sao chọn L298N + Diode 1N4007 + Tụ 1000µF:", "L298N giúp chỉnh tốc độ quạt vô cấp (0–100%) bằng PWM; Diode dập dòng cảm ứng ngược từ motor; Tụ hóa lọc nhiễu, bù áp bảo vệ vi xử lý."),
            ("Phần nhóm tự thực hiện (Phần cứng & Mô hình):", "Dựng sa bàn Fomex, đấu nối nguồn tách tải công suất + mạch bảo vệ, cấu hình ESP32-S3 phát video IP nội bộ."),
            ("Phần nhóm tự thực hiện (Phần mềm Python):", "Lập trình nắn ảnh 2D, tích hợp AI YOLOv8, xuất GPIO/PWM và xây dựng Web Dashboard Flask + SSE."),
            ("Phối hợp Phần cứng ↔ Phần mềm:", "Phần cứng thu ảnh/nhiệt độ → Phần mềm tính tọa độ 6 vùng & tốc độ quạt → Xuất xung điện điều khiển tải → Cập nhật Web."),
        ],
        body_size_pt=15.5
    )

    # ---------------------------------------------------------
    # SLIDE MỚI 3 (MỤC 3.2): XỬ LÝ DỮ LIỆU & CHỐNG LỖI
    # ---------------------------------------------------------
    s_m3b = prs.slides.add_slide(blank_layout)
    clear_all_placeholders(s_m3b)
    add_title_and_bullets(
        s_m3b, prs, style,
        "3. GIẢI PHÁP KỸ THUẬT VÀ CÔNG NGHỆ (2/2)",
        [
            ("Nắn phẳng góc nhìn (Perspective Transform):", "Chọn 4 góc bàn trên Web để biến đổi ảnh nghiêng thành mặt phẳng 2D chuẩn 600×400 px, chia đều 6 vùng chính xác."),
            ("Nhận diện kép & Điều tốc quạt tự động:", "Dùng YOLOv8 tối ưu OpenVINO (người thật) hoặc lọc màu HSV (sa bàn); tự tính tốc độ quạt theo Nhiệt độ (DHT11) + Số người."),
            ("Chống nhấp nháy đèn (Hold-time 3 giây):", "Bật đèn ngay khi thấy người, chờ 3 giây mới tắt khi rời đi để tránh công tắc đóng/ngắt liên tục."),
            ("Chống chói sáng (Glare Recovery):", "Tự động bù vùng bị ánh đèn chiếu lóa trên sa bàn giúp nhận diện màu ổn định."),
            ("Tự phục hồi & An toàn phần cứng:", "Tự dò lại IP camera qua UDP Beacon nếu đổi mạng; khóa không bật đèn/quạt theo ảnh giả khi mất camera; DHT11 đọc lỗi tự thử lại 3 lần."),
        ],
        body_size_pt=15.5
    )

    def move_by_title(title_sub, target_idx):
        cur = find_slide_index(prs, [title_sub])
        if cur is not None:
            move_slide(prs, cur, target_idx)

    move_by_title("PHỐI HỢP CÁC KHỐI", insert_m2)
    adj_m3 = insert_m3 + (1 if insert_m3 >= insert_m2 else 0)
    move_by_title("CÔNG NGHỆ (1/2)", adj_m3)
    move_by_title("CÔNG NGHỆ (2/2)", adj_m3 + 1)

    prs.save(OUTPUT_FILE)
    print(f"Đã tạo thành công: {OUTPUT_FILE} (Tổng {len(prs.slides)} slides, đồng bộ 100% phong cách Slide 14)")


if __name__ == "__main__":
    main()
