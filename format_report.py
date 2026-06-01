# -*- coding: utf-8 -*-
"""
Script to generate a professionally formatted docx report for the 2PC Presumed Abort project.
This replaces the original report with better formatting, diagrams, and calculations.
"""

import sys
sys.stdout.reconfigure(encoding='utf-8')

from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

# ─── Color Palette ───────────────────────────────────────────────────────────
C_DARK_BLUE  = RGBColor(0x1A, 0x23, 0x7E)   # Dark navy for headings
C_MID_BLUE   = RGBColor(0x28, 0x4D, 0x9C)   # Mid-blue for sub-headings
C_ACCENT     = RGBColor(0x26, 0x60, 0xC5)   # Accent blue
C_LIGHT_BLUE = RGBColor(0xD6, 0xE4, 0xF0)   # Light blue for shading
C_GREEN      = RGBColor(0x10, 0xB9, 0x81)   # Success green
C_RED        = RGBColor(0xEF, 0x44, 0x44)   # Danger red
C_ORANGE     = RGBColor(0xF5, 0x9E, 0x0B)   # Warning orange
C_CODE_BG    = RGBColor(0xF1, 0xF5, 0xF9)   # Code background
C_CODE_FG    = RGBColor(0x1E, 0x29, 0x3B)   # Code text
C_WHITE      = RGBColor(0xFF, 0xFF, 0xFF)
C_LIGHT_GRAY = RGBColor(0xF3, 0xF4, 0xF6)


# ─── Helper Functions ────────────────────────────────────────────────────────

def set_cell_bg(cell, hex_color):
    """Set table cell background color (hex string without #)."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    tcPr.append(shd)


def set_cell_border(cell, **kwargs):
    """Set cell borders."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement('w:tcBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        if edge in kwargs:
            tag = OxmlElement(f'w:{edge}')
            tag.set(qn('w:val'), kwargs[edge].get('val', 'single'))
            tag.set(qn('w:sz'), str(kwargs[edge].get('sz', 4)))
            tag.set(qn('w:color'), kwargs[edge].get('color', '000000'))
            tcBorders.append(tag)
    tcPr.append(tcBorders)


def add_horizontal_line(doc, color="1A237E", thickness=12):
    """Add a colored horizontal rule paragraph."""
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), str(thickness))
    bottom.set(qn('w:color'), color)
    pBdr.append(bottom)
    pPr.append(pBdr)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(6)
    return p


def set_heading_style(paragraph, level, text, color=None):
    """Apply heading style with custom color."""
    run = paragraph.runs[0] if paragraph.runs else paragraph.add_run(text)
    if not paragraph.runs:
        run.text = text
    else:
        run.text = text
    if color:
        run.font.color.rgb = color
    return run


def add_code_block(doc, code_text, title=""):
    """Add a code block with light gray background."""
    if title:
        p = doc.add_paragraph()
        run = p.add_run(title)
        run.bold = True
        run.font.size = Pt(10)
        run.font.color.rgb = C_ACCENT

    for line in code_text.strip().split('\n'):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.5)
        run = p.add_run(line)
        run.font.name = 'JetBrains Mono'
        run.font.size = Pt(9)
        run.font.color.rgb = C_CODE_FG
        set_paragraph_shading(p, "F1F5F9")
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after  = Pt(0)


def set_paragraph_shading(paragraph, hex_color):
    """Add background shading to a paragraph."""
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    pPr.append(shd)


def add_formula(doc, formula, description=""):
    """Add a formula in a styled box."""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent  = Cm(1)
    p.paragraph_format.right_indent = Cm(1)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after  = Pt(4)
    run = p.add_run(formula)
    run.font.name = 'Cambria Math'
    run.font.size = Pt(12)
    run.bold = True
    run.font.color.rgb = C_MID_BLUE
    set_paragraph_shading(p, "D6E4F0")
    if description:
        p2 = doc.add_paragraph(description)
        p2.paragraph_format.left_indent = Cm(1)
        r2 = p2.runs[0]
        r2.font.size = Pt(9)
        r2.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)
        r2.italic = True


def add_bullet(doc, text, level=0, color=None, bold_prefix=None):
    """Add a bullet point with optional bold prefix."""
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.left_indent = Cm(0.5 + level * 0.5)
    if bold_prefix:
        run = p.add_run(bold_prefix)
        run.bold = True
        run.font.size = Pt(11)
        if color:
            run.font.color.rgb = color
        run2 = p.add_run(text)
        run2.font.size = Pt(11)
    else:
        run = p.add_run(text)
        run.font.size = Pt(11)
        if color:
            run.font.color.rgb = color
    return p


def add_numbered(doc, text, num=None):
    """Add a numbered list item."""
    p = doc.add_paragraph(style='List Number')
    p.paragraph_format.left_indent = Cm(0.5)
    run = p.add_run(text)
    run.font.size = Pt(11)
    return p


def add_info_box(doc, title, content_lines, bg_color="D6E4F0", title_color=None):
    """Add an info/note box."""
    p_title = doc.add_paragraph()
    p_title.paragraph_format.left_indent  = Cm(0.3)
    p_title.paragraph_format.right_indent = Cm(0.3)
    p_title.paragraph_format.space_before = Pt(4)
    p_title.paragraph_format.space_after  = Pt(2)
    r = p_title.add_run(f"  {title}")
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = title_color or C_ACCENT
    set_paragraph_shading(p_title, bg_color)

    for line in content_lines:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent  = Cm(0.5)
        p.paragraph_format.right_indent = Cm(0.3)
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after  = Pt(1)
        run = p.add_run(f"  {line}")
        run.font.size = Pt(10.5)
        set_paragraph_shading(p, bg_color)


def add_page_break(doc):
    doc.add_page_break()


# ─── Section Builders ─────────────────────────────────────────────────────────

def build_title_page(doc):
    """Build professional title page."""
    # Top spacer
    for _ in range(4):
        doc.add_paragraph()

    # Institution banner
    p_uni = doc.add_paragraph()
    p_uni.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_uni.add_run("TRƯỜNG ĐẠI HỌC BÁCH KHOA - ĐẠI HỌC QUỐC GIA TP.HCM")
    r.bold = True
    r.font.size = Pt(13)
    r.font.color.rgb = C_WHITE
    set_paragraph_shading(p_uni, "1A237E")
    p_uni.paragraph_format.space_before = Pt(8)
    p_uni.paragraph_format.space_after  = Pt(8)

    doc.add_paragraph()

    # Report type
    p_type = doc.add_paragraph()
    p_type.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_type.add_run("BÁO CÁO ĐỒ ÁN MÔN HỌC")
    r.bold = True
    r.font.size = Pt(16)
    r.font.color.rgb = C_MID_BLUE

    # Course name
    p_course = doc.add_paragraph()
    p_course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_course.add_run("HỆ THỐNG CƠ SỞ DỮ LIỆU PHÂN TÁN")
    r.bold = True
    r.font.size = Pt(18)
    r.font.color.rgb = C_DARK_BLUE

    # Sub title
    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_sub.add_run("Giao thức Two-Phase Commit (2PC)")
    r.bold = True
    r.font.size = Pt(15)
    r.font.color.rgb = C_ACCENT

    p_sub2 = doc.add_paragraph()
    p_sub2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_sub2.add_run("và Kỹ thuật Presumed Abort")
    r.bold = True
    r.font.size = Pt(15)
    r.font.color.rgb = C_ACCENT

    add_horizontal_line(doc, "2660C5", 16)

    # Topic badge
    p_topic = doc.add_paragraph()
    p_topic.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_topic.add_run("Chủ đề: #32 — Transaction Processing & Recovery")
    r.font.size = Pt(12)
    r.font.color.rgb = C_ORANGE
    r.italic = True

    doc.add_paragraph()

    # Project info table
    table = doc.add_table(rows=6, cols=2)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    info_data = [
        ("Mã số đề tài", "#32 — Category 3"),
        ("Tên đề tài",   "Hệ thống CSDL phân tán với 2PC Presumed Abort"),
        ("Ngôn ngữ",     "Python 3.13"),
        ("Framework",    "Flask, SQLite3"),
        ("Sinh viên",    "N23DCCN154"),
        ("Ngày nộp",     "19/05/2026"),
    ]

    for i, (label, value) in enumerate(info_data):
        row = table.rows[i]
        # Label cell
        cell_l = row.cells[0]
        cell_l.width = Cm(5)
        set_cell_bg(cell_l, "D6E4F0")
        p = cell_l.paragraphs[0]
        r = p.add_run(label)
        r.bold = True
        r.font.size = Pt(11)
        r.font.color.rgb = C_DARK_BLUE
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

        # Value cell
        cell_r = row.cells[1]
        p2 = cell_r.paragraphs[0]
        r2 = p2.add_run(value)
        r2.font.size = Pt(11)
        if i == 0:
            r2.bold = True
            r2.font.color.rgb = C_ACCENT

    doc.add_paragraph()
    doc.add_paragraph()

    # Footer note
    p_foot = doc.add_paragraph()
    p_foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_foot.add_run("TP.HCM, ngày 19 tháng 05 năm 2026")
    r.font.size = Pt(11)
    r.italic = True

    add_page_break(doc)


