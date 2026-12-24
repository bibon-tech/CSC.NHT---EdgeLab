#!/usr/bin/env python3
"""
Generate a 100% native, editable 16:9 PowerPoint (.pptx) file for EcoZone AI
using only Python's standard library (zero external dependencies).
Written in clear, concrete, easy-to-understand Vietnamese with no unexplained jargon.
"""

import os
import zipfile
from xml.sax.saxutils import escape

INCH = 914400
SLIDE_W = 12192000  # 13.333 in (16:9)
SLIDE_H = 6858000   # 7.500 in (16:9)

# Colors (Hex RGB)
NAVY = "0B192C"
NAVY_MID = "163A63"
NAVY_BOX = "10243E"
BLUE = "0284C7"
CYAN = "38BDF8"
EMERALD = "10B981"
AMBER = "F59E0B"
ROSE = "F43F5E"
SLATE_900 = "0F172A"
SLATE_700 = "334155"
SLATE_500 = "64748B"
SLATE_200 = "CBD5E1"
SLATE_50 = "F8FAFC"
WHITE = "FFFFFF"
YELLOW = "FDE047"

BLUE_SOFT = "E0F2FE"
BLUE_DARK = "0369A1"
EMERALD_SOFT = "D1FAE5"
EMERALD_DARK = "047857"
AMBER_SOFT = "FEF3C7"
AMBER_DARK = "B45309"
ROSE_SOFT = "FFE4E6"
ROSE_DARK = "BE123C"
NAVY_SOFT = "E2E8F0"


def emu(inches: float) -> int:
    return int(round(inches * INCH))


