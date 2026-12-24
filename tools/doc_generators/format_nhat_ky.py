#!/usr/bin/env python3
"""
Tối ưu khoảng trống trên các trang cho file Word hiện tại
(HS357_Nhat_Ky_Hoan_Thien_San_Pham_EcoZone.docx):
- KHÔNG thay đổi bất kỳ nội dung chữ, bảng, mục lục hay trang bìa nào của file hiện tại.
- Chỉ điều chỉnh khoảng trống giữa các trang:
  + Xóa các đoạn trống & ngắt trang thừa trong phần nội dung.
  + Thu gọn chiều cao tối đa của ảnh xuống ~5.2 cm (giữ nguyên tỷ lệ) để ảnh vừa khít, không bị đẩy sang trang sau gây trống trang.
  + Thu gọn nhẹ lề trang nội dung (Trên/Dưới 1.5 cm, Trái 2.2 cm, Phải 1.6 cm) & giãn dòng hợp lý (1.06x) để dồn nội dung kín trang.
  + Bật tự động cập nhật số trang Mục lục khi mở Word (updateFields).
"""

import glob
import os
import re
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET

NAMESPACES = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "v": "urn:schemas-microsoft-com:vml",
}
for prefix, uri in NAMESPACES.items():
    ET.register_namespace(prefix, uri)

W = f"{{{NAMESPACES['w']}}}"
WP = f"{{{NAMESPACES['wp']}}}"
A = f"{{{NAMESPACES['a']}}}"


def get_p_text(p_elem) -> str:
    return "".join(t.text or "" for t in p_elem.iter(f"{W}t")).strip()


def has_drawing(p_elem) -> bool:
    return (
        p_elem.find(f".//{W}drawing") is not None
        or p_elem.find(f".//{W}pict") is not None
    )


def has_sect_pr(p_elem) -> bool:
    ppr = p_elem.find(f"{W}pPr")
    return ppr is not None and ppr.find(f"{W}sectPr") is not None


def set_p_spacing_compact(p_elem, before=0, after=40, line=255, keep_next=None):
    ppr = p_elem.find(f"{W}pPr")
    if ppr is None:
        ppr = ET.Element(f"{W}pPr")
        p_elem.insert(0, ppr)

    # Xóa pageBreakBefore nếu có
    pb = ppr.find(f"{W}pageBreakBefore")
    if pb is not None:
        ppr.remove(pb)

    spc = ppr.find(f"{W}spacing")
    if spc is None:
        spc = ET.SubElement(ppr, f"{W}spacing")
    spc.set(f"{W}before", str(before))
    spc.set(f"{W}after", str(after))
    spc.set(f"{W}line", str(line))
    spc.set(f"{W}lineRule", "auto")

    if keep_next is True:
        if ppr.find(f"{W}keepNext") is None:
            ET.SubElement(ppr, f"{W}keepNext")
    elif keep_next is False:
        kn = ppr.find(f"{W}keepNext")
        if kn is not None:
            ppr.remove(kn)


def resize_images_in_paragraph(p_elem, max_height_emu=1872000):
    """Thu gọn chiều cao tối đa ảnh xuống ~5.2 cm (1,872,000 EMU), giữ nguyên tỷ lệ."""
    for ext in list(p_elem.iter(f"{WP}extent")) + list(p_elem.iter(f"{A}ext")):
        cx_str = ext.get("cx")
        cy_str = ext.get("cy")
        if cx_str and cy_str:
            cx = int(cx_str)
            cy = int(cy_str)
            if cy > max_height_emu and cy > 0:
                ratio = max_height_emu / float(cy)
                ext.set("cx", str(int(cx * ratio)))
                ext.set("cy", str(max_height_emu))


def compact_table(tbl_elem):
    """Thu gọn khoảng cách trong các ô bảng để bảng nằm gọn, không đẩy trang trống."""
    for tr in tbl_elem.findall(f"{W}tr"):
        for tc in tr.findall(f"{W}tc"):
            for p in tc.findall(f"{W}p"):
                set_p_spacing_compact(p, before=20, after=20, line=230)