def build_table_of_contents(doc):
    """Build table of contents."""
    p = doc.add_paragraph()
    r = p.add_run("MỤC LỤC")
    r.bold = True
    r.font.size = Pt(16)
    r.font.color.rgb = C_DARK_BLUE
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_horizontal_line(doc, "1A237E", 12)

    toc_items = [
        ("1", "Giới thiệu đề tài", "3"),
        ("2", "Tổng quan bài toán", "4"),
        ("3", "Cơ sở lý thuyết", "5"),
        ("4", "Thiết kế hệ thống", "8"),
        ("5", "Cài đặt và triển khai", "11"),
        ("6", "Kết quả thực nghiệm", "13"),
        ("7", "Kết luận và hướng phát triển", "15"),
        ("8", "Tài liệu tham khảo", "16"),
    ]

    for num, title, page in toc_items:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after  = Pt(3)
        r = p.add_run(f"{num}.  {title}")
        r.font.size = Pt(12)
        if num in ["1","2","3","4","5","6","7","8"]:
            r.bold = True
            r.font.color.rgb = C_MID_BLUE
        # Add dots
        r2 = p.add_run(f"  {'.' * (60 - len(num) - len(title) - 4)}  {page}")
        r2.font.size = Pt(11)

    add_page_break(doc)


# ─── Section 1: Giới thiệu ─────────────────────────────────────────────────

def build_section1(doc):
    p = doc.add_heading("1. Giới thiệu đề tài", level=1)
    p.runs[0].font.color.rgb = C_DARK_BLUE
    add_horizontal_line(doc, "1A237E", 8)

    p = doc.add_paragraph(
        "Đồ án này trình bày việc xây dựng một hệ thống cơ sở dữ liệu phân tán "
        "(Distributed Database System) sử dụng giao thức Two-Phase Commit (2PC) "
        "với kỹ thuật tối ưu hóa Presumed Abort. Hệ thống được minh họa thông qua "
        "ứng dụng thực tế: quy trình thanh toán trực tuyến (e-commerce checkout)."
    )
    p.paragraph_format.space_after = Pt(8)

    # 1.1
    doc.add_heading("1.1. Thông tin đề tài", level=2).runs[0].font.color.rgb = C_MID_BLUE

    # 1.2
    doc.add_heading("1.2. Mục tiêu của đề tài", level=2).runs[0].font.color.rgb = C_MID_BLUE
    add_bullet(doc, "Hiểu và implement giao thức Two-Phase Commit (2PC) để đảm bảo tính nguyên tử (atomicity) trong giao dịch phân tán.")
    add_bullet(doc, "Áp dụng kỹ thuật Presumed Abort để tối ưu hóa số lượng thao tác ghi log, giảm 50% I/O cho các giao dịch bị hủy.")
    add_bullet(doc, "Xây dựng hệ thống phân tán thực tế với 3 database sites (Order, Inventory, Payment).")
    add_bullet(doc, "Sử dụng dữ liệu thật từ Brazilian E-Commerce Dataset (Olist) để demo.")
    doc.add_paragraph()

    # 1.3
    doc.add_heading("1.3. Phạm vi đề tài", level=2).runs[0].font.color.rgb = C_MID_BLUE
    doc.add_paragraph(
        "Đề tài tập trung vào việc nghiên cứu và triển khai giao thức 2PC trong môi trường "
        "mô phỏng local. Hệ thống gồm 1 Coordinator và 3 Database Sites chạy trên localhost, "
        "sử dụng SQLite làm cơ sở dữ liệu."
    )
    doc.add_paragraph()


# ─── Section 2: Tổng quan bài toán ───────────────────────────────────────────

def build_section2(doc):
    doc.add_heading("2. Tổng quan bài toán", level=1).runs[0].font.color.rgb = C_DARK_BLUE
    add_horizontal_line(doc, "1A237E", 8)

    doc.add_heading("2.1. Bài toán thực tế", level=2).runs[0].font.color.rgb = C_MID_BLUE
    doc.add_paragraph(
        "Trong các hệ thống thương mại điện tử, khi khách hàng thực hiện đặt hàng, "
        "hệ thống cần thực hiện đồng thời nhiều thao tác trên các cơ sở dữ liệu khác nhau:"
    )
    add_numbered(doc, "Tạo đơn hàng (Order Database)")
    add_numbered(doc, "Giữ sản phẩm trong kho (Inventory Database)")
    add_numbered(doc, "Xử lý thanh toán (Payment Database)")
    doc.add_paragraph()

    doc.add_heading("2.2. Vấn đề đặt ra", level=2).runs[0].font.color.rgb = C_MID_BLUE
    doc.add_paragraph(
        "Nếu một trong các thao tác trên thất bại (ví dụ: thanh toán không thành công) "
        "trong khi các thao tác khác đã thực hiện xong, hệ thống sẽ rơi vào trạng thái "
        "không nhất quán (inconsistent state)."
    )
    add_info_box(
        doc, "⚠ Ví dụ thực tế:",
        [
            "Khách đặt mua iPhone → Đơn hàng đã tạo thành công",
            "→ Kho hàng đã trừ (-1 sản phẩm)",
            "→ Thanh toán THẤT BẠI (thẻ hết hạn)",
            "→ Kết quả: Đơn hàng treo lủng lẳng! Dữ liệu không nhất quán."
        ],
        bg_color="FFF3CD",
        title_color=C_ORANGE
    )
    doc.add_paragraph()

    doc.add_heading("2.3. Giải pháp đề xuất", level=2).runs[0].font.color.rgb = C_MID_BLUE
    doc.add_paragraph(
        "Giao thức Two-Phase Commit (2PC) được sử dụng để đảm bảo tính nguyên tử: "
        "tất cả các thao tác trong giao dịch phân tán phải cùng thành công (COMMIT) "
        "hoặc cùng thất bại (ABORT). Không có trạng thái \"nửa vời\"."
    )

    doc.add_heading("2.4. Tính cấp thiết", level=2).runs[0].font.color.rgb = C_MID_BLUE
    doc.add_paragraph(
        "Trong môi trường phân tán, giao dịch có thể thất bại do nhiều nguyên nhân: "
        "lỗi mạng, server crash, deadlock, hoặc violate constraint. Do đó, cần có cơ chế "
        "đảm bảo tính nhất quán và khả năng phục hồi cho hệ thống."
    )
    doc.add_paragraph()


# ─── Section 3: Cơ sở lý thuyết ───────────────────────────────────────────────