class SlideBuilder:
    def __init__(self):
        self.shapes = []
        self.shape_id = 2

    def _next_id(self) -> int:
        sid = self.shape_id
        self.shape_id += 1
        return sid

    def rect(self, x, y, w, h, fill=None, line=None, line_w=12700, radius=False):
        sid = self._next_id()
        prst = "roundRect" if radius else "rect"
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
        if line:
            ln_xml = f'<a:ln w="{line_w}"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>'
        else:
            ln_xml = "<a:ln><a:noFill/></a:ln>"

        xml = f"""<p:sp>
  <p:nvSpPr>
    <p:cNvPr id="{sid}" name="Shape {sid}"/>
    <p:cNvSpPr/>
    <p:nvPr/>
  </p:nvSpPr>
  <p:spPr>
    <a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>
    <a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>
    {fill_xml}
    {ln_xml}
  </p:spPr>
  <p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="vi-VN"/></a:p></p:txBody>
</p:sp>"""
        self.shapes.append(xml)

    def textbox(self, x, y, w, h, paragraphs, fill=None, line=None, valign="t",
                pad_l=0.08, pad_r=0.08, pad_t=0.05, pad_b=0.05, radius=False):
        sid = self._next_id()
        prst = "roundRect" if radius else "rect"
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
        if line:
            ln_xml = f'<a:ln w="12700"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>'
        else:
            ln_xml = "<a:ln><a:noFill/></a:ln>"

        p_xml_list = []
        for p in paragraphs:
            align = p.get("align", "l")
            spc_after = int(p.get("space_after", 4) * 100)
            runs_xml = []
            for text, sz, bold, col in p["runs"]:
                b_attr = ' b="1"' if bold else ' b="0"'
                sz_val = int(sz * 100)
                runs_xml.append(
                    f'<a:r><a:rPr lang="vi-VN" sz="{sz_val}"{b_attr} dirty="0">'
                    f'<a:solidFill><a:srgbClr val="{col}"/></a:solidFill>'
                    f'<a:latin typeface="Arial"/><a:ea typeface="Arial"/><a:cs typeface="Arial"/>'
                    f'</a:rPr><a:t>{escape(text)}</a:t></a:r>'
                )
            p_xml_list.append(
                f'<a:p><a:pPr algn="{align}"><a:spcAft><a:spcPts val="{spc_after}"/></a:spcAft></a:pPr>'
                + "".join(runs_xml)
                + "</a:p>"
            )

        xml = f"""<p:sp>
  <p:nvSpPr>
    <p:cNvPr id="{sid}" name="TextBox {sid}"/>
    <p:cNvSpPr txBox="1"/>
    <p:nvPr/>
  </p:nvSpPr>
  <p:spPr>
    <a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>
    <a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>
    {fill_xml}
    {ln_xml}
  </p:spPr>
  <p:txBody>
    <a:bodyPr wrap="square" lIns="{emu(pad_l)}" rIns="{emu(pad_r)}" tIns="{emu(pad_t)}" bIns="{emu(pad_b)}" anchor="{valign}"/>
    <a:lstStyle/>
    {"".join(p_xml_list)}
  </p:txBody>
</p:sp>"""
        self.shapes.append(xml)

    def add_header_footer(self, tag: str, title: str, page_num: int, total_pages: int = 11):
        self.rect(0, 0, 13.333, 7.5, fill=SLATE_50)
        self.rect(0, 0, 13.333, 1.05, fill=NAVY)
        self.rect(0, 1.05, 13.333, 0.05, fill=CYAN)
        self.textbox(0.45, 0.12, 10.6, 0.85, [
            {"runs": [(tag.upper(), 10.5, True, CYAN)], "space_after": 2},
            {"runs": [(title, 19.5, True, WHITE)], "space_after": 0},
        ], valign="ctr")
        self.textbox(11.35, 0.30, 1.55, 0.44, [
            {"runs": [("EcoZone AI", 11.5, True, CYAN)], "align": "ctr", "space_after": 0}
        ], fill=NAVY_MID, line=CYAN, valign="ctr", radius=True)
        self.rect(0, 7.05, 13.333, 0.45, fill=WHITE)
        self.rect(0, 7.05, 13.333, 0.015, fill=SLATE_200)
        self.textbox(0.45, 7.08, 9.0, 0.36, [
            {"runs": [("Cuộc thi Thiết kế Vi mạch cho Đô thị Thông minh lần 3 - 2026 | EcoZone AI", 10, False, SLATE_500)], "space_after": 0}
        ], valign="ctr")
        self.textbox(10.8, 7.08, 2.08, 0.36, [
            {"runs": [(f"Trang {page_num} / {total_pages}", 10, True, SLATE_500)], "align": "r", "space_after": 0}
        ], valign="ctr")

    def card(self, x, y, w, h, top_color, badge_text, badge_bg, badge_fg, heading, bullets, bullet_size=11.3):
        self.rect(x, y, w, h, fill=WHITE, line=SLATE_200, radius=True)
        self.rect(x, y, w, 0.08, fill=top_color)
        if badge_text:
            self.textbox(x + 0.18, y + 0.20, min(w - 0.36, 2.8), 0.32, [
                {"runs": [(badge_text, 9.5, True, badge_fg)], "align": "ctr", "space_after": 0}
            ], fill=badge_bg, valign="ctr", radius=True, pad_l=0.05, pad_r=0.05, pad_t=0.02, pad_b=0.02)
            head_y = y + 0.60
        else:
            head_y = y + 0.20

        paras = [{"runs": [(heading, 13.5, True, SLATE_900)], "space_after": 7}]
        for b_title, b_text in bullets:
            runs = []
            if b_title:
                runs.append((f"- {b_title}: ", bullet_size, True, SLATE_900))
                runs.append((b_text, bullet_size, False, SLATE_700))
            else:
                runs.append((f"- {b_text}", bullet_size, False, SLATE_700))
            paras.append({"runs": runs, "space_after": 5.5})

        self.textbox(x + 0.16, head_y, w - 0.32, h - (head_y - y) - 0.10, paras, valign="t")

    def to_xml(self) -> str:
        return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
       xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:spTree>
      <p:nvGrpSpPr>
        <p:cNvPr id="1" name=""/>
        <p:cNvGrpSpPr/>
        <p:nvPr/>
      </p:nvGrpSpPr>
      <p:grpSpPr>
        <a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm>
      </p:grpSpPr>
      {"".join(self.shapes)}
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sld>"""


def build_slides():
    slides = []

    # ==================== SLIDE 1: BÌA ====================
    s1 = SlideBuilder()
    s1.rect(0, 0, 13.333, 7.5, fill=NAVY)
    s1.textbox(0.65, 0.50, 10.2, 0.44, [
        {"runs": [("CUỘC THI THIẾT KẾ VI MẠCH CHO ĐÔ THỊ THÔNG MINH LẦN 3 - NĂM 2026 | BẢNG HỌC SINH", 10.5, True, CYAN)], "align": "ctr", "space_after": 0}
    ], fill=NAVY_MID, line=CYAN, valign="ctr", radius=True)

    s1.textbox(0.65, 1.18, 12.0, 1.95, [
        {"runs": [("EcoZone AI", 48, True, CYAN)], "space_after": 8},
        {"runs": [("Hệ Thống Quản Lý Năng Lượng Thông Minh Chạy Trực Tiếp Tại Chỗ", 20, True, WHITE)], "space_after": 5},
        {"runs": [("Nhận diện vị trí người theo từng ô (6 vùng) để bật đèn & chỉnh quạt tự động", 16.5, False, "CBD5E1")], "space_after": 0},
    ], valign="t")

    hl_data = [
        ("MÁY TÍNH XỬ LÝ TẠI CHỖ", "Raspberry Pi 4 (4GB) chạy AI cục bộ", CYAN, "93C5FD"),
        ("CAMERA & CẢM BIẾN", "Camera Wi-Fi ESP32-S3 + Nhiệt độ DHT11", EMERALD, "6EE7B7"),
        ("ĐIỀU KHIỂN ĐÈN & QUẠT", "6 Công tắc Relay + Mạch chỉnh tốc độ quạt", AMBER, "FDE68A"),
    ]
    for i, (lbl, val, bar_col, lbl_col) in enumerate(hl_data):
        hx = 0.65 + i * 4.10
        s1.rect(hx, 3.42, 3.85, 0.94, fill=NAVY_MID, radius=True)
        s1.rect(hx, 3.42, 0.08, 0.94, fill=bar_col)
        s1.textbox(hx + 0.16, 3.49, 3.60, 0.80, [
            {"runs": [(lbl, 9.5, True, lbl_col)], "space_after": 3},
            {"runs": [(val, 12.5, True, WHITE)], "space_after": 0},
        ], valign="ctr")

    s1.rect(0.65, 4.72, 12.03, 2.20, fill=NAVY_BOX, line="2A4B7C", radius=True)
    s1.textbox(0.85, 4.86, 5.7, 1.92, [
        {"runs": [("Mã số dự thi: ", 13, True, CYAN), ("[Điền mã số dự thi]", 13, False, YELLOW)], "space_after": 10},
        {"runs": [("Tên nhóm / Tác giả: ", 13, True, CYAN), ("[Điền tên nhóm / các thành viên]", 13, False, YELLOW)], "space_after": 10},
        {"runs": [("Đơn vị / Trường: ", 13, True, CYAN), ("[Điền tên Trường THPT / THCS]", 13, False, YELLOW)], "space_after": 0},
    ], valign="ctr")
    s1.textbox(6.75, 4.86, 5.7, 1.92, [
        {"runs": [("Tỉnh/Thành phố: ", 13, True, CYAN), ("[Điền Tỉnh/Thành phố]", 13, False, YELLOW)], "space_after": 10},
        {"runs": [("Giáo viên hướng dẫn: ", 13, True, CYAN), ("[Điền họ tên GVHD]", 13, False, YELLOW)], "space_after": 10},
        {"runs": [("", 13, False, YELLOW)], "space_after": 0},
    ], valign="ctr")
    slides.append(s1)

    # ==================== SLIDE 2: 1. LÝ DO CHỌN ĐỀ TÀI (1/1) ====================
    s2 = SlideBuilder()
    s2.add_header_footer("1. Lý do chọn đề tài", "Từ Thực Trạng Lãng Phí Điện Đến Giải Pháp Chia Vùng Thông Minh", 2)
    s2.card(0.45, 1.38, 3.85, 5.35, ROSE, "01. Vấn Đề Thực Tế", ROSE_SOFT, ROSE_DARK,
            "Lãng Phí Điện & Bất Tiện Cảm Biến Cũ", [
                ("Bật đèn quạt tràn lan", "Phòng học, thư viện, văn phòng thường bật hết 100% đèn quạt dù chỉ có vài người ngồi ở một góc."),
                ("Cảm biến chuyển động hay tắt nhầm", "Cảm biến hồng ngoại (PIR) chỉ nhận biết khi có người đi lại; nếu ngồi yên đọc sách hay làm việc sẽ tự tắt đèn."),
                ("Quạt không tự chỉnh theo số người", "Không đếm được số người trong phòng để tăng hoặc giảm tốc độ làm mát."),
            ], bullet_size=11.5)
    s2.textbox(4.32, 3.70, 0.36, 0.5, [{"runs": [(">", 20, True, BLUE)], "align": "ctr"}], valign="ctr")
    s2.card(4.70, 1.38, 3.93, 5.35, BLUE, "02. Giải Pháp EcoZone AI", BLUE_SOFT, BLUE_DARK,
            "1 Camera Quản Lý Cả 6 Khu Vực", [
                ("Thay thế nhiều cảm biến rời", "Dùng 1 camera Wi-Fi ESP32-S3 nhìn bao quát cả phòng, chia thành 6 ô riêng biệt (3 hàng x 2 cột)."),
                ("Xử lý ngay trên máy tính nhỏ tại phòng", "Máy tính Raspberry Pi 4 nhận diện chính xác người kể cả khi đang ngồi yên."),
                ("Cần đâu bật đó", "Chỉ bật đèn ở ô có người và tự chỉnh tốc độ quạt theo số người + nhiệt độ phòng."),
            ], bullet_size=11.5)
    s2.textbox(8.65, 3.70, 0.36, 0.5, [{"runs": [(">", 20, True, BLUE)], "align": "ctr"}], valign="ctr")
    s2.card(9.03, 1.38, 3.85, 5.35, EMERALD, "03. Kết Quả Mong Muốn", EMERALD_SOFT, EMERALD_DARK,
            "Tiết Kiệm, Riêng Tư & Thân Thiện", [
                ("Giảm rõ rệt tiền điện", "Tắt hoàn toàn đèn ở các ô trống và hiển thị ngay lượng điện tiết kiệm được (W / Wh) trên web."),
                ("Không gửi ảnh lên Internet", "Hình ảnh được xử lý 100% tại chỗ nên mất mạng vẫn chạy, phản hồi dưới 20 mili-giây và bảo mật tuyệt đối."),
                ("Xây dựng môi trường xanh", "Góp phần tiết kiệm năng lượng cho trường học, văn phòng và đô thị."),
            ], bullet_size=11.5)
    slides.append(s2)

    # ==================== SLIDE 3: 2. MÔ TẢ SẢN PHẨM (1/4) - TỰ THỰC HIỆN ====================
    s3 = SlideBuilder()
    s3.add_header_footer("2. Mô tả sản phẩm / giải pháp (1/4)", "Sản Phẩm Do Nhóm Tự Thiết Kế, Lắp Ráp & Lập Trình 100%", 3)
    s3.card(0.45, 1.38, 3.95, 4.58, AMBER, "Phần 01 - Sa Bàn Mô Hình", AMBER_SOFT, AMBER_DARK,
            "Tự Thiết Kế Sa Bàn 6 Ô", [
                ("Ý tưởng thực tế", "Xuất phát từ cảnh đèn quạt bật cả phòng khi chỉ có vài học sinh ngồi ở một dãy bàn."),
                ("Gia công mô hình", "Tự làm sa bàn kích thước 30 cm x 40 cm chia 6 ô độc lập (15 cm x 13.33 cm mỗi ô)."),
                ("Lắp đặt camera", "Tự thiết kế giá treo camera ESP32-S3 cao 50-55 cm, góc nhìn nghiêng 65-75 độ."),
            ], bullet_size=11.5)
    s3.card(4.69, 1.38, 3.95, 4.58, BLUE, "Phần 02 - Lắp Ráp Phần Cứng", BLUE_SOFT, BLUE_DARK,
            "Tự Đấu Nối Mạch Điện", [
                ("Bộ não & Mắt camera", "Kết nối máy tính nhúng Raspberry Pi 4 (4GB) với camera không dây ESP32-S3."),
                ("Đèn, Quạt & Cảm biến", "Đấu nối 6 công tắc điện tử (Relay 6 kênh) cho 6 đèn LED, mạch chỉnh tốc độ quạt L298N và cảm biến nhiệt độ DHT11."),
                ("Tách nguồn an toàn", "Dùng nguồn 5V-10A riêng cho đèn/quạt và nối chung dây âm (0V) để tín hiệu điều khiển ổn định."),
            ], bullet_size=11.3)
    s3.card(8.93, 1.38, 3.95, 4.58, EMERALD, "Phần 03 - Lập Trình Phần Mềm", EMERALD_SOFT, EMERALD_DARK,
            "Tự Viết Code Toàn Hệ Thống", [
                ("Code cho Camera ESP32-S3", "Lập trình tự phát địa chỉ IP qua Wi-Fi và gửi luồng ảnh liên tục về Pi 4."),
                ("Code nhận diện & Điều khiển", "Viết phần mềm nắn thẳng góc nhìn camera, nhận diện màu/người thật và tự chỉnh tốc độ quạt."),
                ("Code trang Web theo dõi", "Làm giao diện xem trực tiếp trên trình duyệt và trang bấm 4 góc để căn chỉnh camera."),
            ], bullet_size=11.3)
    s3.textbox(0.45, 6.18, 12.43, 0.58, [
        {"runs": [("Kiểm thử kỹ lưỡng: Nhóm tự viết hơn 227 bài kiểm tra tự động trên máy tính và chạy thử trực tiếp trên sa bàn vật lý.", 11.8, True, "1E3A8A")], "align": "ctr", "space_after": 0}
    ], fill="EFF6FF", line="BFDBFE", valign="ctr", radius=True)
    slides.append(s3)

    # ==================== SLIDE 4: 2. MÔ TẢ SẢN PHẨM (2/4) - HOẠT ĐỘNG ====================
    s4 = SlideBuilder()
    s4.add_header_footer("2. Mô tả sản phẩm / giải pháp (2/4)", "Cách Thức Hoạt Động: Đầu Vào - Xử Lý - Đầu Ra", 4)
    s4.card(0.45, 1.38, 3.70, 4.58, BLUE, "1. ĐẦU VÀO (INPUT)", BLUE_SOFT, BLUE_DARK,
            "Thu Thập Hình Ảnh & Nhiệt Độ", [
                ("Camera ESP32-S3", "Chụp liên tiếp ảnh 640x480 gửi không dây qua Wi-Fi về Raspberry Pi 4."),
                ("Cảm biến DHT11", "Đo nhiệt độ và độ ẩm phòng qua chân GPIO 4 (cập nhật 2.5 giây/lần)."),
                ("4 điểm góc sa bàn", "Tọa độ 4 góc đã căn chỉnh trước để xác định đúng khung sàn."),
            ], bullet_size=11.5)
    s4.textbox(4.17, 3.40, 0.36, 0.5, [{"runs": [(">", 20, True, BLUE)], "align": "ctr"}], valign="ctr")
    s4.card(4.55, 1.38, 4.23, 4.58, NAVY, "2. XỬ LÝ TẠI CHỖ (RASPBERRY PI 4)", NAVY_SOFT, NAVY,
            "Phân Tích & Ra Quyết Định", [
                ("Nắn thẳng góc nhìn bị méo", "Kéo ảnh chụp xéo thành khung chữ nhật phẳng 600x400 px chia đúng 6 ô."),
                ("2 chế độ nhận diện", "Sa bàn: lọc màu vàng (< 5 ms). Thực tế: AI YOLOv8n tìm người thật và lấy điểm bàn chân chạm sàn."),
                ("Giữ đèn êm & Tính tốc độ quạt", "Giữ đèn sáng thêm 3 giây tránh chớp tắt, đồng thời tính % tốc độ quạt theo nhiệt độ + số người."),
            ], bullet_size=11.2)
    s4.textbox(8.80, 3.40, 0.36, 0.5, [{"runs": [(">", 20, True, BLUE)], "align": "ctr"}], valign="ctr")
    s4.card(9.18, 1.38, 3.70, 4.58, EMERALD, "3. ĐẦU RA (OUTPUT)", EMERALD_SOFT, EMERALD_DARK,
            "Bật Đèn, Chỉnh Quạt & Lên Web", [
                ("6 Công tắc Relay", "Đóng điện bật sáng chính xác đèn LED ở những ô đang có người."),
                ("Quạt DC (Mạch L298N)", "Bật tắt xung điện 1000 lần/giây để quay mạnh hay nhẹ từ 0% đến 100%."),
                ("Trang Web theo dõi", "Hiện video trực tiếp, bản đồ 6 ô và số điện tiết kiệm được (W / Wh)."),
            ], bullet_size=11.5)
    s4.textbox(0.45, 6.18, 12.43, 0.58, [
        {"runs": [("Quy đổi vị trí: Cột = phần nguyên(x / 300) | Hàng = phần nguyên(y / 133) | Ô số = Hàng x 2 + Cột (0..5) | Quạt = 40 + (Nhiệt - 25)x5 + Số người x 10 (%)", 10.5, True, CYAN)], "align": "ctr", "space_after": 0}
    ], fill=NAVY, valign="ctr", radius=True)
    slides.append(s4)

    # ==================== SLIDE 5: 2. MÔ TẢ SẢN PHẨM (3/4) - 5 KHỐI CHỨC NĂNG ====================
    s5 = SlideBuilder()
    s5.add_header_footer("2. Mô tả sản phẩm / giải pháp (3/4)", "Các Khối Chức Năng Kỹ Thuật & Cách Phối Hợp Với Nhau", 5)
    blocks = [
        (BLUE, "Khối 1", BLUE_SOFT, BLUE_DARK, "Thu Thập", [("Camera ESP32-S3", "Quay và gửi ảnh Wi-Fi."), ("DHT11", "Đo nhiệt độ, độ ẩm.")]),
        (NAVY, "Khối 2", NAVY_SOFT, NAVY, "Xử Lý Tại Chỗ", [("Raspberry Pi 4", "Nắn ảnh, chạy AI."), ("", "Quyết định bật đèn/quạt.")]),
        (EMERALD, "Khối 3", EMERALD_SOFT, EMERALD_DARK, "Chấp Hành Điện", [("6 Relay", "Bật/tắt 6 cụm đèn."), ("Mạch L298N", "Điều chỉnh tốc độ quạt.")]),
        (AMBER, "Khối 4", AMBER_SOFT, AMBER_DARK, "Hiển Thị Web", [("Web Dashboard", "Xem 6 ô & điện tiết kiệm."), ("Trang /calibrate", "Bấm 4 góc căn cam.")]),
        (ROSE, "Khối 5", ROSE_SOFT, ROSE_DARK, "Nguồn & Bảo Vệ", [("Nguồn 5V-10A", "Nuôi đèn, quạt riêng."), ("Nối Mass chung", "Giữ điện áp ổn định.")]),
    ]
    for i, (tc, bt, bb, bf, hd, bl) in enumerate(blocks):
        s5.card(0.45 + i * 2.52, 1.35, 2.34, 2.55, tc, bt, bb, bf, hd, bl, bullet_size=10.3)

    table_y = 4.15
    col_w = [2.80, 3.80, 5.83]
    col_x = [0.45, 3.25, 7.05]
    headers = ["Khối chức năng", "Cách kết nối với Raspberry Pi 4", "Vai trò phối hợp trong toàn hệ thống"]
    for cx, cw, htxt in zip(col_x, col_w, headers):
        s5.textbox(cx, table_y, cw, 0.45, [{"runs": [(htxt, 11.5, True, WHITE)], "space_after": 0}], fill=NAVY, line=NAVY, valign="ctr")

    rows = [
        ("Camera ESP32-S3 & DHT11", "Wi-Fi (cổng 12345 & :81/stream) | Chân GPIO 4", "Camera tự báo địa chỉ IP qua Wi-Fi và gửi ảnh; DHT11 gửi nhiệt độ về Pi 4."),
        ("Relay 6 Kênh & Mạch L298N", "6 chân đèn (GPIO 17,27,22-25) | Quạt (GPIO 18,5,6)", "Nhận lệnh từ Pi 4 để bật/tắt đèn và chỉnh tốc độ quạt; có mạch cách ly bảo vệ Pi 4."),
        ("Trang Web Giám Sát", "Truyền dữ liệu trực tiếp qua trình duyệt (/stream)", "Đẩy liên tục trạng thái 6 ô, nhiệt độ, tốc độ quạt và điện năng tiết kiệm lên màn hình."),
    ]
    for r_idx, row in enumerate(rows):
        ry = table_y + 0.45 + r_idx * 0.65
        bg = WHITE if r_idx % 2 == 0 else SLATE_50
        for cx, cw, val in zip(col_x, col_w, row):
            bold = (cx == col_x[0])
            s5.textbox(cx, ry, cw, 0.65, [{"runs": [(val, 10.8, bold, SLATE_700)], "space_after": 0}], fill=bg, line=SLATE_200, valign="ctr")
    slides.append(s5)

    # ==================== SLIDE 6: 2. MÔ TẢ SẢN PHẨM (4/4) - VẬN HÀNH THỰC TẾ ====================
    s6 = SlideBuilder()
    s6.add_header_footer("2. Mô tả sản phẩm / giải pháp (4/4)", "Khả Năng Vận Hành Thực Tế: Nhanh, Chính Xác & Ổn Định", 6)
    kpis = [
        ("< 5 ms", EMERALD, "Tốc độ chế độ Sa bàn", "Lọc màu trực tiếp trên ảnh phẳng, Pi 4 chạy rất nhẹ (< 10% CPU)"),
        ("60-80 ms", BLUE, "Tốc độ AI nhận diện người", "Đạt 14-16 khung hình/giây ngay trên Raspberry Pi 4 không cần mạng"),
        ("< 20 ms", AMBER, "Cập nhật lên Web", "Độ trễ đẩy trạng thái 6 ô, nhiệt độ và quạt lên trình duyệt tức thì"),
        ("6 / 6 ô", EMERALD, "Độ chính xác chia vùng", "Xác định đúng ô người đứng nhờ nắn phẳng ảnh và lấy điểm bàn chân"),
    ]
    for i, (num, col, lbl, desc) in enumerate(kpis):
        kx = 0.45 + i * 3.16
        s6.rect(kx, 1.38, 2.95, 2.02, fill=WHITE, line=SLATE_200, radius=True)
        s6.textbox(kx + 0.12, 1.52, 2.71, 1.74, [
            {"runs": [(num, 25, True, col)], "align": "ctr", "space_after": 6},
            {"runs": [(lbl, 12, True, SLATE_900)], "align": "ctr", "space_after": 4},
            {"runs": [(desc, 10.3, False, SLATE_500)], "align": "ctr", "space_after": 0},
        ], valign="ctr")

    s6.card(0.45, 3.68, 6.05, 3.05, BLUE, "", "", "",
            "Đáp Ứng Đúng Mục Tiêu Ban Đầu", [
                ("Bật tắt đèn chính xác từng ô", "Di chuyển vật thể qua từng ô trên sa bàn, đèn LED ô đó bật/tắt ngay, không bị bật nhầm sang ô bên cạnh."),
                ("Quạt tự tăng giảm mượt mà", "Khi thêm người/vật thể hoặc nhiệt độ tăng, tốc độ quạt tự động tăng dần từ 0% đến 100%."),
                ("Đo được lượng điện tiết kiệm", "Web tự tính công suất tiết kiệm (W) và điện năng tiết kiệm (Wh) so với việc bật cả phòng (65W)."),
            ], bullet_size=11.1)
    s6.card(6.83, 3.68, 6.05, 3.05, EMERALD, "", "", "",
            "Ổn Định Khi Chạy Liên Tục", [
                ("Không chớp tắt đèn liên tục", "Chức năng giữ sáng thêm 3 giây giúp đèn ổn định khi người đi ngang hoặc bị che khuất thoáng qua."),
                ("Không bị đứng hình khi đọc cảm biến", "Lưu tạm kết quả nhiệt độ 2.5 giây; nếu cảm biến đọc lỗi thì dùng ngay số cũ, không làm khựng camera."),
                ("Không bị lóa đèn làm tắt nhầm", "Phần mềm tự bù lại vùng màu bị ánh đèn LED chiếu chói trên mặt cốc mô hình."),
            ], bullet_size=11.1)
    slides.append(s6)

    # ==================== SLIDE 7: 3. GIẢI PHÁP KỸ THUẬT (1/2) ====================
    s7 = SlideBuilder()
    s7.add_header_footer("3. Giải pháp kỹ thuật và công nghệ (1/2)", "Vì Sao Chọn Linh Kiện Này & Cách Phần Cứng - Phần Mềm Phối Hợp", 7)
    s7.card(0.45, 1.38, 6.05, 4.58, BLUE, "Lựa Chọn Linh Kiện", BLUE_SOFT, BLUE_DARK,
            "Lý Do Chọn Thiết Bị & Cách Làm Này", [
                ("Raspberry Pi 4 (4GB) chạy không màn hình", "Tắt giao diện desktop giúp hệ điều hành chỉ tốn ~200MB RAM, để dành hơn 3.3GB RAM cho AI chạy ngay tại phòng."),
                ("Camera Wi-Fi ESP32-S3", "Nhỏ gọn, giá rẻ, lắp trên trần cao linh hoạt mà không cần kéo dây USB dài vướng víu."),
                ("1 Camera thay cho 6 cảm biến PIR", "Ít dây nối hơn, nhận diện được cả người ngồi im một chỗ và đếm chính xác số lượng người."),
            ], bullet_size=11.3)
    s7.card(6.83, 1.38, 6.05, 4.58, EMERALD, "Phối Hợp Hệ Thống", EMERALD_SOFT, EMERALD_DARK,
            "Phần Cứng & Phần Mềm Phối Hợp Ra Sao?", [
                ("Điều khiển chân cắm chuẩn Linux mới", "Dùng thư viện rpi-lgpio tương thích hệ điều hành Debian Trixie 64-bit, bật/tắt chân điện ổn định."),
                ("Chạy song song nhiều việc cùng lúc", "Tách riêng 3 luồng chạy đồng thời: nhận ảnh camera, chạy AI bật đèn/quạt và cập nhật trang Web."),
                ("Cách ly mạch điện an toàn", "Tín hiệu điều khiển 3.3V của Pi 4 được cách ly khỏi nguồn 5V-10A của đèn/quạt nhờ mạch Relay và L298N."),
            ], bullet_size=11.3)
    s7.textbox(0.45, 6.18, 12.43, 0.58, [
        {"runs": [("Quy trình khép kín:  Camera ESP32-S3 (Wi-Fi)  >  Pi 4 (Nắn ảnh & AI)  >  Relay 6 đèn + Mạch quạt L298N  >  Web Dashboard", 11.8, True, "1E3A8A")], "align": "ctr", "space_after": 0}
    ], fill="EFF6FF", line="BFDBFE", valign="ctr", radius=True)
    slides.append(s7)

    # ==================== SLIDE 8: 3. GIẢI PHÁP KỸ THUẬT (2/2) ====================
    s8 = SlideBuilder()
    s8.add_header_footer("3. Giải pháp kỹ thuật và công nghệ (2/2)", "Cách Viết Chương Trình & Xử Lý Dữ Liệu Để Chạy Trơn Tru, Ít Lỗi", 8)
    s8.card(0.45, 1.35, 6.05, 2.60, NAVY, "", "", "",
            "1. Định Vị Đúng Ô & Dễ Căn Chỉnh", [
                ("Căn chỉnh 4 góc trên Web (/calibrate)", "Chỉ cần bấm chuột vào 4 góc sa bàn trên trình duyệt, hệ thống tự lưu bản đồ nắn phẳng góc nhìn."),
                ("Lấy điểm bàn chân chạm sàn", "Khi nhận diện người thật, phần mềm lấy điểm giữa cạnh đáy khung người để xác định đúng ô đứng dù camera đặt nghiêng."),
            ], bullet_size=11.1)
    s8.card(6.83, 1.35, 6.05, 2.60, BLUE, "", "", "",
            "2. Tự Kết Nối & Tự Chuyển Dự Phòng", [
                ("Tự tìm Camera qua mạng (cổng 12345)", "ESP32-S3 tự phát thông báo địa chỉ IP qua Wi-Fi, Pi 4 tự bắt và kết nối mà không cần cài IP tĩnh."),
                ("Dự phòng đa tầng & Khóa an toàn", "Mất Wi-Fi tự chuyển sang Webcam USB / Video mẫu / Ảnh giả lập; tự khóa không bật đèn thật khi chạy ảnh giả lập."),
            ], bullet_size=11.1)
    s8.card(0.45, 4.18, 6.05, 2.60, EMERALD, "", "", "",
            "3. Đọc Cảm Biến Nhiệt Độ Không Gây Đơ Máy", [
                ("Lưu tạm kết quả 2.5 giây", "Các lần hỏi nhiệt độ trong vòng 2.5s được trả lời ngay từ bộ nhớ tạm trong chưa tới 0.1 ms."),
                ("Không dừng chờ khi cảm biến lỗi", "Nếu cảm biến DHT11 đọc lỗi, phần mềm lấy ngay giá trị đúng gần nhất (< 0.05 s) để video luôn mượt."),
            ], bullet_size=11.1)
    s8.card(6.83, 4.18, 6.05, 2.60, AMBER, "", "", "",
            "4. Bảo Vệ Phần Cứng Khi Bật Nguồn", [
                ("Chống sụt áp lúc mới khởi động", "Relay kích hoạt ở mức điện thấp (0V), nên khi vừa mở máy phần mềm đặt sẵn mức cao (3.3V) để tránh 6 đèn bật cùng lúc."),
                ("Giới hạn tốc độ quạt an toàn", "Luôn giữ mức điều tốc quạt trong khoảng 0% đến 100% và tự động ngắt sạch các chân cắm khi tắt chương trình."),
            ], bullet_size=11.1)
    slides.append(s8)

    # ==================== SLIDE 9: 4. ỨNG DỤNG THỰC TẾ (1/2) ====================
    s9 = SlideBuilder()
    s9.add_header_footer("4. Khả năng ứng dụng và triển khai thực tế (1/2)", "Lợi Ích Hiện Tại & Độ Bền Khi Vận Hành Thực Tế", 9)
    s9.card(0.45, 1.38, 3.95, 4.58, EMERALD, "Trường Học", EMERALD_SOFT, EMERALD_DARK,
            "Phòng Học & Thư Viện", [
                ("Tiết kiệm điện học đường", "Lắp đặt ngay tại lớp học, phòng máy, phòng thí nghiệm và thư viện."),
                ("Bật đèn theo từng dãy bàn", "Chỉ sáng ở dãy có học sinh ngồi học, tắt toàn bộ các dãy bàn trống."),
                ("Theo dõi hiệu quả trực tiếp", "Nhà trường xem được lượng điện tiết kiệm (W / Wh) theo thời gian thực."),
            ], bullet_size=11.4)
    s9.card(4.69, 1.38, 3.95, 4.58, BLUE, "Đời Sống", BLUE_SOFT, BLUE_DARK,
            "Văn Phòng & Nhà Ở", [
                ("Không gian làm việc chung", "Phù hợp văn phòng mở, phòng họp, quán cà phê học tập và nhà thông minh."),
                ("Ngồi yên vẫn không bị tắt đèn", "Khắc phục hoàn toàn nhược điểm hay tắt đèn bất ngờ của cảm biến chuyển động cũ."),
                ("Quạt mát vừa đủ theo số người", "Phòng đông người quạt quay mạnh, phòng vắng quạt tự giảm tốc độ để tiết kiệm điện."),
            ], bullet_size=11.4)
    s9.card(8.93, 1.38, 3.95, 4.58, AMBER, "Độ Bền", AMBER_SOFT, AMBER_DARK,
            "Chạy Bền Bỉ Hàng Ngày", [
                ("Tự động chạy khi cắm điện", "Cài sẵn chế độ chạy ngầm trên Linux (systemd): hễ cấp điện cho Pi 4 là hệ thống tự hoạt động."),
                ("Bảo vệ linh kiện lâu dài", "Relay cách ly và nguồn tải 5V-10A tách riêng giúp mạch xử lý bền bỉ, không bị nhiễu điện."),
                ("Không treo khi rớt mạng", "Mất Wi-Fi vẫn giữ hoạt động an toàn nhờ cơ chế dự phòng tự động."),
            ], bullet_size=11.4)
    s9.textbox(0.45, 6.18, 12.43, 0.58, [
        {"runs": [("Ưu điểm thực tế: Không cần vứt bỏ đèn quạt cũ - chỉ cần đấu nối thêm hộp điều khiển EcoZone AI vào hệ thống điện sẵn có.", 11.8, True, "065F46")], "align": "ctr", "space_after": 0}
    ], fill="ECFDF5", line="A7F3D0", valign="ctr", radius=True)
    slides.append(s9)

    # ==================== SLIDE 10: 4. ỨNG DỤNG THỰC TẾ (2/2) ====================
    s10 = SlideBuilder()
    s10.add_header_footer("4. Khả năng ứng dụng và triển khai thực tế (2/2)", "Định Hướng Mở Rộng Tính Năng & Nhân Rộng Quy Mô", 10)
    s10.card(0.45, 1.38, 3.85, 4.58, BLUE, "Giai đoạn 1 - Hiện tại", BLUE_SOFT, BLUE_DARK,
             "Sa Bàn & Phòng Thử Nghiệm", [
                 ("Chạy hoàn chỉnh 6 phân vùng", "Vận hành trơn tru trên sa bàn 30x40 cm với đầy đủ 6 cụm đèn LED, quạt và cảm biến."),
                 ("Đã có sẵn AI nhận diện người", "Chỉ cần bấm nút chuyển sang AI Mode là hệ thống nhận diện được người thật ngay."),
                 ("Dễ lắp đặt ở mọi góc phòng", "Bấm chọn lại 4 góc sàn trên web là sử dụng được ngay ở phòng mới."),
             ], bullet_size=11.4)
    s10.textbox(4.32, 3.40, 0.36, 0.5, [{"runs": [(">", 20, True, BLUE)], "align": "ctr"}], valign="ctr")
    s10.card(4.70, 1.38, 3.93, 4.58, AMBER, "Giai đoạn 2 - Nâng cấp", AMBER_SOFT, AMBER_DARK,
             "Thêm Điều Hòa & Thống Kê", [
                 ("Tự điều khiển máy lạnh", "Gắn thêm mắt phát hồng ngoại để tự tăng/giảm nhiệt độ điều hòa theo số người trong phòng."),
                 ("Lưu lịch sử tiền điện tiết kiệm", "Lưu biểu đồ số điện (kWh) và tiền điện (VNĐ) tiết kiệm được theo từng ngày, từng tháng."),
                 ("Chia lưới ô tùy ý", "Cho phép người dùng tự chọn chia 4, 6, 9 hoặc 12 ô tùy diện tích phòng trên trang Web."),
             ], bullet_size=11.4)
    s10.textbox(8.65, 3.40, 0.36, 0.5, [{"runs": [(">", 20, True, BLUE)], "align": "ctr"}], valign="ctr")
    s10.card(9.03, 1.38, 3.85, 4.58, EMERALD, "Giai đoạn 3 - Nhân rộng", EMERALD_SOFT, EMERALD_DARK,
             "Ứng Dụng Cho Đô Thị Thông Minh", [
                 ("Quản lý nhiều phòng cùng lúc", "Kết nối nhiều bộ EcoZone AI ở các lớp học, tầng lầu về một màn hình quản lý chung của tòa nhà."),
                 ("Mở rộng ra nhiều không gian lớn", "Áp dụng cho bãi giữ xe thông minh, kho hàng, nhà xưởng chỉ sáng đèn ở khu vực có người làm việc."),
             ], bullet_size=11.4)
    s10.textbox(0.45, 6.18, 12.43, 0.58, [
        {"runs": [("Sẵn sàng đưa từ sa bàn ra phòng thật chỉ với 1 nút chuyển sang AI Mode và 4 cú bấm chuột căn góc sàn!", 12.2, True, CYAN)], "align": "ctr", "space_after": 0}
    ], fill=NAVY, valign="ctr", radius=True)
    slides.append(s10)

    # ==================== SLIDE 11: HÌNH ẢNH & VIDEO DEMO ====================
    s11 = SlideBuilder()
    s11.add_header_footer("Minh họa thực tế & trình diễn", "Hình Ảnh Sản Phẩm, Giao Diện Web & Video Demo", 11)
    slots = [
        ("ẢNH 01", NAVY, "Sa Bàn Vật Lý Thực Tế", "[Chèn ảnh chụp mô hình 30x40 cm, Camera ESP32-S3, Raspberry Pi 4 & Relay/Quạt]", "F1F5F9", "94A3B8"),
        ("ẢNH 02", NAVY, "Giao Diện Web Theo Dõi", "[Chèn ảnh chụp màn hình Web hiển thị 6 ô, số điện tiết kiệm & trang căn 4 góc]", "F1F5F9", "94A3B8"),
        ("VIDEO DEMO", BLUE, "Mã QR / Link Video Demo", "[Chèn mã QR hoặc đường dẫn video quay lại quá trình hệ thống hoạt động thực tế]", "EFF6FF", "3B82F6"),
    ]
    for i, (tag, tbg, title, desc, bg, brd) in enumerate(slots):
        sx = 0.45 + i * 4.24
        s11.rect(sx, 1.38, 3.95, 4.58, fill=bg, line=brd, radius=True)
        s11.textbox(sx + 1.25, 2.75, 1.45, 0.35, [
            {"runs": [(tag, 10.5, True, WHITE)], "align": "ctr", "space_after": 0}
        ], fill=tbg, valign="ctr", radius=True)
        s11.textbox(sx + 0.25, 3.25, 3.45, 1.60, [
            {"runs": [(title, 14.5, True, NAVY)], "align": "ctr", "space_after": 8},
            {"runs": [(desc, 11.5, False, SLATE_500)], "align": "ctr", "space_after": 0},
        ], valign="t")

    s11.textbox(0.45, 6.20, 12.43, 0.55, [
        {"runs": [("XIN CẢM ƠN BAN GIÁM KHẢO ĐÃ LẮNG NGHE - MỜI BAN GIÁM KHẢO XEM DEMO TRỰC TIẾP!", 14, True, NAVY)], "align": "ctr", "space_after": 0}
    ], valign="ctr")
    slides.append(s11)

    return slides


def write_pptx(output_path: str):
    slides = build_slides()
    n = len(slides)

    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>',
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
        '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>',
    ]
    for i in range(1, n + 1):
        content_types.append(
            f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        )
    content_types.append('</Types>')

    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
</Relationships>"""

    pres_rels = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>',
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>',
    ]
    sld_id_list = []
    for i in range(1, n + 1):
        rid = f"rId{i + 2}"
        pres_rels.append(
            f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>'
        )
        sld_id_list.append(f'<p:sldId id="{255 + i}" r:id="{rid}"/>')
    pres_rels.append('</Relationships>')

    presentation_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
                xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
                xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>
  <p:sldIdLst>{"".join(sld_id_list)}</p:sldIdLst>
  <p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}"/>
  <p:notesSz cx="6858000" cy="9144000"/>
