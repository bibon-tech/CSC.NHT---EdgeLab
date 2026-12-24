#!/usr/bin/env python3
"""
Generate a 100% native Microsoft Word (.docx) file containing the complete,
detailed presentation script for EcoZone AI (aligned slide-by-slide with
EcoZone_AI_Slides.pptx and verified against the project codebase).
Uses only Python's standard library (zero external dependencies).
"""

import os
import zipfile
from xml.sax.saxutils import escape


class DocxBuilder:
    def __init__(self):
        self.body_elements = []

    def add_heading_1(self, text: str):
        self.body_elements.append(
            f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
            f'<w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
        )

    def add_heading_2(self, text: str):
        self.body_elements.append(
            f'<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr>'
            f'<w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
        )

    def add_paragraph(self, runs, space_after=120, indent_left=0, shd_fill=None, border_left=None):
        """
        runs: list of (text, bold, italic, color_hex_or_None)
        """
        ppr = [f'<w:spacing w:after="{space_after}" w:line="276" w:lineRule="auto"/>']
        if indent_left:
            ppr.append(f'<w:ind w:left="{indent_left}"/>')
        if shd_fill:
            ppr.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{shd_fill}"/>')
        if border_left:
            ppr.append(
                f'<w:pBdr><w:left w:val="single" w:sz="24" w:space="8" w:color="{border_left}"/></w:pBdr>'
            )

        r_xml = []
        for text, bold, italic, color in runs:
            rpr = ['<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>']
            if bold:
                rpr.append("<w:b/>")
            if italic:
                rpr.append("<w:i/>")
            if color:
                rpr.append(f'<w:color w:val="{color}"/>')
            r_xml.append(
                f'<w:r><w:rPr>{"".join(rpr)}</w:rPr>'
                f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'
            )

        self.body_elements.append(
            f'<w:p><w:pPr>{"".join(ppr)}</w:pPr>{"".join(r_xml)}</w:p>'
        )

    def add_bullet(self, lead: str, text: str):
        runs = [("- ", True, False, "0284C7")]
        if lead:
            runs.append((f"{lead}: ", True, False, "0F172A"))
        runs.append((text, False, False, "1E293B"))
        self.add_paragraph(runs, space_after=80, indent_left=360)

    def add_callout(self, label: str, text: str, fill="F0F9FF", border="0284C7"):
        self.add_paragraph(
            [(f"{label}: ", True, False, "0369A1"), (text, False, False, "0F172A")],
            space_after=140,
            indent_left=200,
            shd_fill=fill,
            border_left=border,
        )

    def add_table(self, headers, rows, col_widths):
        """
        col_widths: list of widths in dxa (1 inch = 1440 dxa, total ~9360 for A4 with 1in margins)
        """
        tbl_pr = (
            '<w:tblPr>'
            '<w:tblW w:w="9360" w:type="dxa"/>'
            '<w:tblBorders>'
            '<w:top w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
            '<w:left w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
            '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
            '<w:right w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
            '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
            '</w:tblBorders>'
            '</w:tblPr>'
        )
        grid = "<w:tblGrid>" + "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths) + "</w:tblGrid>"

        tr_list = []
        # Header row
        tc_headers = []
        for w, htxt in zip(col_widths, headers):
            tc_headers.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>'
                f'<w:shd w:val="clear" w:color="auto" w:fill="0B192C"/>'
                f'<w:tcMar><w:top w:w="100" w:type="dxa"/><w:bottom w:w="100" w:type="dxa"/>'
                f'<w:left w:w="120" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tcMar></w:tcPr>'
                f'<w:p><w:pPr><w:spacing w:after="0"/></w:pPr>'
                f'<w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:b/><w:color w:val="FFFFFF"/><w:sz w:val="20"/></w:rPr>'
                f'<w:t xml:space="preserve">{escape(htxt)}</w:t></w:r></w:p></w:tc>'
            )
        tr_list.append(f'<w:tr>{"".join(tc_headers)}</w:tr>')

        # Data rows
        for idx, row in enumerate(rows):
            bg = "FFFFFF" if idx % 2 == 0 else "F8FAFC"
            tcs = []
            for c_idx, (w, val) in enumerate(zip(col_widths, row)):
                bold_tag = "<w:b/>" if c_idx == 0 else ""
                tcs.append(
                    f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>'
                    f'<w:shd w:val="clear" w:color="auto" w:fill="{bg}"/>'
                    f'<w:tcMar><w:top w:w="90" w:type="dxa"/><w:bottom w:w="90" w:type="dxa"/>'
                    f'<w:left w:w="120" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tcMar></w:tcPr>'
                    f'<w:p><w:pPr><w:spacing w:after="0" w:line="260" w:lineRule="auto"/></w:pPr>'
                    f'<w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>{bold_tag}<w:color w:val="1E293B"/><w:sz w:val="20"/></w:rPr>'
                    f'<w:t xml:space="preserve">{escape(val)}</w:t></w:r></w:p></w:tc>'
                )
            tr_list.append(f'<w:tr>{"".join(tcs)}</w:tr>')

        self.body_elements.append(f'<w:tbl>{tbl_pr}{grid}{"".join(tr_list)}</w:tbl>')
        self.add_paragraph([("", False, False, None)], space_after=100)

    def build_document_xml(self) -> str:
        sect_pr = (
            '<w:sectPr>'
            '<w:pgSz w:w="11906" w:h="16838"/>'  # A4
            '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/>'
            '</w:sectPr>'
        )
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f'<w:body>{"".join(self.body_elements)}{sect_pr}</w:body>'
            '</w:document>'
        )