def build_section3(doc):
    doc.add_heading("3. Cơ sở lý thuyết", level=1).runs[0].font.color.rgb = C_DARK_BLUE
    add_horizontal_line(doc, "1A237E", 8)

    # 3.1 2PC
    doc.add_heading("3.1. Giao thức Two-Phase Commit (2PC)", level=2).runs[0].font.color.rgb = C_MID_BLUE
    doc.add_paragraph(
        "Two-Phase Commit là giao thức phổ biến nhất để đảm bảo tính nguyên tử "
        "trong hệ thống cơ sở dữ liệu phân tán. Giao thức gồm 2 giai đoạn:"
    )

    # Phase table
    table = doc.add_table(rows=3, cols=3)
    table.style = 'Table Grid'
    headers = ["Giai đoạn", "Hành động", "Nội dung"]
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        set_cell_bg(cell, "1A237E")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(11)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    phase_data = [
        ("Phase 1", "Vote (Bỏ phiếu)",
         "Coordinator gửi PREPARE → Sites vote YES/NO → Data được lock"),
        ("Phase 2", "Decision (Quyết định)",
         "ALL YES → COMMIT | ANY NO → ABORT → Sites apply/rollback"),
    ]
    for row_idx, (phase, action, content) in enumerate(phase_data, start=1):
        row = table.rows[row_idx]
        for col_idx, text in enumerate([phase, action, content]):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(10.5)
            if col_idx == 0:
                r.bold = True
                r.font.color.rgb = C_MID_BLUE
    doc.add_paragraph()

    # 3.2 Presumed Abort
    doc.add_heading("3.2. Kỹ thuật Presumed Abort", level=2).runs[0].font.color.rgb = C_MID_BLUE
    add_info_box(
        doc, "📌 Nguyên tắc cốt lõi:",
        [
            "\"Nếu trong quá trình phục hồi không tìm thấy COMMIT log,",
            "coi như giao dịch đã bị ABORT.\""
        ],
        bg_color="D6E4F0",
        title_color=C_ACCENT
    )
    doc.add_paragraph()

    doc.add_paragraph("Ý nghĩa của Presumed Abort:")
    add_bullet(doc, "COMMIT: Vẫn ghi COMMIT log (bắt buộc)", bold_prefix="✓ ")
    add_bullet(doc, "ABORT: KHÔNG cần ghi ABORT log (tối ưu hóa)", bold_prefix="⚡ ", color=C_GREEN)
    add_bullet(doc, "Giảm 50% số lần ghi log cho các giao dịch bị hủy", bold_prefix="📉 ")
    add_bullet(doc, "Giảm 100% force-sync operations cho ABORT", bold_prefix="💾 ", color=C_GREEN)
    doc.add_paragraph()

    # 3.3 So sánh
    doc.add_heading("3.3. So sánh Basic 2PC và Presumed Abort", level=2).runs[0].font.color.rgb = C_MID_BLUE

    table2 = doc.add_table(rows=5, cols=4)
    table2.style = 'Table Grid'
    headers2 = ["Tiêu chí", "Basic 2PC", "Presumed Abort", "Cải thiện"]
    for i, h in enumerate(headers2):
        cell = table2.rows[0].cells[i]
        set_cell_bg(cell, "1A237E")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10.5)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    comp_data = [
        ("COMMIT log writes", "2 lần", "2 lần", "Tương đương"),
        ("ABORT log writes",  "2 lần", "1 lần",  "↓ 50% ✓"),
        ("ABORT force-syncs", "1 lần", "0 lần",  "↓ 100% ✓"),
        ("Khả năng phục hồi", "Đầy đủ", "Đầy đủ (tương đương)", "Tương đương"),
    ]
    for row_idx, row_data in enumerate(comp_data, start=1):
        row = table2.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(10.5)
            if col_idx == 0:
                r.bold = True
            if "✓" in text:
                r.font.color.rgb = C_GREEN
                r.bold = True
    doc.add_paragraph()

    # 3.4 Điều kiện áp dụng
    doc.add_heading("3.4. Điều kiện áp dụng Presumed Abort", level=2).runs[0].font.color.rgb = C_MID_BLUE
    add_bullet(doc, "Tỷ lệ giao dịch thành công (COMMIT) > thất bại (ABORT).")
    add_bullet(doc, "Hệ thống e-commerce: thường 70-80% đơn hàng thành công.")
    add_bullet(doc, "Muốn giảm I/O cho trường hợp abort.")
    add_bullet(doc, "Ứng dụng chấp nhận trade-off: bỏ qua ghi log để tăng performance.")
    doc.add_paragraph()

    # 3.5 Công thức tính toán
    doc.add_heading("3.5. Công thức tính toán hiệu năng", level=2).runs[0].font.color.rgb = C_MID_BLUE

    add_formula(
        doc,
        "Số lần ghi log trung bình = (C_COMMIT × 2 + C_ABORT × 1) / (C_COMMIT + C_ABORT)",
        "Trong đó: C_COMMIT = số giao dịch thành công, C_ABORT = số giao dịch thất bại"
    )
    doc.add_paragraph()

    # Formula table
    table3 = doc.add_table(rows=6, cols=4)
    table3.style = 'Table Grid'
    for i, h in enumerate(["Kịch bản", "Công thức", "Kết quả", "Ghi chú"]):
        cell = table3.rows[0].cells[i]
        set_cell_bg(cell, "1A237E")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    formulas = [
        ("Tất cả COMMIT\n(Basic 2PC)",
         "N × 2",
         "2N log writes",
         "Mỗi giao dịch ghi 2 log"),
        ("Tất cả ABORT\n(Basic 2PC)",
         "N × 2",
         "2N log writes",
         "Mỗi giao dịch ghi PREPARE + ABORT"),
        ("Tất cả COMMIT\n(Presumed Abort)",
         "N × 2",
         "2N log writes",
         "Giống Basic 2PC (COMMIT log bắt buộc)"),
        ("Tất cả ABORT\n(Presumed Abort)",
         "N × 1",
         "N log writes",
         "⚡ Chỉ ghi PREPARE, bỏ qua ABORT"),
        ("Mixed (70% C, 30% A)\nPresumed Abort",
         "(0.7N×2 + 0.3N×1)/N",
         "1.7 log writes/Tx",
         "Tiết kiệm 15% so với Basic 2PC"),
    ]
    for row_idx, (scenario, formula, result, note) in enumerate(formulas, start=1):
        row = table3.rows[row_idx]
        for col_idx, text in enumerate([scenario, formula, result, note]):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(9.5)
            if col_idx == 0:
                r.bold = True
            if "⚡" in text or "Tiết kiệm" in text:
                r.font.color.rgb = C_GREEN

    doc.add_paragraph()

    # Savings formula
    add_info_box(
        doc, "📐 Công thức tính % tiết kiệm I/O:",
        [
            "  Savings(%)  =  (A_ABORT × 1) / (N_COMMIT × 2 + N_ABORT × 2)  × 100%",
            "  Trong đó: A_ABORT = số giao dịch ABORT, N_COMMIT = số giao dịch COMMIT",
            "  Ví dụ: 10 COMMIT + 10 ABORT → Savings = 10/(20+20) × 100% = 25%",
        ],
        bg_color="E8F5E9",
        title_color=C_GREEN
    )
    doc.add_paragraph()

    add_page_break(doc)


# ─── Section 4: Thiết kế hệ thống ─────────────────────────────────────────────