</p:presentation>"""

    slide_master_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
  <p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
</p:sldMaster>"""

    slide_master_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>
</Relationships>"""

    slide_layout_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">
  <p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldLayout>"""

    slide_layout_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>"""

    slide_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
</Relationships>"""

    theme_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="EcoZone">
  <a:themeElements>
    <a:clrScheme name="EcoZone">
      <a:dk1><a:srgbClr val="0F172A"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="0B192C"/></a:dk2><a:lt2><a:srgbClr val="F8FAFC"/></a:lt2>
      <a:accent1><a:srgbClr val="0284C7"/></a:accent1><a:accent2><a:srgbClr val="10B981"/></a:accent2>
      <a:accent3><a:srgbClr val="F59E0B"/></a:accent3><a:accent4><a:srgbClr val="F43F5E"/></a:accent4>
      <a:accent5><a:srgbClr val="38BDF8"/></a:accent5><a:accent6><a:srgbClr val="64748B"/></a:accent6>
      <a:hlink><a:srgbClr val="0284C7"/></a:hlink><a:folHlink><a:srgbClr val="64748B"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="EcoZone">
      <a:majorFont><a:latin typeface="Arial"/><a:ea typeface="Arial"/><a:cs typeface="Arial"/></a:majorFont>
      <a:minorFont><a:latin typeface="Arial"/><a:ea typeface="Arial"/><a:cs typeface="Arial"/></a:minorFont>
    </a:fontScheme>
    <a:fmtScheme name="EcoZone">
      <a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>
      <a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>
      <a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>
      <a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>
    </a:fmtScheme>
  </a:themeElements>
</a:theme>"""

    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "\n".join(content_types))
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("ppt/presentation.xml", presentation_xml)
        zf.writestr("ppt/_rels/presentation.xml.rels", "\n".join(pres_rels))
        zf.writestr("ppt/slideMasters/slideMaster1.xml", slide_master_xml)
        zf.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", slide_master_rels)
        zf.writestr("ppt/slideLayouts/slideLayout1.xml", slide_layout_xml)
        zf.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", slide_layout_rels)
        zf.writestr("ppt/theme/theme1.xml", theme_xml)
        for i, slide in enumerate(slides, start=1):
            zf.writestr(f"ppt/slides/slide{i}.xml", slide.to_xml())
            zf.writestr(f"ppt/slides/_rels/slide{i}.xml.rels", slide_rels)

    print(f"Successfully created native PowerPoint file: {output_path}")


if __name__ == "__main__":
    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_file = os.path.join(out_dir, "EcoZone_AI_Slides.pptx")
    write_pptx(out_file)