def populate_content(doc: DocxBuilder):
    # Title Block
    doc.add_paragraph([
        ("KỊCH BẢN & NỘI DUNG THUYẾT TRÌNH CHI TIẾT DỰ ÁN ECOZONE AI", True, False, "0B192C")
    ], space_after=80)
    doc.add_paragraph([
        ("Cuộc thi Thiết kế Vi mạch cho Đô thị Thông minh lần 3 — Năm 2026 (Bảng Học Sinh)", True, False, "0284C7")
    ], space_after=140)

    doc.add_callout(
        "Cơ cấu thời gian thi của Ban Tổ Chức (Tổng 10 phút)",
        "5 phút thuyết trình theo 11 Slide -> 3 phút chạy Demo trực tiếp trên sa bàn -> 2 phút trả lời câu hỏi phản biện của Ban Giám Khảo. Tài liệu này triển khai đầy đủ lời nói bám sát từng Slide, giải thích rõ ràng các khái niệm kỹ thuật theo ngôn ngữ dễ hiểu."
    )

    # ==================== PHẦN A: THUYẾT TRÌNH THEO SLIDE ====================
    doc.add_heading_1("PHẦN A. NỘI DUNG THUYẾT TRÌNH CHI TIẾT THEO 11 SLIDE (5 PHÚT)")

    # Slide 1
    doc.add_heading_2("Slide 1: Trang Bìa — Giới Thiệu Chung (Thời lượng: 15 giây)")
    doc.add_paragraph([
        ("Lời trình bày: ", True, False, "0369A1"),
        ("\"Kính thưa Ban Giám Khảo, em/nhóm em đến từ trường [Tên trường], mang số báo danh [Mã số]. Hôm nay nhóm xin trình bày dự án EcoZone AI — Hệ thống quản lý năng lượng thông minh chạy trực tiếp tại chỗ, giúp tự động bật đèn đúng vị trí có người ngồi và tự điều chỉnh tốc độ quạt theo số lượng người và nhiệt độ phòng.\"", False, True, "1E293B")
    ])

    # Slide 2
    doc.add_heading_2("Slide 2: 1. Lý Do Chọn Đề Tài (Thời lượng: 40 giây)")
    doc.add_paragraph([
        ("Lời trình bày: ", True, False, "0369A1"),
        ("\"Thưa Ban Giám Khảo, thực tế tại trường học, thư viện hay văn phòng hiện nay, chỉ cần có một vài người ngồi ở một góc phòng nhưng cả hệ thống đèn và quạt vẫn phải bật 100%, gây lãng phí điện rất lớn. Một số nơi có lắp cảm biến chuyển động hồng ngoại (gọi tắt là PIR), nhưng cảm biến này có nhược điểm là chỉ nhận biết khi có người đi lại; còn khi học sinh ngồi yên đọc sách hay làm bài thì đèn lại tự tắt. Ngoài ra, cảm biến cũ cũng không đếm được trong phòng đang có bao nhiêu người để chỉnh tốc độ quạt cho phù hợp.\"", False, True, "1E293B")
    ])
    doc.add_paragraph([
        ("Vì vậy, nhóm đề xuất giải pháp ", False, False, "1E293B"),
        ("EcoZone AI", True, False, "0284C7"),
        (": chỉ dùng 1 camera không dây gắn trên cao để quan sát toàn bộ căn phòng, chia phòng thành 6 ô riêng biệt (3 hàng x 2 cột). Toàn bộ việc phân tích hình ảnh được xử lý ngay trên một máy tính nhỏ (Raspberry Pi 4) đặt tại phòng mà không cần gửi video lên mạng Internet. Nhờ đó hệ thống bảo vệ quyền riêng tư tuyệt đối, mất mạng vẫn chạy được, phản hồi dưới 20 mili-giây và đo được ngay lượng điện tiết kiệm (tính bằng Watt và Watt-giờ) trên trang web.\"", False, True, "1E293B")
    ])

    # Slide 3
    doc.add_heading_2("Slide 3: 2. Mô Tả Sản Phẩm (1/4) — Nhóm Tự Thực Hiện 100% (Thời lượng: 30 giây)")
    doc.add_paragraph([
        ("Lời trình bày: ", True, False, "0369A1"),
        ("\"Toàn bộ sản phẩm trưng bày hôm nay đều do nhóm tự tay thiết kế, lắp ráp và lập trình từ đầu, chia làm 3 phần chính:\"", False, True, "1E293B")
    ])
    doc.add_bullet("Phần 1 — Tự thiết kế sa bàn mô hình", "Nhóm tự gia công sa bàn kích thước 30 cm x 40 cm, chia thành 6 ô đều nhau (mỗi ô 15 cm x 13,33 cm) và làm giá treo camera ESP32-S3 ở độ cao 50–55 cm, góc nhìn nghiêng 65–75 độ để bao quát hết mặt bàn.")
    doc.add_bullet("Phần 2 — Tự lắp ráp mạch điện", "Nhóm kết nối máy tính nhúng Raspberry Pi 4 (4GB RAM) với camera Wi-Fi ESP32-S3, đấu nối bo mạch 6 công tắc điện tử (Relay 6 kênh) điều khiển 6 cụm đèn LED, mạch điều tốc quạt L298N và cảm biến nhiệt độ - độ ẩm DHT11. Nhóm tách riêng bộ nguồn công suất 5V–10A nuôi đèn và quạt, đồng thời nối chung dây âm (Mass chung) để tín hiệu điều khiển luôn ổn định.")
    doc.add_bullet("Phần 3 — Tự lập trình toàn bộ phần mềm", "Nhóm tự viết code cho camera ESP32-S3 gửi ảnh qua Wi-Fi, tự lập trình thuật toán nắn ảnh, nhận diện vật thể/người, điều khiển quạt đèn trên Pi 4, tự làm giao diện web theo dõi và viết hơn 227 bài kiểm tra tự động để đảm bảo hệ thống chạy chính xác.")

    # Slide 4
    doc.add_heading_2("Slide 4: 2. Mô Tả Sản Phẩm (2/4) — Cách Thức Hoạt Động: Đầu Vào - Xử Lý - Đầu Ra (Thời lượng: 40 giây)")
    doc.add_paragraph([
        ("Lời trình bày: ", True, False, "0369A1"),
        ("\"Hệ thống hoạt động khép kín theo 3 bước: Đầu vào - Xử lý - Đầu ra:\"", False, True, "1E293B")
    ])
    doc.add_bullet("Bước 1 — Đầu vào", "Camera ESP32-S3 chụp ảnh kích thước 640x480 gửi liên tục qua Wi-Fi về Pi 4. Cùng lúc, cảm biến DHT11 đo nhiệt độ và độ ẩm phòng gửi về chân GPIO 4.")
    doc.add_bullet("Bước 2 — Xử lý tại chỗ trên Raspberry Pi 4", "Vì camera đặt nghiêng nên ảnh bị méo hình thang; phần mềm dùng phép biến đổi phối cảnh kéo 4 góc bàn về thành khung ảnh chữ nhật phẳng 600x400 pixel chia làm 6 ô (mỗi ô rộng 300 px, cao 133 px). Hệ thống có 2 chế độ nhận diện: ở chế độ Sa bàn (Color Mode), phần mềm lọc màu vàng của vật thể mô phỏng cực nhanh dưới 5 mili-giây; còn khi chuyển sang chế độ Thực tế (AI Mode), phần mềm dùng mô hình AI YOLOv8n nhận diện người thật và lấy điểm giữa cạnh đáy khung người (vị trí bàn chân chạm sàn) để xác định đúng ô người đó đang đứng. Ngoài ra, phần mềm giữ đèn sáng thêm 3 giây (ZONE_HOLD_SECONDS = 3.0s) để đèn không bị chớp tắt khi có người đi ngang hoặc bị che thoáng qua.")
    doc.add_bullet("Bước 3 — Đầu ra", "Pi 4 ra lệnh cho Relay bật đúng bóng đèn ở ô có người; đồng thời tính tốc độ quạt theo công thức: không có người thì quạt tắt 0%, có người thì Tốc độ quạt (%) = 40 + (Nhiệt độ - 25) x 5 + Số người x 10 (giới hạn từ 0% đến 100%). Tất cả thông số và lượng điện tiết kiệm được đẩy ngay lên trang Web theo dõi.")

    # Slide 5
    doc.add_heading_2("Slide 5: 2. Mô Tả Sản Phẩm (3/4) — 5 Khối Chức Năng & Sự Phối Hợp (Thời lượng: 30 giây)")
    doc.add_paragraph([
        ("Lời trình bày: ", True, False, "0369A1"),
        ("\"Về mặt cấu trúc, sản phẩm được chia thành 5 khối chức năng phối hợp chặt chẽ với nhau qua bảng chân cắm chuẩn của Raspberry Pi 4:\"", False, True, "1E293B")
    ])
    doc.add_table(
        ["Khối chức năng", "Linh kiện & Chân kết nối", "Vai trò cụ thể trong hệ thống"],
        [
            ("1. Khối Thu Thập", "Camera ESP32-S3 (Wi-Fi cổng 12345 & :81/stream) + Cảm biến DHT11 (chân GPIO 4)", "Camera tự báo địa chỉ IP qua mạng Wi-Fi và truyền video liên tục; DHT11 đo nhiệt độ, độ ẩm không khí."),
            ("2. Khối Xử Lý Tại Chỗ", "Raspberry Pi 4 Model B (4GB RAM, Debian Trixie 64-bit)", "Nắn thẳng ảnh, chạy thuật toán lọc màu hoặc AI nhận diện người, xác định ô số 0..5 và tính tốc độ quạt."),
            ("3. Khối Chấp Hành Điện", "Relay 6 kênh (GPIO 17, 27, 22, 23, 24, 25) + Mạch cầu H L298N (PWM GPIO 18, hướng GPIO 5 & 6)", "Relay đóng/ngắt 6 cụm đèn LED; L298N bật/tắt xung điện 1.000 lần/giây để điều chỉnh tốc độ quạt mượt mà."),
            ("4. Khối Hiển Thị Web", "Máy chủ Web Flask truyền dữ liệu trực tiếp (/stream) & trang căn góc (/calibrate)", "Hiển thị video có kẻ lưới 6 ô, nhiệt độ, tốc độ quạt và công suất tiết kiệm (W/Wh) theo thời gian thực."),
            ("5. Khối Nguồn & Bảo Vệ", "Bộ nguồn ngoài 5V-10A + Dây nối Mass chung (Common GND)", "Nuôi riêng đèn và quạt công suất lớn để không làm sụt nguồn Pi 4; cách ly quang bảo vệ mạch xử lý."),
        ],
        [1800, 3200, 4360]
    )

    # Slide 6
    doc.add_heading_2("Slide 6: 2. Mô Tả Sản Phẩm (4/4) — Khả Năng Vận Hành Thực Tế (Thời lượng: 25 giây)")
    doc.add_paragraph([
        ("Lời trình bày: ", True, False, "0369A1"),
        ("\"Qua thử nghiệm thực tế trên sa bàn, hệ thống đạt được 4 kết quả nổi bật: Tốc độ xử lý chế độ sa bàn dưới 5 mili-giây (tốn dưới 10% CPU); chế độ AI nhận diện người đạt 60–80 mili-giây (tức 14–16 khung hình mỗi giây ngay trên Pi 4); cập nhật lên màn hình Web dưới 20 mili-giây; và nhận diện chính xác cả 6 trên 6 phân vùng. Đặc biệt, trang Web tự động đo và so sánh với mức bật cả phòng (65W gồm 6 đèn x 10W + quạt 5W) để hiển thị chính xác phần trăm điện năng đang tiết kiệm.\"", False, True, "1E293B")
    ])

    # Slide 7
    doc.add_heading_2("Slide 7: 3. Giải Pháp Kỹ Thuật & Công Nghệ (1/2) — Lý Do Chọn Linh Kiện & Phối Hợp (Thời lượng: 30 giây)")
    doc.add_paragraph([
        ("Lời trình bày: ", True, False, "0369A1"),
        ("\"Nhiều người sẽ thắc mắc vì sao nhóm chọn cách làm này. Thứ nhất, nhóm chọn Raspberry Pi 4 bản 4GB và tắt giao diện màn hình desktop (chạy chế độ dòng lệnh Console Mode) giúp hệ điều hành chỉ tốn khoảng 200MB RAM, dành trọn hơn 3,3GB RAM cho AI chạy tại chỗ mà không cần thuê máy chủ đám mây. Thứ hai, dùng camera Wi-Fi ESP32-S3 giúp treo trên cao gọn gàng, không vướng dây USB dài. Thứ ba, chỉ 1 camera có thể thay thế 6 cảm biến chuyển động PIR rời rạc, vừa giảm dây nối, vừa nhận diện được người ngồi yên và đếm đúng số người. Phần mềm giao tiếp với chân điện qua thư viện chuẩn Linux mới (rpi-lgpio) và chia thành 3 luồng chạy song song nên rất mượt mà.\"", False, True, "1E293B")
    ])

    # Slide 8
    doc.add_heading_2("Slide 8: 3. Giải Pháp Kỹ Thuật & Công Nghệ (2/2) — Kỹ Thuật Chạy Trơn Tru, Ít Lỗi (Thời lượng: 30 giây)")
    doc.add_paragraph([
        ("Lời trình bày: ", True, False, "0369A1"),
        ("\"Để hệ thống chạy bền bỉ ngoài thực tế mà ít phát sinh lỗi vặt, nhóm đã lập trình 4 cơ chế bảo vệ kỹ thuật sau:\"", False, True, "1E293B")
    ])
    doc.add_bullet("1. Căn chỉnh dễ & Lấy điểm bàn chân", "Nếu camera bị lệch, chỉ cần mở trang /calibrate bấm 4 góc là tự tính lại bản đồ. Khi nhận diện người thật, lấy điểm bàn chân chạm sàn nên không bị sai ô dù người đứng nghiêng.")
    doc.add_bullet("2. Tự kết nối & Tự chuyển dự phòng", "Camera ESP32-S3 tự rao địa chỉ IP qua cổng 12345 nên Pi 4 tự tìm thấy nhau không cần cài IP tĩnh. Nếu mất Wi-Fi, hệ thống tự chuyển sang Webcam USB hoặc ảnh giả lập để phần mềm không bị tắt ngang; đồng thời có khóa an toàn (SYNTHETIC_HARDWARE_LOCKOUT) không cho bật đèn quạt thật theo ảnh giả lập.")
    doc.add_bullet("3. Đọc cảm biến không làm đơ máy", "Cảm biến DHT11 đọc khá chậm và dễ lỗi tín hiệu, nên nhóm cho lưu tạm nhiệt độ 2,5 giây; nếu đọc lỗi thì lấy ngay số hợp lệ trước đó trong dưới 0,05 giây, giữ cho video luôn trôi chảy.")
    doc.add_bullet("4. Chống sụt áp lúc mới bật nguồn & Chống lóa đèn", "Bo mạch Relay bật đèn ở mức điện thấp (0V), nên lúc vừa khởi động phần mềm đặt sẵn mức cao (3,3V) để tránh 6 bóng đèn bật cùng lúc gây sụt áp. Khi đèn LED chiếu chói làm lóa mặt cốc vàng, phần mềm tự bù lại vùng màu bị lóa để đèn không bị tắt nhầm.")

    # Slide 9 & 10
    doc.add_heading_2("Slide 9 & 10: 4. Khả Năng Ứng Dụng & Hướng Mở Rộng (Thời lượng: 40 giây)")
    doc.add_paragraph([
        ("Lời trình bày (Slide 9 - 20 giây): ", True, False, "0369A1"),
        ("\"Về ứng dụng thực tế, sản phẩm có thể lắp đặt ngay tại lớp học, thư viện, văn phòng mở hay nhà thông minh. Ưu điểm lớn nhất là không cần vứt bỏ hệ thống đèn quạt cũ, chỉ cần đấu nối thêm hộp điều khiển EcoZone AI. Nhờ cấu hình chạy ngầm tự động trên Linux (systemd) và mạch cách ly an toàn, hễ cắm điện là hệ thống tự chạy bền bỉ 24/7.\"", False, True, "1E293B")
    ])
    doc.add_paragraph([
        ("Lời trình bày (Slide 10 - 20 giây): ", True, False, "0369A1"),
        ("\"Về định hướng mở rộng, từ sa bàn 6 ô hiện tại (đã tích hợp sẵn chế độ AI nhận diện người), ở giai đoạn tiếp theo nhóm sẽ gắn thêm mắt phát hồng ngoại để tự điều khiển máy lạnh theo số người, lưu biểu đồ tiền điện tiết kiệm theo ngày tháng và cho phép tùy chọn chia 4, 6, 9 hoặc 12 ô tùy diện tích phòng. Xa hơn, nhiều bộ EcoZone AI ở các phòng có thể nối về một màn hình trung tâm của trường học, bãi giữ xe hay nhà xưởng trong Đô thị Thông minh.\"", False, True, "1E293B")
    ])

    # Slide 11
    doc.add_heading_2("Slide 11: Kết Thúc Thuyết Trình & Mời Demo (Thời lượng: 5 giây)")
    doc.add_paragraph([
        ("Lời trình bày: ", True, False, "0369A1"),
        ("\"Phần trình bày của nhóm xin kết thúc tại đây. Xin cảm ơn Ban Giám Khảo đã lắng nghe, sau đây nhóm xin phép thực hiện phần chạy thử trực tiếp sản phẩm trên sa bàn ạ!\"", False, True, "1E293B")
    ])

    # ==================== PHẦN B: KỊCH BẢN DEMO 3 PHÚT ====================
    doc.add_heading_1("PHẦN B. KỊCH BẢN 3 PHÚT DEMO TRỰC TIẾP TRƯỚC BAN GIÁM KHẢO")
    doc.add_bullet("Bước 1 — Giới thiệu màn hình Web Dashboard (30 giây)", "Chỉ cho Ban Giám Khảo thấy luồng video trực tiếp từ camera ESP32-S3 đang chia thành 6 ô rõ ràng, cùng các thông số nhiệt độ, độ ẩm, tốc độ quạt (%) và lượng điện đang tiết kiệm (W / Wh).")
    doc.add_bullet("Bước 2 — Thử nghiệm bật/tắt đèn theo từng ô (45 giây)", "Đặt 1 cốc màu vàng vào Ô số 0 -> đèn LED Ô 0 sáng lên, trên Web hiện ô số 0 đang có người. Nhấc cốc sang Ô số 4 -> đèn Ô 4 bật sáng ngay; đồng thời chỉ cho Ban Giám Khảo thấy Ô 0 giữ sáng thêm đúng 3 giây rồi mới tắt (cơ chế chống nhấp nháy).")
    doc.add_bullet("Bước 3 — Thử nghiệm điều tốc quạt theo số người (45 giây)", "Đặt thêm 2-3 cốc vàng vào các ô khác nhau -> chỉ số Tổng số người trên Web tăng lên và quạt quay mạnh lên rõ rệt (tốc độ % tăng theo công thức). Nhấc hết cốc ra -> sau 3 giây đèn tắt hết, quạt dừng hẳn về 0% để tiết kiệm điện.")
    doc.add_bullet("Bước 4 — Trình diễn trang căn chỉnh /calibrate & AI Mode (60 giây)", "Mở nhanh trang /calibrate để chứng minh chỉ cần click 4 góc là nắn thẳng được góc nhìn camera. Sau đó bấm nút chuyển sang AI Mode (YOLOv8n) trên Web để chứng minh hệ thống sẵn sàng nhận diện người thật khi triển khai ra phòng lớn.")

    # ==================== PHẦN C: HỎI ĐÁP BGK 2 PHÚT ====================
    doc.add_heading_1("PHẦN C. BỘ CÂU HỎI PHẢN BIỆN THƯỜNG GẶP & CÁCH TRẢ LỜI (2 PHÚT)")
    doc.add_table(
        ["Câu hỏi của Ban Giám Khảo", "Gợi ý câu trả lời ngắn gọn, thuyết phục"],
        [
            ("1. So với cảm biến chuyển động PIR giá rẻ, dùng Camera + Pi 4 có phức tạp hơn không?",
             "Cảm biến PIR sẽ tự tắt đèn khi học sinh ngồi yên đọc sách và không đếm được số người. Chỉ cần 1 camera của nhóm đã quản lý được 6 khu vực cùng lúc (thay cho 6 cảm biến rời), vừa giữ đèn ổn định khi ngồi yên, vừa đếm được người để chỉnh tốc độ quạt."),
            ("2. Lắp camera trong phòng học/văn phòng có lo lộ hình ảnh riêng tư không?",
             "Dạ không, vì toàn bộ hình ảnh được xử lý ngay trên Raspberry Pi 4 tại phòng và xóa khỏi bộ nhớ ngay lập tức sau mỗi khung hình, hoàn toàn không gửi video lên mạng Internet hay lưu trữ đám mây."),
            ("3. Hiện tại sa bàn dùng cốc màu vàng, làm sao áp dụng cho người thật ngoài đời?",
             "Hệ thống có sẵn 2 chế độ ngay trên Web: Color Mode dùng để demo nhanh trên sa bàn nhỏ, còn AI Mode (dùng mô hình YOLOv8n) đã được lập trình sẵn để nhận diện người thật và lấy điểm bàn chân chạm sàn. Chỉ cần bấm chuyển chế độ và click lại 4 góc sàn thực tế là chạy được ngay."),
            ("4. Nếu vô tình làm lệch góc camera thì hệ thống có bị nhận sai ô không?",
             "Nhóm đã làm sẵn giao diện Web (/calibrate). Người dùng chỉ cần mở trình duyệt, bấm lại 4 góc khu vực sàn là hệ thống tự tính lại bản đồ mới ngay lập tức mà không cần sửa code."),
            ("5. Khi mất Wi-Fi tới camera ESP32-S3, phần mềm có bị treo hay bật đèn loạn không?",
             "Không ạ. Hệ thống tự chuyển sang nguồn dự phòng (Webcam USB / Video / Ảnh giả lập) để không bị treo, đồng thời kích hoạt khóa an toàn (SYNTHETIC_HARDWARE_LOCKOUT) không cho phép bật tắt đèn quạt thật theo ảnh giả lập."),
        ],
        [3200, 6160]
    )


def write_docx(output_path: str):
    doc = DocxBuilder()
    populate_content(doc)

    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.styles+xml"/>
</Types>"""

    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

    doc_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""

    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:rPr>
      <w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>
      <w:sz w:val="22"/>
      <w:color w:val="1E293B"/>
    </w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:spacing w:before="280" w:after="120"/>
      <w:pBdr><w:bottom w:val="single" w:sz="12" w:space="4" w:color="0284C7"/></w:pBdr>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>
      <w:b/>
      <w:sz w:val="28"/>
      <w:color w:val="0B192C"/>
    </w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:spacing w:before="200" w:after="80"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>
      <w:b/>
      <w:sz w:val="24"/>
      <w:color w:val="0369A1"/>
    </w:rPr>
  </w:style>
</w:styles>"""

    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("word/_rels/document.xml.rels", doc_rels)
        zf.writestr("word/styles.xml", styles_xml)
        zf.writestr("word/document.xml", doc.build_document_xml())

    print(f"Successfully created Word file: {output_path}")


if __name__ == "__main__":
    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_file = os.path.join(out_dir, "EcoZone_AI_Noi_Dung_Thuyet_Trinh.docx")
    write_docx(out_file)