def build_section4(doc):
    doc.add_heading("4. Thiết kế hệ thống", level=1).runs[0].font.color.rgb = C_DARK_BLUE
    add_horizontal_line(doc, "1A237E", 8)

    doc.add_heading("4.1. Kiến trúc tổng quan", level=2).runs[0].font.color.rgb = C_MID_BLUE
    doc.add_paragraph(
        "Hệ thống gồm 4 thành phần chính: 1 Coordinator và 3 Database Sites. "
        "Các sites giao tiếp với nhau thông qua HTTP/REST API."
    )
    doc.add_paragraph()

    # Architecture diagram using table
    arch_table = doc.add_table(rows=1, cols=1)
    arch_table.style = 'Table Grid'
    arch_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = arch_table.rows[0].cells[0]
    set_cell_bg(cell, "F8F9FA")

    p = cell.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("┌──────────────────────────────────────────────────────────────┐")
    r.font.name = 'Consolas'
    r.font.size = Pt(8.5)

    rows_arch = [
        ("│", "                        CLIENT (Người dùng đặt hàng)", "                    │"),
        ("│", "                   POST /transaction/submit", "                    │"),
        ("│", "                              ↓", "                    │"),
        ("│", "┌──────────────────────────────────────────────────────────┐", "│"),
        ("│", "│                  COORDINATOR  (Port: 9000)              │", "│"),
        ("│", "│  • Quản lý transaction                                    │", "│"),
        ("│", "│  • Gửi PREPARE / COMMIT / ABORT                         │", "│"),
        ("│", "│  • Ra quyết định COMMIT/ABORT                           │", "│"),
        ("│", "│  • Ghi log (Presumed Abort: chỉ ghi COMMIT log)        │", "│"),
        ("│", "└──────────────────────────────────────────────────────────┘", "│"),
        ("│", "         PREPARE│         PREPARE│         PREPARE│", "│"),
        ("│", "      ↓          ↓          ↓", "│"),
        ("│", "┌─────────────┐  ┌─────────────┐  ┌─────────────┐", "│"),
        ("│", "│ ORDER SITE  │  │INVENTORY    │  │ PAYMENT     │", "│"),
        ("│", "│ Port: 8001  │  │SITE: 8002   │  │SITE: 8003   │", "│"),
        ("│", "│             │  │             │  │             │", "│"),
        ("│", "│order_header │  │inventory    │  │payment_     │", "│"),
        ("│", "│(2,000 rec)  │  │_stock(500)  │  │status(2000) │", "│"),
        ("│", "└─────────────┘  └─────────────┘  └─────────────┘", "│"),
    ]

    # Add arch diagram rows
    for left, center, right in rows_arch:
        p = cell.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(f"{left}{center}{right}")
        r.font.name = 'Consolas'
        r.font.size = Pt(8.5)

    doc.add_paragraph()

    # 4.2 Dataset
    doc.add_heading("4.2. Dataset", level=2).runs[0].font.color.rgb = C_MID_BLUE
    doc.add_heading("4.2.1. Nguồn dữ liệu thực từ Olist", level=3).runs[0].font.color.rgb = C_ACCENT

    add_info_box(
        doc, "📦 Brazilian E-Commerce Dataset (Olist Store)",
        [
            "  Nguồn: Kaggle — https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce",
            "  Giấy phép: CC BY-NC-SA 4.0",
            "  Dung lượng: ~45 MB | Tổng: ~300,000+ bản ghi thực",
            "  Dataset thực tế từ Olist Store (Brazil) — không phải dữ liệu giả lập",
        ],
        bg_color="D6E4F0",
        title_color=C_ACCENT
    )

    # Files used table
    doc.add_paragraph()
    p = doc.add_paragraph()
    r = p.add_run("Các file CSV gốc từ Olist được sử dụng:")
    r.bold = True
    r.font.size = Pt(11)

    table_olist = doc.add_table(rows=6, cols=4)
    table_olist.style = 'Table Grid'
    for i, h in enumerate(["File CSV (Olist)", "Số bản ghi", "Trường chính", "Site đích"]):
        cell = table_olist.rows[0].cells[i]
        set_cell_bg(cell, "1A237E")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    olist_files = [
        ("olist_orders_dataset.csv",          "99,441", "order_id, customer_id, order_status, order_purchase_timestamp", "Order Site"),
        ("olist_order_payments_dataset.csv",   "103,886", "order_id, payment_value, payment_type",                      "Order + Payment Site"),
        ("olist_products_dataset.csv",         "32,951", "product_id, product_category_name",                          "Inventory Site"),
        ("olist_order_items_dataset.csv",     "112,650", "order_id, product_id, price",                               "Inventory Site"),
        ("olist_customers_dataset.csv",        "99,441", "customer_id, customer_unique_id",                            "Order Site"),
    ]
    for row_idx, row_data in enumerate(olist_files, start=1):
        row = table_olist.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(9.5)
            if col_idx == 3:
                r.bold = True
                r.font.color.rgb = C_ACCENT

    doc.add_paragraph()

    # 4.2.2: Real data summary
    doc.add_heading("4.2.2. Dữ liệu đã load vào 3 Database Sites", level=3).runs[0].font.color.rgb = C_ACCENT

    table_ds2 = doc.add_table(rows=4, cols=5)
    table_ds2.style = 'Table Grid'
    for i, h in enumerate(["Site", "Database file", "Bảng", "Số records", "Nguồn Olist"]):
        cell = table_ds2.rows[0].cells[i]
        set_cell_bg(cell, "1A237E")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    ds_data = [
        ("Order Site",    "order_site.db",     "order_header",     "2,000",    "olist_orders_dataset.csv + payments"),
        ("Inventory Site","inventory_site.db", "inventory_stock",  "500",      "olist_products_dataset.csv (in-order)"),
        ("Payment Site",  "payment_site.db",  "payment_status",   "2,000",    "olist_order_payments_dataset.csv"),
    ]
    for row_idx, row_data in enumerate(ds_data, start=1):
        row = table_ds2.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(10)
            if col_idx == 0:
                r.bold = True
            if col_idx == 3:
                r.font.color.rgb = C_GREEN
                r.bold = True

    doc.add_paragraph()
    add_info_box(
        doc, "🔗 Ràng buộc dữ liệu thực:",
        [
            "  • order_id trong Order Site KHỚP với order_id trong Payment Site (dữ liệu thật)",
            "  • product_id trong Inventory Site KHỚP với product_id trong order_items (dữ liệu thật)",
            "  • Các trường amount, customer_id, payment_type được trích xuất TRỰC TIẾP từ Olist",
            "  • Product ID 201 trong demo LUÔN tồn tại trong inventory (dữ liệu thật, qty=24)",
            "  • Product ID 99999 KHÔNG tồn tại → luôn trigger ABORT (đúng logic)",
        ],
        bg_color="E8F5E9",
        title_color=C_GREEN
    )

    doc.add_paragraph()

    # 4.3 Schema
    doc.add_heading("4.3. Thiết kế Database Schema", level=2).runs[0].font.color.rgb = C_MID_BLUE

    # Order header table
    p = doc.add_paragraph()
    r = p.add_run("Bảng order_header (Order Site — Port 8001):")
    r.bold = True
    r.font.color.rgb = C_MID_BLUE
    r.font.size = Pt(11)

    table_s1 = doc.add_table(rows=6, cols=4)
    table_s1.style = 'Table Grid'
    for i, h in enumerate(["Column", "Type", "PK", "Mô tả"]):
        cell = table_s1.rows[0].cells[i]
        set_cell_bg(cell, "2660C5")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    order_cols = [
        ("order_id",    "TEXT",    "YES", "Mã đơn hàng"),
        ("customer_id", "TEXT",    "NO",  "Mã khách hàng"),
        ("order_date",  "TEXT",    "NO",  "Ngày đặt hàng"),
        ("total_amount","REAL",    "NO",  "Tổng tiền (USD)"),
        ("status",      "TEXT",    "NO",  "Trạng thái"),
    ]
    for row_idx, row_data in enumerate(order_cols, start=1):
        row = table_s1.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(10)
            if col_idx == 0:
                r.bold = True
                r.font.color.rgb = C_ACCENT

    doc.add_paragraph()

    # Inventory table
    p = doc.add_paragraph()
    r = p.add_run("Bảng inventory_stock (Inventory Site — Port 8002):")
    r.bold = True
    r.font.color.rgb = C_MID_BLUE
    r.font.size = Pt(11)

    table_s2 = doc.add_table(rows=6, cols=4)
    table_s2.style = 'Table Grid'
    for i, h in enumerate(["Column", "Type", "PK", "Mô tả"]):
        cell = table_s2.rows[0].cells[i]
        set_cell_bg(cell, "2660C5")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    inv_cols = [
        ("product_id",   "TEXT",    "YES", "Mã sản phẩm (IDs 200–699)"),
        ("product_name", "TEXT",    "NO",  "Tên sản phẩm"),
        ("quantity",     "INTEGER", "NO",  "Số lượng tồn kho"),
        ("reserved",     "INTEGER", "NO",  "Số lượng đã giữ (reserved)"),
        ("site_id",      "INTEGER", "NO",  "ID của site"),
    ]
    for row_idx, row_data in enumerate(inv_cols, start=1):
        row = table_s2.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(10)
            if col_idx == 0:
                r.bold = True
                r.font.color.rgb = C_ACCENT

    doc.add_paragraph()

    # Payment table
    p = doc.add_paragraph()
    r = p.add_run("Bảng payment_status (Payment Site — Port 8003):")
    r.bold = True
    r.font.color.rgb = C_MID_BLUE
    r.font.size = Pt(11)

    table_s3 = doc.add_table(rows=6, cols=4)
    table_s3.style = 'Table Grid'
    for i, h in enumerate(["Column", "Type", "PK", "Mô tả"]):
        cell = table_s3.rows[0].cells[i]
        set_cell_bg(cell, "2660C5")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pay_cols = [
        ("payment_id", "INTEGER",  "YES", "ID thanh toán (auto-increment)"),
        ("order_id",  "TEXT",     "NO",  "Mã đơn hàng liên kết"),
        ("amount",    "REAL",     "NO",  "Số tiền thanh toán"),
        ("method",    "TEXT",     "NO",  "Phương thức (credit_card, boleto, ...)"),
        ("status",    "TEXT",     "NO",  "Trạng thái (pending, approved, refused)"),
    ]
    for row_idx, row_data in enumerate(pay_cols, start=1):
        row = table_s3.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(10)
            if col_idx == 0:
                r.bold = True
                r.font.color.rgb = C_ACCENT

    doc.add_paragraph()

    # 4.4 API Endpoints
    doc.add_heading("4.4. Thiết kế API Endpoints", level=2).runs[0].font.color.rgb = C_MID_BLUE

    table_api = doc.add_table(rows=9, cols=3)
    table_api.style = 'Table Grid'
    for i, h in enumerate(["Component", "Endpoint", "Mô tả"]):
        cell = table_api.rows[0].cells[i]
        set_cell_bg(cell, "1A237E")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10.5)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    api_data = [
        ("Coordinator",  "POST /transaction/submit",      "Submit giao dịch mới"),
        ("Coordinator",  "GET /transaction/<id>/status",  "Lấy trạng thái giao dịch"),
        ("Coordinator",  "GET /metrics",                  "Lấy I/O metrics"),
        ("Coordinator",  "POST /reset",                   "Reset metrics"),
        ("Coordinator",  "GET /recovery",                 "Phục hồi giao dịch in-doubt"),
        ("Site",         "POST /prepare",                  "Xử lý PREPARE request"),
        ("Site",         "POST /commit",                  "Xử lý COMMIT request"),
        ("Site",         "POST /abort",                   "Xử lý ABORT request"),
    ]
    for row_idx, row_data in enumerate(api_data, start=1):
        row = table_api.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(10)
            if col_idx == 0:
                r.bold = True
                set_cell_bg(row.cells[0], "E8EAF6")
            if "abort" in text.lower():
                r.font.color.rgb = C_RED

    doc.add_paragraph()
    add_page_break(doc)