def process_in_place(input_path: str):
    # Tạo bản sao lưu trước khi tối ưu khoảng trống (ghi đè bản backup cũ nếu cần giữ trạng thái hiện tại)
    pre_compact_backup = input_path.replace(".docx", "_pre_compact_backup.docx")
    shutil.copy2(input_path, pre_compact_backup)
    print(f"Đã lưu bản dự phòng trước khi chỉnh: {pre_compact_backup}")

    temp_zip = input_path + ".tmp.zip"

    with zipfile.ZipFile(input_path, "r") as zin:
        doc_xml_bytes = zin.read("word/document.xml")
        doc_root = ET.fromstring(doc_xml_bytes)
        body = doc_root.find(f"{W}body")

        in_cover = True
        for child in list(body):
            if child.tag == f"{W}sectPr":
                # Lề gọn cho phần nội dung (Trên/Dưới 1.5 cm, Trái 2.2 cm, Phải 1.6 cm)
                pg_mar = child.find(f"{W}pgMar")
                if pg_mar is not None:
                    pg_mar.set(f"{W}top", "850")     # 1.5 cm
                    pg_mar.set(f"{W}bottom", "850")  # 1.5 cm
                    pg_mar.set(f"{W}left", "1247")   # 2.2 cm
                    pg_mar.set(f"{W}right", "907")   # 1.6 cm
                continue

            if child.tag == f"{W}p":
                txt = get_p_text(child)
                if has_sect_pr(child):
                    # Kết thúc Trang Bìa (Section 1) — giữ nguyên hoàn toàn Trang Bìa
                    in_cover = False
                    continue

                if in_cover and (txt.startswith("MỤC LỤC") or re.match(r"^1\.\s*MỤC TIÊU", txt)):
                    in_cover = False

                if in_cover:
                    # Giữ nguyên 100% Trang Bìa
                    continue

                has_img = has_drawing(child)

                # Xóa đoạn trống thừa trong phần nội dung
                if not txt and not has_img:
                    body.remove(child)
                    continue

                # Xóa ngắt trang thủ công thừa trong phần nội dung
                for r_el in child.findall(f"{W}r"):
                    for br in list(r_el.findall(f"{W}br")):
                        if br.get(f"{W}type") == "page":
                            r_el.remove(br)

                if has_img:
                    resize_images_in_paragraph(child, max_height_emu=1872000)
                    set_p_spacing_compact(child, before=40, after=20, line=240, keep_next=True)
                elif re.match(r"^Hình\s+\d+:", txt):
                    set_p_spacing_compact(child, before=0, after=50, line=240, keep_next=False)
                elif re.match(r"^(?:[1-6]\.|MỤC LỤC)", txt):
                    set_p_spacing_compact(child, before=110, after=50, line=255, keep_next=True)
                elif re.match(r"^(3\.[123]\.|Bảng\s+\d+:)", txt):
                    set_p_spacing_compact(child, before=80, after=40, line=255, keep_next=True)
                else:
                    set_p_spacing_compact(child, before=0, after=40, line=255, keep_next=False)

            elif child.tag == f"{W}tbl":
                if not in_cover:
                    compact_table(child)

        # Bật tự động cập nhật các trường số trang (Mục lục) trong word/settings.xml nếu có
        settings_bytes = None
        if "word/settings.xml" in zin.namelist():
            s_root = ET.fromstring(zin.read("word/settings.xml"))
            if s_root.find(f"{W}updateFields") is None:
                uf = ET.SubElement(s_root, f"{W}updateFields")
                uf.set(f"{W}val", "true")
            settings_bytes = ET.tostring(s_root, encoding="utf-8", xml_declaration=True)

        with zipfile.ZipFile(temp_zip, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "word/document.xml":
                    zout.writestr(item, ET.tostring(doc_root, encoding="utf-8", xml_declaration=True))
                elif item.filename == "word/settings.xml" and settings_bytes is not None:
                    zout.writestr(item, settings_bytes)
                else:
                    zout.writestr(item, zin.read(item.filename))

    shutil.move(temp_zip, input_path)
    print(f"Đã cập nhật trực tiếp file (giữ nguyên 100% nội dung): {input_path}")


def find_target_docx() -> str:
    if len(sys.argv) > 1:
        return os.path.abspath(sys.argv[1])

    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = glob.glob(os.path.join(base_dir, "**", "*.docx"), recursive=True)
    ignore_names = {"EcoZone_AI_Noi_Dung_Thuyet_Trinh.docx"}
    valid = [
        p for p in candidates
        if os.path.basename(p) not in ignore_names
        and not os.path.basename(p).startswith("~$")
        and not p.endswith("_backup.docx")
    ]
    if not valid:
        raise FileNotFoundError(f"Không tìm thấy file .docx Nhật ký nào trong {base_dir}.")
    for p in valid:
        name = os.path.basename(p).lower()
        if any(k in name for k in ("hs357", "nhat", "nhật", "ky", "ký")):
            return p
    return valid[0]


if __name__ == "__main__":
    target = find_target_docx()
    print(f"Đang xử lý trực tiếp trên file: {target}")
    process_in_place(target)
