#!/usr/bin/env python3
"""
Tạo file Word (.docx) chứa Kịch bản thuyết trình 14 Slide (5 phút)
và Bộ 8 câu hỏi phản biện của Ban Giám khảo + Cách trả lời trọng tâm.

Cách chạy:
    cd /Users/maingocphuongthuy/C.S.C---EdgeLab-main
    source .venv_pptx/bin/activate && pip install python-docx && python3 generate_word_script.py
"""

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

FONT_NAME = "Times New Roman"
NAVY = RGBColor(15, 35, 66)
TEAL = RGBColor(16, 138, 114)
DARK = RGBColor(30, 41, 59)
MUTED = RGBColor(100, 116, 139)


def set_cell_bg(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def add_heading_styled(doc, text, size=15, color=NAVY, space_before=14, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    r = p.add_run(text)
    r.font.name = FONT_NAME
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.color.rgb = color
    return p


def add_body(doc, text, bold_prefix=None, size=12.5, space_after=6, italic=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.25
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = FONT_NAME
        rb.font.size = Pt(size)
        rb.font.bold = True
        rb.font.color.rgb = DARK
    r = p.add_run(text)
    r.font.name = FONT_NAME
    r.font.size = Pt(size)
    r.font.italic = italic
    r.font.color.rgb = DARK
    return p


def main():
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)

    # Tiêu đề tài liệu
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(4)
    rt = p_title.add_run("KỊCH BẢN THUYẾT TRÌNH & BỘ CÂU HỎI PHẢN BIỆN (Q&A)")
    rt.font.name = FONT_NAME
    rt.font.size = Pt(18)
    rt.font.bold = True
    rt.font.color.rgb = NAVY

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(14)
    rs = p_sub.add_run(
        "Dự án: EcoZone AI — Hệ thống quản lý năng lượng thông minh tích hợp AI\n"
        "Mã số dự thi: HS3.57  |  Nhóm: CSC.NHT – EGDELAB  |  Trường THPT Nguyễn Hữu Tiến"
    )
    rs.font.name = FONT_NAME
    rs.font.size = Pt(12)
    rs.font.bold = True
    rs.font.color.rgb = TEAL

    # =========================================================
    # PHẦN 1: KỊCH BẢN THUYẾT TRÌNH 14 SLIDE (5 PHÚT)
    # =========================================================
    add_heading_styled(doc, "PHẦN 1: KỊCH BẢN THUYẾT TRÌNH CHI TIẾT (14 SLIDE – ĐÚNG 5 PHÚT)", size=15, color=NAVY)
    add_body(
        doc,
        "Lưu ý: Tốc độ nói vừa phải (~135 từ/phút), rõ ràng, nhấn nhá các con số (6 vùng, 40%–60%, < 20 ms, 3 giây, 100% cục bộ). "
        "Với 2 slide bảng thiết bị (Slide 8–9), chỉ tóm tắt theo cụm để đảm bảo đúng 5 phút.",
        italic=True, size=11.5, space_after=10
    )

    slides_script = [
        ("Slide 1 (0:00 – 0:15)", "Bìa & Giới thiệu nhóm",
         "Kính chào quý Ban Giám khảo. Em là Mai Tấn Phát, đại diện nhóm CSC.NHT – EGDELAB đến từ trường THPT Nguyễn Hữu Tiến, mã số dự thi HS3.57. Hôm nay, nhóm em xin trình bày giải pháp EcoZone AI — Hệ thống quản lý năng lượng thông minh tích hợp AI."),
        ("Slide 2 (0:15 – 0:45)", "1. Lý do chọn đề tài",
         "Thưa quý thầy cô, hiện nay tại trường học và văn phòng vẫn tồn tại tình trạng lãng phí điện do bật đèn, quạt 100% công suất hoặc quên tắt. Các cảm biến chuyển động cũ lại hay tắt nhầm khi người dùng ngồi yên, còn giải pháp AI đám mây thì tốn chi phí và phụ thuộc mạng. Vì vậy, nhóm hướng tới xây dựng một hệ thống tự động hóa thông minh giúp tiết kiệm điện năng, tối ưu trải nghiệm học tập và góp phần xây dựng trường học xanh, đô thị thông minh bền vững."),
        ("Slide 3 (0:45 – 1:05)", "2. Nguồn gốc ý tưởng",
         "Ý tưởng này xuất phát từ chính quan sát thực tế tại hội trường và khu tự học trường THPT Nguyễn Hữu Tiến, nơi học sinh chỉ ngồi vài dãy bàn nhưng đèn quạt bật cả phòng; đồng thời từ thực tế các gia đình có người lớn tuổi hay quên tắt điện."),
        ("Slide 4 (1:05 – 1:30)", "2. Cách thức hoạt động (Đầu vào – Trung tâm – Đầu ra)",
         "Hệ thống vận hành theo chu trình 3 bước: Đầu vào gồm camera thu hình ảnh và cảm biến DHT11 đo nhiệt độ, độ ẩm. Bộ phận trung tâm là Raspberry Pi tiếp nhận ảnh, chạy thuật toán định vị tọa độ, đếm số người và tính tốc độ quạt. Đầu ra chỉ bật đèn ở đúng vùng có người, xuất xung PWM điều khiển quạt và đẩy toàn bộ thông số lên trang Web Dashboard giám sát theo thời gian thực."),
        ("Slide 5 (1:30 – 1:50)", "2. Các khối chức năng",
         "Về cấu trúc, sản phẩm gồm 5 khối chính: Khối thu thập dữ liệu (KIT Camera AI V2 và DHT11); Khối xử lý trung tâm (Raspberry Pi 4); Khối điều khiển (6 cụm đèn LED và mạch L298N); Khối hiển thị (Web Dashboard); và Khối nguồn tổ ong 5V–10A."),
        ("Slide 6 (1:50 – 2:15)", "2. Vai trò & Khả năng phối hợp các khối",
         "Điểm quan trọng là sự phối hợp nhịp nhàng giữa các khối này: Camera ESP32-S3 truyền hình ảnh qua WiFi nội bộ cùng dữ liệu nhiệt ẩm từ DHT11 về 'bộ não' Raspberry Pi 4. Raspberry Pi xử lý xong lập tức gửi lệnh GPIO đóng ngắt đèn và xung PWM điều tốc quạt, đồng thời cập nhật lên Web với độ trễ dưới 20 mili-giây. Khối nguồn 5V–10A được tách tải riêng và nối chung Mass giúp toàn bộ hệ thống chạy đồng bộ và ổn định."),
        ("Slide 7 (2:15 – 2:35)", "2. Sơ đồ đấu nối mạch",
         "Trên màn hình là sơ đồ đấu nối thực tế của mô hình: Camera ESP32-S3 truyền video không dây qua WiFi 2.4GHz; các chân GPIO của Raspberry Pi nối trực tiếp tới DHT11, 6 kênh đèn LED và mạch cầu H L298N cấp nguồn riêng cho motor quạt làm mát."),
        ("Slide 8 & 9 (2:35 – 2:55)", "3. Danh mục thiết bị, vật liệu, công nghệ",
         "Để hoàn thiện sa bàn và phần mềm, nhóm sử dụng 12 hạng mục từ phần cứng như Raspberry Pi 4, Camera AI V2, DHT11, L298N, nguồn 5V–10A, linh kiện bảo vệ Diode 1N4007 và Tụ 1000µF; cho đến phần mềm gồm Web Flask, giao thức SSE, mô hình AI YOLOv8 và thuật toán Biến đổi phối cảnh."),
        ("Slide 10 (2:55 – 3:25)", "3. Giải pháp kỹ thuật & Phối hợp Phần cứng – Phần mềm",
         "Về giải pháp kỹ thuật, nhóm chọn Camera ESP32-S3 kết hợp Raspberry Pi thay cho PIR và AI Cloud để không bị tắt nhầm khi ngồi yên và xử lý AI 100% cục bộ. Ở phần công suất, nhóm dùng L298N để chỉnh tốc độ quạt mượt từ 0 đến 100% bằng xung PWM, kèm Diode dập dòng ngược từ motor và Tụ 1000µF lọc nhiễu bảo vệ vi xử lý. Toàn bộ sa bàn phần cứng và phần mềm Python điều khiển đều do nhóm tự thiết kế, lắp ráp và lập trình."),
        ("Slide 11 (3:25 – 3:55)", "3. Xử lý dữ liệu & Cơ chế chống lỗi",
         "Để chương trình chạy trơn tru và ít lỗi ngoài thực tế, nhóm lập trình 4 cơ chế: Thứ nhất, nắn phẳng ảnh nghiêng 4 góc về mặt phẳng 2D chuẩn 600×400 pixel để chia đều 6 vùng. Thứ hai, giữ trễ 3 giây trước khi tắt đèn để chống nhấp nháy khi người đi lướt qua. Thứ ba, phục hồi vùng bị lóa sáng trên sa bàn. Thứ tư, tự động dò lại IP camera qua UDP nếu đổi mạng, khóa an toàn phần cứng khi mất tín hiệu camera và tự thử đọc lại DHT11 3 lần nếu lỗi."),
        ("Slide 12 (3:55 – 4:20)", "4. Tính sáng tạo",
         "Tính sáng tạo cốt lõi của EcoZone AI là: không bị ngắt quãng như cảm biến cũ; xử lý AI 100% cục bộ không cần Internet và không lo lộ ảnh riêng tư; tối ưu được mô hình AI chạy mượt trên phần cứng giới hạn với chi phí triển khai kinh tế hơn các hệ thống thông thường."),
        ("Slide 13 (4:20 – 4:45)", "5. Định hướng phát triển",
         "Hiện nhóm đã hoàn thiện giải pháp, sơ đồ nguyên lý và mô hình mô phỏng. Sắp tới, nhóm định hướng thiết kế bo mạch PCB nguyên khối cho gọn và bền hơn; tích hợp thuật toán theo dõi chuyển động để bật đèn đón trước bước đi; triển khai đo đạc thực tế tại phòng học trường THPT Nguyễn Hữu Tiến và mở rộng kết nối IoT vào hệ sinh thái Đô thị thông minh."),
        ("Slide 14 (4:45 – 5:00)", "Phác thảo mô hình & Chuyển sang Demo",
         "Đây là phác thảo tổng thể mô hình 6 vùng của nhóm với vị trí camera góc trần, bộ xử lý Raspberry Pi, hệ thống đèn và quạt. Phần trình bày của nhóm xin kết thúc tại đây, sau đây nhóm xin phép chuyển sang phần Demo sản phẩm. Em xin cảm ơn quý Ban Giám khảo!"),
    ]

    table = doc.add_table(rows=len(slides_script) + 1, cols=3)
    table.style = "Table Grid"
    col_widths = [Inches(1.5), Inches(2.0), Inches(3.2)]
    headers = ["Slide & Thời gian", "Chủ đề", "Lời thoại chi tiết"]
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        cell.width = col_widths[i]
        set_cell_bg(cell, "0F2342")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.font.name = FONT_NAME
        r.font.size = Pt(11.5)
        r.font.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255)

    for idx, (stime, stopic, sscript) in enumerate(slides_script, start=1):
        row = table.rows[idx]
        bg = "F8FAFC" if idx % 2 == 1 else "FFFFFF"
        for c_i, val in enumerate([stime, stopic, sscript]):
            cell = row.cells[c_i]
            cell.width = col_widths[c_i]
            set_cell_bg(cell, bg)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(val)
            r.font.name = FONT_NAME
            r.font.size = Pt(11)
            r.font.bold = (c_i < 2)
            r.font.color.rgb = NAVY if c_i == 0 else DARK

    # =========================================================
    # PHẦN 2: CÂU HỎI BAN GIÁM KHẢO & CÁCH TRẢ LỜI
    # =========================================================
    doc.add_page_break()
    add_heading_styled(doc, "PHẦN 2: CÂU HỎI DỰ ĐOÁN CỦA BAN GIÁM KHẢO & CÁCH TRẢ LỜI (Q&A 2 PHÚT)", size=15, color=NAVY)
    add_body(doc, "Mỗi câu trả lời được thiết kế gọn trong 20–30 giây, đi thẳng vào trọng tâm và dễ hiểu.", italic=True, size=11.5)

    qa_groups = [
        ("Nhóm 1: Kỹ thuật mạch điện & Thuật toán AI", [
            ("Câu 1: Tại sao nhóm dùng Camera + AI (YOLOv8) mà không dùng cảm biến chuyển động PIR cho rẻ và đơn giản?",
             "Thưa thầy/cô, cảm biến PIR chỉ nhận diện được chuyển động. Trong lớp học hoặc phòng làm việc, khi học sinh ngồi yên đọc sách hay làm bài, PIR không thấy chuyển động nên tự tắt đèn gây bất tiện. Dùng Camera kết hợp AI nhận diện hình dáng người nên dù người dùng ngồi yên hoàn toàn, hệ thống vẫn biết có người để giữ đèn sáng, và một camera góc trần quản lý được cùng lúc 6 vùng độc lập."),
            ("Câu 2: Raspberry Pi cấu hình nhỏ, chạy mô hình AI YOLOv8 có bị chậm hay giật không? Nhóm tối ưu thế nào?",
             "Dạ, nếu chạy mô hình YOLOv8 gốc thì sẽ nặng với Raspberry Pi. Vì vậy nhóm dùng phiên bản nhẹ nhất là YOLOv8 nano (yolov8n) và chuyển đổi sang định dạng OpenVINO FP16 tối ưu riêng cho CPU, xử lý trên khung ảnh 640×480 và chỉ lọc đúng đối tượng 'person' (class 0). Nhờ vậy hệ thống chạy mượt trên bo mạch, đồng thời trên sa bàn thu nhỏ còn có thêm chế độ nhận diện màu HSV siêu nhẹ để demo linh hoạt."),
            ("Câu 3: Nếu có người đi lướt qua nhanh, đèn phòng chiếu lóa, hoặc camera rớt WiFi thì hệ thống có bị bật/tắt loạn không?",
             "Dạ không, nhóm đã lập trình sẵn các lớp bảo vệ trong code: (1) Chống nhấp nháy: giữ trễ 3 giây (Hold-time) — bật ngay khi thấy người nhưng khi rời đi phải chờ đủ 3 giây trống mới tắt; (2) Chống lóa sáng: có bước phục hồi vùng chói (Glare Recovery) bù lại phần màu bị đèn chiếu lóa; (3) Mất WiFi camera: camera tự phát tin nhắn UDP để Pi tìm lại IP khi kết nối lại, và trong lúc mất hình thật, hệ thống kích hoạt khóa an toàn phần cứng không cho bật/tắt đèn thật theo ảnh giả."),
            ("Câu 4: Tại sao trong mạch phải gắn thêm Diode 1N4007, Tụ 1000µF và tách riêng nguồn cho tải công suất?",
             "Dạ, motor quạt là tải cảm ứng — khi dừng đột ngột sẽ sinh ra dòng điện cảm ứng ngược có thể làm hỏng mạch L298N hoặc Raspberry Pi, nên nhóm mắc song song ngược chiều Diode 1N4007 để triệt tiêu dòng này. Còn Tụ hóa 1000µF giúp lọc nhiễu và bù áp tức thời khi nhiều đèn LED bật cùng lúc. Nhóm tách riêng đường dây nguồn 5V cho tải công suất và vi xử lý, chỉ nối chung Mass (GND) để Raspberry Pi không bị sụt áp hay treo máy."),
        ]),
        ("Nhóm 2: Triển khai thực tế & Chi phí", [
            ("Câu 5: Mô hình hiện tại dùng đèn LED 5V và quạt 5V. Nếu lắp vào phòng học thật dùng điện 220V thì có áp dụng được không?",
             "Dạ hoàn toàn áp dụng được ạ. Nguyên lý điều khiển từ Raspberry Pi vẫn giữ nguyên, chỉ cần thay phần công suất đầu ra: thay LED 5V bằng module Relay công nghiệp đóng ngắt đèn 220V (trong code đã hỗ trợ sẵn chuẩn Relay Active-LOW/HIGH), và nâng cấp mạch điều khiển quạt sang dimmer/triac hoặc relay đa cấp tốc độ cho quạt trần 220V. Bộ não xử lý và thuật toán không cần viết lại."),
            ("Câu 6: Con số tiết kiệm 40% – 60% điện năng nhóm dựa vào đâu?",
             "Dạ, đây là mức mục tiêu tính toán dựa trên kịch bản sử dụng thực tế tại khu tự học hoặc phòng họp: thông thường cả 6 khu vực đèn và quạt đều bật 100% công suất dù chỉ có 2–3 khu vực có người ngồi. Khi hệ thống chỉ cấp điện cho 2–3 vùng có người và giảm tốc độ quạt theo mật độ người + nhiệt độ, lượng điện tiêu thụ giảm trực tiếp 40%–60%. Trong Web Dashboard, nhóm cũng lập trình công thức tính số Watt tiết kiệm theo thời gian thực để sau này lắp đo đạc thực tế tại trường THPT Nguyễn Hữu Tiến."),
            ("Câu 7: Camera gắn trên trần bị nghiêng góc làm mặt bàn bị méo hình thang thì hệ thống làm sao chia đúng 6 ô?",
             "Dạ, nhóm giải quyết bằng thuật toán Biến đổi phối cảnh 2D (Perspective Transform). Người dùng chỉ cần mở trang /calibrate trên Web, bấm chuột vào đúng 4 góc của mặt bàn/phòng học. Hệ thống tự tính ma trận biến đổi để 'nắn phẳng' hình ảnh nghiêng thành một mặt phẳng hình chữ nhật chuẩn 600×400 pixel, rồi chia đều thành lưới 3×2 gồm 6 ô chính xác."),
        ]),
        ("Nhóm 3: Bảo mật & Quyền riêng tư", [
            ("Câu 8: Lắp camera trong phòng học hoặc nhà ở có làm lộ hình ảnh riêng tư của học sinh và gia đình không?",
             "Dạ, đây chính là điểm mạnh lớn nhất của Edge AI cục bộ so với AI Cloud: (1) 100% hình ảnh xử lý ngay trên Raspberry Pi tại chỗ, tuyệt đối không gửi video lên Internet hay đám mây; (2) Không lưu trữ ảnh/video: khung hình chỉ nằm tạm trong RAM khoảng 0,1 giây để đếm người rồi bị ghi đè xóa ngay, không lưu vào thẻ nhớ; (3) Không nhận diện khuôn mặt: AI chỉ nhận biết 'có người hay không' để bật tắt điện."),
        ]),
        ("Nhóm 4: Câu hỏi phản biện nâng cao (So sánh, Thực tế & Độ bền)", [
            ("Câu 9: Tại sao không dùng cảm biến radar sóng milimet (mmWave) — loại cũng phát hiện được người ngồi yên — mà lại dùng Camera?",
             "Dạ, cảm biến mmWave phát hiện được người ngồi yên nhưng khó phân chia chính xác 6 vùng tọa độ độc lập chỉ bằng 1 cảm biến cho cả phòng lớn và giá thành cao hơn. Trong khi đó, chỉ cần 1 Camera ESP32-S3 gắn trần kết hợp biến đổi phối cảnh 2D là bao quát được cả phòng, chia chính xác từng ô và dễ mở rộng tính năng đếm người, theo dõi hướng di chuyển."),
            ("Câu 10: Nếu trong phòng có đông người hoặc một bạn đứng che khuất bạn ngồi phía sau thì AI có đếm thiếu hoặc tắt nhầm đèn không?",
             "Dạ, vì camera được gắn trên trần nhà nhìn từ trên cao xuống nên hạn chế tối đa việc người này che khuất người kia như góc nhìn ngang. Đồng thời AI lấy điểm neo ở vị trí chân người dùng để xác định đúng ô, kết hợp thời gian giữ trễ 3 giây nên nếu có che khuất thoáng qua, đèn vẫn không bị tắt nhầm."),
            ("Câu 11: Khi phòng tối om (tất cả đèn đã tắt hết), camera thường không có hồng ngoại thì làm sao nhìn thấy người bước vào để bật đèn?",
             "Dạ, trên mô hình sa bàn hiện tại dùng ánh sáng môi trường. Khi triển khai thực tế vào ban đêm trong phòng kín, nhóm có 2 phương án rất đơn giản: (1) Giữ 1 đèn dẫn hướng công suất cực nhỏ ở cửa ra vào, hoặc (2) Bổ sung mắt LED hồng ngoại (IR) / camera hỗ trợ nhìn đêm để AI vẫn nhận diện được dáng người trong bóng tối."),
            ("Câu 12: Raspberry Pi chạy AI liên tục cả ngày có bị nóng, treo máy hoặc tốn điện hơn lượng điện tiết kiệm được không?",
             "Dạ không ạ. Công suất của Raspberry Pi 4 chỉ khoảng 5W–7W, rất nhỏ so với hàng trăm Watt đèn và quạt của cả một phòng học, nên lượng điện tiết kiệm được vẫn vượt xa điện nuôi mạch. Trên sơ đồ phần cứng nhóm cũng gắn quạt tản nhiệt riêng cho Raspberry Pi, tối ưu AI bằng OpenVINO để giảm tải CPU và dùng dịch vụ hệ thống (systemd) tự khởi động lại nếu có sự cố."),
            ("Câu 13: Cảm biến DHT11 có chu kỳ đọc chậm và sai số ±2°C, tại sao không dùng loại chính xác hơn như DHT22 hay SHT30?",
             "Dạ, ở giai đoạn mô hình thử nghiệm, nhóm chọn DHT11 vì giá thành rẻ, dễ tiếp cận cho học sinh và nhiệt độ phòng thay đổi chậm nên chu kỳ đọc 2,5 giây là đủ để điều chỉnh tốc độ quạt mượt mà. Phần mềm đã tách riêng module cảm biến (dht_sensor.py), nên khi thương mại hóa chỉ cần thay sang DHT22 hoặc SHT30 mà không phải viết lại code chính."),
            ("Câu 14: Nếu có người ngồi trong phòng nhưng trời đang mát hoặc lạnh (ví dụ 20°C–22°C), quạt có tự bật gây lạnh không?",
             "Dạ, trong công thức điều tốc quạt (40 + (Nhiệt độ - 25) × 5 + Số người × 10), khi nhiệt độ giảm xuống dưới 25°C thì tốc độ quạt tự động giảm dần. Khi lắp ở nơi có khí hậu lạnh, nhóm chỉ cần chỉnh thêm ngưỡng nhiệt độ tắt quạt (ví dụ dưới 24°C là 0%) ngay trong file cấu hình config.py."),
            ("Câu 15: Trong PDF nhóm ghi 'Giai đoạn ý tưởng', còn trong slide ghi 'Đã có mô hình mô phỏng' — thực tế nhóm đã làm tới đâu rồi?",
             "Dạ, nhóm xin báo cáo trung thực: nhóm đã hoàn thiện thiết kế giải pháp, sơ đồ nguyên lý, phần mềm Python hoàn chỉnh (chạy được cả chế độ giả lập trên máy tính lẫn trên Raspberry Pi) và đã thử nghiệm thành công từng khối trên mô hình sa bàn (ESP32-S3 phát video IP nội bộ, đóng/ngắt 6 cụm LED qua GPIO và điều tốc quạt PWM qua L298N). Hiện nhóm tiếp tục hoàn thiện bo mạch PCB nguyên khối để đưa vào thử nghiệm thực tế tại phòng học trường THPT Nguyễn Hữu Tiến."),
        ]),
    ]

    for g_title, qas in qa_groups:
        add_heading_styled(doc, g_title, size=13.5, color=TEAL, space_before=12, space_after=6)
        for q, a in qas:
            add_body(doc, q, size=12, bold_prefix="❓ ", space_after=3)
            add_body(doc, a, size=11.5, bold_prefix="Trả lời: ", space_after=8)

    out_path = "Kich_Ban_Thuyet_Trinh_va_QA_EcoZone_AI.docx"
    doc.save(out_path)
    print(f"Đã tạo thành công file Word: {out_path}")


if __name__ == "__main__":
    main()