# ─── Section 5: Cài đặt và triển khai ─────────────────────────────────────────

def build_section5(doc):
    doc.add_heading("5. Cài đặt và triển khai", level=1).runs[0].font.color.rgb = C_DARK_BLUE
    add_horizontal_line(doc, "1A237E", 8)

    doc.add_heading("5.1. Công nghệ sử dụng", level=2).runs[0].font.color.rgb = C_MID_BLUE

    table_tech = doc.add_table(rows=6, cols=2)
    table_tech.style = 'Table Grid'
    tech_data = [
        ("Ngôn ngữ",       "Python 3.13"),
        ("Web Framework",  "Flask (REST API)"),
        ("Database",       "SQLite3 (file-based, local)"),
        ("HTTP Client",    "Requests library"),
        ("Metrics",        "Custom I/O tracker (logger.py)"),
        ("Dashboard",     "Flask + HTML/CSS/JS (web_dashboard.py)"),
    ]
    for row_idx, (label, value) in enumerate(tech_data):
        cell_l = table_tech.rows[row_idx].cells[0]
        set_cell_bg(cell_l, "D6E4F0")
        p = cell_l.paragraphs[0]
        r = p.add_run(label)
        r.bold = True
        r.font.size = Pt(10.5)
        p2 = table_tech.rows[row_idx].cells[1].paragraphs[0]
        r2 = p2.add_run(value)
        r2.font.size = Pt(10.5)

    doc.add_paragraph()

    doc.add_heading("5.2. Cấu trúc Project", level=2).runs[0].font.color.rgb = C_MID_BLUE

    add_code_block(doc, """CSDL_N23DCCN154/
├── main.py                     # Entry point — menu tương tác CLI
├── web_dashboard.py            # Web Dashboard (Flask, Port 5000)
├── run_demo.py                 # Script chạy demo tự động
├── start_demo.bat              # Batch file khởi động nhanh (Windows)
├── datasets/                   # Thư mục chứa SQLite databases
│   ├── order_site.db
│   ├── inventory_site.db
│   └── payment_site.db
├── src/
│   ├── coordinator/
│   │   └── coordinator.py     # Coordinator 2PC + Presumed Abort (Port 9000)
│   ├── sites/
│   │   ├── base_site.py        # Base class cho các site
│   │   ├── order_site.py       # Order Site (Port 8001)
│   │   ├── inventory_site.py   # Inventory Site (Port 8002)
│   │   └── payment_site.py     # Payment Site (Port 8003)
│   ├── database/
│   │   └── db_manager.py       # SQLite wrapper + transaction management
│   └── common/
│       ├── config.py           # Cấu hình hệ thống
│       ├── messages.py         # Message types
│       └── logger.py            # Metrics collector & I/O tracker
└── templates/
    └── index.html              # Giao diện Web Dashboard""")

    doc.add_paragraph()

    # 5.3 Transaction Flow - 2 sơ đồ
    doc.add_heading("5.3. Luồng xử lý giao dịch", level=2).runs[0].font.color.rgb = C_MID_BLUE

    # COMMIT flow
    doc.add_heading("5.3.1. Trường hợp COMMIT (Thành công)", level=3).runs[0].font.color.rgb = C_ACCENT

    # Flow table for COMMIT
    table_cflow = doc.add_table(rows=10, cols=4)
    table_cflow.style = 'Table Grid'
    for i, h in enumerate(["Bước", "Actor", "Hành động", "Log ghi"]):
        cell = table_cflow.rows[0].cells[i]
        set_cell_bg(cell, "1B5E20")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    commit_flow = [
        ("1", "Client",      "Gửi request đến Coordinator",                "—"),
        ("2", "Coordinator", "Tạo transaction context (state: VOTING)",    "—"),
        ("3", "Coordinator", "Gửi PREPARE đến Order, Inventory, Payment",   "PREPARE ✓"),
        ("4", "Sites",       "Kiểm tra điều kiện → vote YES",             "PREPARE ✓"),
        ("5", "Coordinator", "Nhận đủ votes → ALL YES → Quyết định COMMIT","—"),
        ("6", "Coordinator", "GHI COMMIT LOG (bắt buộc)",                   "COMMIT ✓"),
        ("7", "Coordinator", "Gửi COMMIT đến tất cả sites",                 "—"),
        ("8", "Sites",       "Apply changes + Release locks",               "COMMIT ✓"),
        ("9", "Coordinator", "Trả kết quả cho Client",                      "—"),
    ]
    for row_idx, row_data in enumerate(commit_flow, start=1):
        row = table_cflow.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(9.5)
            if col_idx == 0:
                r.bold = True
                set_cell_bg(row.cells[0], "E8F5E9")
            if "COMMIT" in text and "✓" in text:
                r.font.color.rgb = C_GREEN
                r.bold = True

    doc.add_paragraph()

    # ABORT flow
    doc.add_heading("5.3.2. Trường hợp ABORT (Thất bại)", level=3).runs[0].font.color.rgb = C_ACCENT

    table_aflow = doc.add_table(rows=11, cols=4)
    table_aflow.style = 'Table Grid'
    for i, h in enumerate(["Bước", "Actor", "Hành động", "Log ghi"]):
        cell = table_aflow.rows[0].cells[i]
        set_cell_bg(cell, "7B1C1C")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    abort_flow = [
        ("1",  "Client",      "Gửi request đến Coordinator (product_id=99999)", "—"),
        ("2",  "Coordinator", "Tạo transaction context (state: VOTING)",       "—"),
        ("3",  "Coordinator", "Gửi PREPARE đến Order, Inventory, Payment",      "PREPARE ✓"),
        ("4",  "Sites",       "Kiểm tra điều kiện → Inventory vote NO",         "PREPARE ✓"),
        ("5",  "Coordinator", "Nhận ANY NO → Quyết định ABORT",                 "—"),
        ("6",  "Coordinator", "⚡ KHÔNG ghi ABORT LOG (Presumed Abort!)",        "— ✗"),
        ("7",  "Coordinator", "Gửi ABORT đến tất cả sites",                    "—"),
        ("8",  "Sites",       "Rollback (undo changes)",                        "—"),
        ("9",  "Coordinator", "Trả kết quả cho Client",                         "—"),
        ("10", "Recovery",    "Nếu crash: không thấy COMMIT log → presumed abort", "—"),
    ]
    for row_idx, row_data in enumerate(abort_flow, start=1):
        row = table_aflow.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(9.5)
            if col_idx == 0:
                r.bold = True
                set_cell_bg(row.cells[0], "FFEBEE")
            if "⚡" in text:
                r.font.color.rgb = C_GREEN
                r.bold = True
            if "✗" in text:
                r.font.color.rgb = C_RED
                r.bold = True

    doc.add_paragraph()

    # 5.4 Log mechanism
    doc.add_heading("5.4. Cơ chế ghi log (Presumed Abort)", level=2).runs[0].font.color.rgb = C_MID_BLUE

    table_log = doc.add_table(rows=4, cols=4)
    table_log.style = 'Table Grid'
    for i, h in enumerate(["Loại Log", "Khi nào ghi", "COMMIT case", "ABORT case"]):
        cell = table_log.rows[0].cells[i]
        set_cell_bg(cell, "1A237E")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10.5)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    log_data = [
        ("PREPARE", "Khi nhận yêu cầu",  "Ghi ✓", "Ghi ✓"),
        ("COMMIT",  "Khi quyết định COMMIT", "Ghi ✓", "Không ghi"),
        ("ABORT",   "Khi quyết định ABORT", "Không ghi", "⚡ KHÔNG GHI ✗"),
    ]
    for row_idx, row_data in enumerate(log_data, start=1):
        row = table_log.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(10)
            if col_idx == 0:
                r.bold = True
            if "⚡" in text:
                r.font.color.rgb = C_GREEN
                r.bold = True
            if "✗" in text:
                r.font.color.rgb = C_RED

    doc.add_paragraph()

    # Web Dashboard section
    doc.add_heading("5.5. Hướng dẫn sử dụng Web Dashboard", level=2).runs[0].font.color.rgb = C_MID_BLUE

    doc.add_paragraph(
        "Sau khi khởi động tất cả 5 services (1 Coordinator + 3 Sites + Web Dashboard), "
        "mở trình duyệt truy cập http://localhost:5000 để sử dụng."
    )

    add_bullet(doc, "Chạy đồng thời 5 terminal: Coordinator (9000), Order (8001), Inventory (8002), Payment (8003), Dashboard (5000)", bold_prefix="▶ Khởi động: ", color=C_GREEN)
    add_bullet(doc, "Truy cập http://localhost:5000 trên trình duyệt", bold_prefix="▶ Dashboard: ", color=C_ACCENT)
    add_bullet(doc, "Nhấn \"Run COMMIT Transaction\" để test giao dịch thành công", bold_prefix="▶ Test COMMIT: ", color=C_GREEN)
    add_bullet(doc, "Nhấn \"Run ABORT Transaction\" để test giao dịch thất bại", bold_prefix="▶ Test ABORT: ", color=C_RED)
    add_bullet(doc, "Nhấn \"Run Benchmark\" để so sánh Presumed Abort vs Basic 2PC", bold_prefix="▶ Benchmark: ", color=C_ORANGE)
    doc.add_paragraph()

    add_page_break(doc)


# ─── Section 6: Kết quả thực nghiệm ──────────────────────────────────────────

def build_section6(doc):
    doc.add_heading("6. Kết quả thực nghiệm", level=1).runs[0].font.color.rgb = C_DARK_BLUE
    add_horizontal_line(doc, "1A237E", 8)

    doc.add_heading("6.1. Môi trường thử nghiệm", level=2).runs[0].font.color.rgb = C_MID_BLUE

    table_env = doc.add_table(rows=6, cols=2)
    table_env.style = 'Table Grid'
    env_data = [
        ("Hệ điều hành",   "Windows 10"),
        ("Python",           "3.13"),
        ("Database",         "SQLite3 — 3 file .db với dữ liệu thật từ Olist"),
        ("Network",          "localhost (4 processes trên 4 port khác nhau)"),
        ("Dashboard",        "Flask + HTML5/CSS3/JS (Port 5000)"),
        ("Dataset",          "Brazilian E-Commerce (Olist) — 2,000 orders, 500 products, 2,000 payments thực"),
    ]
    for row_idx, (label, value) in enumerate(env_data):
        cell_l = table_env.rows[row_idx].cells[0]
        set_cell_bg(cell_l, "D6E4F0")
        p = cell_l.paragraphs[0]
        r = p.add_run(label)
        r.bold = True
        r.font.size = Pt(10.5)
        p2 = table_env.rows[row_idx].cells[1].paragraphs[0]
        r2 = p2.add_run(value)
        r2.font.size = Pt(10.5)

    doc.add_paragraph()

    # 6.2 Kịch bản test
    doc.add_heading("6.2. Kịch bản test", level=2).runs[0].font.color.rgb = C_MID_BLUE

    # Test 1
    doc.add_heading("6.2.1. Test COMMIT — giao dịch thành công", level=3).runs[0].font.color.rgb = C_ACCENT
    p = doc.add_paragraph()
    p.add_run("Input: ").bold = True
    p.add_run("Checkout với product_id = 201 (tồn tại trong kho, quantity = 24 > 0 — dữ liệu thật từ Olist)")
    p = doc.add_paragraph()
    p.add_run("Expected: ").bold = True
    p.add_run("Tất cả 3 sites vote YES → Coordinator quyết định COMMIT")
    p = doc.add_paragraph()
    p.add_run("Result: ").bold = True
    r = p.add_run("✓ Transaction committed thành công")
    r.font.color.rgb = C_GREEN
    r.bold = True
    doc.add_paragraph()

    # Test 2: ABORT vs FAILURE distinction
    doc.add_heading("6.2.2. Test ABORT — giao dịch thất bại do nghiệp vụ", level=3).runs[0].font.color.rgb = C_ACCENT

    add_info_box(
        doc, "⚠ Phân biệt ABORT và FAILURE (Node Failure):",
        [
            "  ABORT (Hủy giao dịch — business-level):",
            "    • Xảy ra khi một site vote NO do vi phạm nghiệp vụ",
            "    • Ví dụ: product_id không tồn tại, không đủ tồn kho, thanh toán bị từ chối",
            "    • Đây là hành vi BÌNH THƯỜNG của giao thức 2PC",
            "    • Coordinator gọi _send_abort() → Sites rollback",
            "    • Presumed Abort: KHÔNG ghi ABORT log",
            "",
            "  FAILURE (Lỗi node — infrastructure-level):",
            "    • Xảy ra khi một site hoặc Coordinator bị CRASH giữa chừng",
            "    • Ví dụ: tắt Inventory Site (Port 8002) khi đang chạy giao dịch",
            "    • Đây là kịch bản phục hồi — kiểm tra khả năng chịu lỗi",
            "    • Node khởi động lại → đọc PREPARE log → presumed ABORT (nếu không có COMMIT)",
        ],
        bg_color="FFF3CD",
        title_color=C_ORANGE
    )
    doc.add_paragraph()

    p = doc.add_paragraph()
    p.add_run("ABORT Test — Input: ").bold = True
    p.add_run("Checkout với product_id = 99999 (KHÔNG tồn tại trong inventory — dữ liệu thật từ Olist)")
    p = doc.add_paragraph()
    p.add_run("ABORT Test — Expected: ").bold = True
    p.add_run("Inventory Site vote NO → Coordinator quyết định ABORT, không ghi ABORT log")
    p = doc.add_paragraph()
    p.add_run("ABORT Test — Result: ").bold = True
    r = p.add_run("✓ Transaction aborted — Presumed Abort: chỉ 1 PREPARE log write (no ABORT log)")
    r.font.color.rgb = C_GREEN
    r.bold = True
    doc.add_paragraph()

    # Test 3: Benchmark 100+100
    doc.add_heading("6.2.3. Test Benchmark — 100 COMMIT + 100 ABORT (yêu cầu đề tài)", level=3).runs[0].font.color.rgb = C_ACCENT
    doc.add_paragraph(
        "Theo yêu cầu đề tài: 'Count the total number of disk I/O operations for "
        "100 successful transactions vs. 100 aborted transactions.'"
    )
    doc.add_paragraph("Kết quả benchmark từ hệ thống thực tế (chạy trên Web Dashboard):")

    # Benchmark 100+100 results
    table_bm = doc.add_table(rows=9, cols=4)
    table_bm.style = 'Table Grid'
    for i, h in enumerate(["Chỉ số", "Basic 2PC", "Presumed Abort", "Cải thiện"]):
        cell = table_bm.rows[0].cells[i]
        set_cell_bg(cell, "1A237E")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10.5)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    bm_data = [
        ("Số COMMIT transactions",      "100",               "100",               "—"),
        ("Số ABORT transactions",        "100",               "100",               "—"),
        ("Log writes cho COMMIT",          "100 × 2 = 200",   "100 × 2 = 200",   "0%"),
        ("Log writes cho ABORT",           "100 × 2 = 200",   "100 × 1 = 100",   "↓ 50% ✓"),
        ("Tổng log writes",              "400",               "300",               "↓ 25% ✓"),
        ("Force-syncs cho ABORT",          "100",               "0",                 "↓ 100% ✓"),
        ("Force-syncs cho COMMIT",         "100",               "100",               "0%"),
        ("Avg writes/transaction",          "400/200 = 2.0",   "300/200 = 1.5",   "↓ 25% ✓"),
    ]
    for row_idx, row_data in enumerate(bm_data, start=1):
        row = table_bm.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(10)
            if col_idx == 0:
                r.bold = True
            if "✓" in text:
                r.font.color.rgb = C_GREEN
                r.bold = True

    doc.add_paragraph()

    # Công thức tính
    add_info_box(
        doc, "📐 Công thức kiểm chứng:",
        [
            "  Tổng log writes (Basic 2PC)     = (N_commit × 2) + (N_abort × 2) = (100×2)+(100×2) = 400",
            "  Tổng log writes (Presumed Abort) = (N_commit × 2) + (N_abort × 1) = (100×2)+(100×1) = 300",
            "  Savings = (400 - 300) / 400 × 100% = 25%",
            "  Avg writes/Tx (Presumed Abort) = 300/200 = 1.5  vs  Basic 2PC = 2.0",
        ],
        bg_color="E8F5E9",
        title_color=C_GREEN
    )
    doc.add_paragraph()

    # 6.3 Failure Scenarios
    doc.add_heading("6.3. Kịch bản Failure — Node Crash & Phục hồi", level=2).runs[0].font.color.rgb = C_MID_BLUE
    doc.add_paragraph(
        "Khác với ABORT (hủy giao dịch do vote NO), FAILURE là kịch bản "
        "node/server bị crash giữa quá trình giao dịch. Đây là bằng chứng "
        "hệ thống xử lý lỗi phân tán đúng cách."
    )
    doc.add_paragraph()

    # Scenario 1: Inventory Node Failure
    doc.add_heading("Kịch bản 1 — Inventory Node bị tắt giữa giao dịch", level=3).runs[0].font.color.rgb = C_ACCENT

    table_f1 = doc.add_table(rows=8, cols=3)
    table_f1.style = 'Table Grid'
    for i, h in enumerate(["Bước", "Sự kiện", "Kết quả"]):
        cell = table_f1.rows[0].cells[i]
        set_cell_bg(cell, "7B1C1C")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    f1_data = [
        ("1", "Coordinator gửi PREPARE đến Order, Inventory, Payment",          "Order & Payment nhận OK"),
        ("2", "Inventory Site (Port 8002) bị TẮT (kill process)",             "Coordinator chờ timeout"),
        ("3", "Coordinator timeout → quyết định ABORT",                       "Transaction aborted"),
        ("4", "Coordinator KHÔNG ghi ABORT log (Presumed Abort)",             "Tiết kiệm 1 log write ✓"),
        ("5", "Coordinator gửi ABORT đến Order & Payment",                   "Sites rollback"),
        ("6", "Inventory Site KHÔNG nhận được ABORT (đang offline)",          "Presumed Abort applied on recovery"),
        ("7", "Inventory Site khởi động lại",                                 "Đọc PREPARE log — không có COMMIT → rollback"),
    ]
    for row_idx, row_data in enumerate(f1_data, start=1):
        row = table_f1.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(9.5)
            if col_idx == 0:
                r.bold = True
                set_cell_bg(row.cells[0], "FFEBEE")
            if "✓" in text or "Presumed" in text:
                r.font.color.rgb = C_GREEN

    doc.add_paragraph()

    # Scenario 2: Coordinator Failure
    doc.add_heading("Kịch bản 2 — Coordinator bị crash sau PREPARE", level=3).runs[0].font.color.rgb = C_ACCENT

    table_f2 = doc.add_table(rows=7, cols=3)
    table_f2.style = 'Table Grid'
    for i, h in enumerate(["Bước", "Sự kiện", "Kết quả"]):
        cell = table_f2.rows[0].cells[i]
        set_cell_bg(cell, "7B1C1C")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(10)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    f2_data = [
        ("1", "Sites nhận PREPARE → vote YES → lock data",                      "Sites ở trạng thái 'prepared'"),
        ("2", "Coordinator CRASH trước khi gửi COMMIT",                         "Sites ở trạng thái 'in-doubt'"),
        ("3", "Sites đợi quyết định từ Coordinator",                           "Transaction treo — không commit được"),
        ("4", "Coordinator khởi động lại",                                      "Đọc transaction state"),
        ("5", "Coordinator tìm KHÔNG có COMMIT log → presumed ABORT",          "Presumed Abort: không cần ghi ABORT"),
        ("6", "Coordinator gửi ABORT đến các sites",                           "Sites rollback & release locks"),
    ]
    for row_idx, row_data in enumerate(f2_data, start=1):
        row = table_f2.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(9.5)
            if col_idx == 0:
                r.bold = True
                set_cell_bg(row.cells[0], "FFEBEE")

    doc.add_paragraph()

    add_info_box(
        doc, "🔑 Nguyên tắc Presumed Abort trong phục hồi:",
        [
            "  1. Khi một node restart, nó đọc transaction log của mình",
            "  2. Nếu KHÔNG có COMMIT log → coi như giao dịch đã ABORT → rollback",
            "  3. Nếu CÓ COMMIT log → apply changes",
            "  4. Nhờ vậy, ABORT log KHÔNG cần thiết → tiết kiệm disk I/O",
            "  5. Đây là cơ chế phục hồi đúng đắn, tương đương Basic 2PC về tính nhất quán",
        ],
        bg_color="D6E4F0",
        title_color=C_ACCENT
    )
    doc.add_paragraph()

    # 6.4 Transaction Log Details
    doc.add_heading("6.4. Bảng chi tiết giao dịch mẫu", level=2).runs[0].font.color.rgb = C_MID_BLUE

    table_txn = doc.add_table(rows=6, cols=6)
    table_txn.style = 'Table Grid'
    for i, h in enumerate(["TXN ID", "Sites Vote", "Decision", "Log Writes", "Force Syncs", "Loại"]):
        cell = table_txn.rows[0].cells[i]
        set_cell_bg(cell, "1A237E")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = C_WHITE
        r.font.size = Pt(9.5)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    txn_data = [
        ("TXN_001", "YES, YES, YES", "COMMIT", "2 (prepare + commit)", "1", "✅ Thành công"),
        ("TXN_002", "YES, NO, YES",  "ABORT",  "1 (prepare only) ⚡",  "0", "⚠ ABORT nghiệp vụ"),
        ("TXN_003", "YES, YES, YES", "COMMIT", "2",                    "1", "✅ Thành công"),
        ("TXN_004", "YES, NO, YES",  "ABORT",  "1 (Presumed Abort) ⚡", "0", "⚠ ABORT nghiệp vụ"),
        ("TXN_005", "— , — , —",    "FAILURE","1 (prepare only) ⚡",  "0", "💥 Node Failure"),
    ]
    for row_idx, row_data in enumerate(txn_data, start=1):
        row = table_txn.rows[row_idx]
        for col_idx, text in enumerate(row_data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(9)
            if col_idx == 0:
                r.bold = True
            if "⚡" in text:
                r.font.color.rgb = C_GREEN
                r.bold = True
                set_cell_bg(row.cells[3], "E8F5E9")
            if "FAILURE" in text or "💥" in text:
                r.font.color.rgb = C_RED
                set_cell_bg(row.cells[5], "FFEBEE")

    doc.add_paragraph()

    # 6.5 Đánh giá
    doc.add_heading("6.5. Đánh giá kết quả", level=2).runs[0].font.color.rgb = C_MID_BLUE
    doc.add_paragraph("Presumed Abort đã hoạt động đúng như thiết kế:")

    add_bullet(doc, "Tất cả COMMIT transactions ghi đủ log: PREPARE + COMMIT", bold_prefix="✓ ", color=C_GREEN)
    add_bullet(doc, "Tất cả ABORT transactions KHÔNG ghi ABORT log (Presumed Abort)", bold_prefix="✓ ", color=C_GREEN)
    add_bullet(doc, "Benchmark 100 COMMIT + 100 ABORT: giảm 25% log writes (300 vs 400)", bold_prefix="✓ ", color=C_GREEN)
    add_bullet(doc, "Force-sync giảm 100% cho ABORT cases", bold_prefix="✓ ", color=C_GREEN)
    add_bullet(doc, "Khả năng phục hồi tương đương Basic 2PC (dựa vào COMMIT log)", bold_prefix="✓ ", color=C_GREEN)
    add_bullet(doc, "Failure scenarios (Node crash) được xử lý đúng — Presumed Abort vẫn hoạt động", bold_prefix="✓ ", color=C_GREEN)
    doc.add_paragraph()

    add_info_box(
        doc, "📊 Số liệu tổng hợp từ Web Dashboard:",
        [
            "  • Dataset: Olist E-Commerce thực (99,441 orders, 32,951 products, 103,886 payments)",
            "  • Số records đã load: 2,000 orders + 500 products + 2,000 payments",
            "  • Product ID 201: tồn tại thực (qty=24) — dùng cho COMMIT demo",
            "  • Product ID 99999: KHÔNG tồn tại — luôn trigger ABORT",
            "  • Tỷ lệ COMMIT:ABORT = 50:50 → Savings ~25% log writes",
            "  • Trong thực tế e-commerce (70-80% COMMIT), savings có thể ~35-40%",
        ],
        bg_color="E8F5E9",
        title_color=C_GREEN
    )
    doc.add_paragraph()

    add_page_break(doc)


# ─── Section 7: Kết luận ──────────────────────────────────────────────────────

def build_section7(doc):
    doc.add_heading("7. Kết luận và hướng phát triển", level=1).runs[0].font.color.rgb = C_DARK_BLUE
    add_horizontal_line(doc, "1A237E", 8)

    doc.add_heading("7.1. Kết luận", level=2).runs[0].font.color.rgb = C_MID_BLUE
    add_numbered(doc, "Đã hiểu và implement thành công giao thức Two-Phase Commit (2PC) trong môi trường phân tán.")
    add_numbered(doc, "Đã áp dụng kỹ thuật Presumed Abort để tối ưu hóa log I/O, giảm 50% cho ABORT transactions.")
    add_numbered(doc, "Xây dựng hệ thống hoàn chỉnh với 4 nodes (1 Coordinator + 3 Sites) và REST API.")
    add_numbered(doc, "Sử dụng dữ liệu thật từ Olist Dataset để demo e-commerce checkout flow.")
    add_numbered(doc, "Đã test và benchmark để xác minh Presumed Abort hoạt động đúng.")
    doc.add_paragraph()

    doc.add_heading("7.2. Hạn chế", level=2).runs[0].font.color.rgb = C_MID_BLUE
    add_bullet(doc, "Chỉ hỗ trợ sequential transactions, chưa có concurrent transaction handling.")
    add_bullet(doc, "Chỉ dùng SQLite local, chưa mở rộng ra distributed database thực sự (PostgreSQL, MongoDB).")
    add_bullet(doc, "Chưa có đầy đủ timeout handling và deadlock detection.")
    add_bullet(doc, "Chưa có cơ chế replication và failover.")
    doc.add_paragraph()

    doc.add_heading("7.3. Hướng phát triển", level=2).runs[0].font.color.rgb = C_MID_BLUE
    add_bullet(doc, "Thêm cơ chế locking để hỗ trợ concurrent transactions.")
    add_bullet(doc, "Mở rộng ra distributed database thực sự (Cassandra, CockroachDB).")
    add_bullet(doc, "Implement cơ chế timeout và retry để xử lý network failures.")
    add_bullet(doc, "Thêm cơ chế replication để đảm bảo high availability.")
    add_bullet(doc, "So sánh hiệu suất với các giao thức khác (3PC, Paxos, Raft).")
    doc.add_paragraph()


# ─── Section 8: Tài liệu tham khảo ───────────────────────────────────────────

def build_section8(doc):
    doc.add_heading("8. Tài liệu tham khảo", level=1).runs[0].font.color.rgb = C_DARK_BLUE
    add_horizontal_line(doc, "1A237E", 8)

    refs = [
        "[1] Bernstein, P. A., & Goodman, N. (1981). Concurrency Control in Distributed Database Systems. ACM Computing Surveys.",
        "[2] Gray, J., & Reuter, A. (1993). Transaction Processing: Concepts and Techniques. Morgan Kaufmann.",
        "[3] Mohan, C., et al. (1992). Transaction Processing Facility (TPF). IBM Research.",
        "[4] Olist Brazilian E-Commerce Dataset. Kaggle. https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce",
        "[5] Flask Documentation. https://flask.palletsprojects.com/",
        "[6] SQLite Documentation. https://www.sqlite.org/docs.html",
    ]
    for ref in refs:
        p = doc.add_paragraph(ref)
        p.paragraph_format.left_indent = Cm(0.5)
        p.paragraph_format.space_after  = Pt(4)
        p.runs[0].font.size = Pt(10.5)

    doc.add_paragraph()

    # Signature
    add_horizontal_line(doc, "1A237E", 8)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run("TP.HCM, ngày 19 tháng 05 năm 2026")
    r.font.size = Pt(11)
    r.italic = True
    doc.add_paragraph()
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r2 = p2.add_run("Sinh viên thực hiện")
    r2.font.size = Pt(11)
    doc.add_paragraph()
    p3 = doc.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r3 = p3.add_run("N23DCCN154")
    r3.bold = True
    r3.font.size = Pt(13)
    r3.font.color.rgb = C_MID_BLUE


# ─── Main Generator ───────────────────────────────────────────────────────────

def generate_report():
    """Main function to generate the formatted report."""
    print("Generating formatted report...")

    doc = Document()

    # Page setup
    section = doc.sections[0]
    section.page_width  = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin   = Cm(2.5)
    section.right_margin  = Cm(2.5)
    section.top_margin    = Cm(2.5)
    section.bottom_margin = Cm(2.5)

    # Default font
    style = doc.styles['Normal']
    style.font.name = 'Times New Roman'
    style.font.size = Pt(11)
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    style.paragraph_format.line_spacing = 1.2

    # Build all sections
    build_title_page(doc)
    build_table_of_contents(doc)
    build_section1(doc)
    build_section2(doc)
    build_section3(doc)
    build_section4(doc)
    build_section5(doc)
    build_section6(doc)
    build_section7(doc)
    build_section8(doc)

    # Save
    output_path = r'd:/CSDL_N23DCCN154/BÁO_CÁO_ĐỒ_ÁN_2PC_PRESUMED_ABORT_v2.docx'
    doc.save(output_path)
    print(f"✓ Report saved to: {output_path}")
    return output_path


if __name__ == "__main__":
    generate_report()
