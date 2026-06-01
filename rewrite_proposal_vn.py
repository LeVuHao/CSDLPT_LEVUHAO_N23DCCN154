from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.shared import qn


def set_doc_margins(section, top_cm=2.0, bottom_cm=2.0, left_cm=2.5, right_cm=2.0):
    section.top_margin = Cm(top_cm)
    section.bottom_margin = Cm(bottom_cm)
    section.left_margin = Cm(left_cm)
    section.right_margin = Cm(right_cm)


def set_default_font(doc, name='Times New Roman', size_pt=12):
    style = doc.styles['Normal']
    font = style.font
    font.name = name
    font.size = Pt(size_pt)

    rFonts = style.element.rPr.rFonts
    rFonts.set(qn('w:ascii'), name)
    rFonts.set(qn('w:hAnsi'), name)
    rFonts.set(qn('w:eastAsia'), name)
    rFonts.set(qn('w:cs'), name)


def p_title(doc, text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(16)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)


def p_subtitle(doc, text):
    p = doc.add_paragraph(text)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)


def p_kv(doc, k, v):
    p = doc.add_paragraph()
    r1 = p.add_run(k)
    r1.bold = True
    p.add_run(v)


def p_h(doc, num, text):
    p = doc.add_paragraph()
    r = p.add_run(f"{num}. {text}")
    r.bold = True
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)


def p_bullet(doc, text):
    p = doc.add_paragraph(text, style='List Bullet')
    p.paragraph_format.space_after = Pt(0)


def p_body(doc, text):
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(3)


def build_proposal_vn(output_path):
    doc = Document()
    set_default_font(doc, 'Times New Roman', 12)
    sec = doc.sections[0]
    set_doc_margins(sec, 2.0, 2.0, 2.5, 2.0)

    project_title = '2PC with Presumed Abort (PA): “E-Commerce Checkout”'

    p_title(doc, 'ĐỀ XUẤT DỰ ÁN CƠ SỞ DỮ LIỆU PHÂN TÁN')
    p_subtitle(doc, project_title)

    p_kv(doc, 'Sinh viên: ', 'Lê Vũ Hảo (N23DCCN154)')
    p_kv(doc, 'Giảng viên: ', 'Lê Hà Thanh')
    p_kv(doc, 'Mã dự án & chủ đề: ', '#32 – Transaction Processing & Recovery (2PC + Presumed Abort)')
    p_kv(doc, 'Hạn nộp: ', '[Tuần 3 – điền ngày]')

    doc.add_paragraph()

    # 1
    p_h(doc, 1, 'Định danh dự án (Project Identity)')
    p_body(doc, 'Tên nhóm: N23DCCN154')
    p_body(doc, 'Thành viên: Lê Vũ Hảo (N23DCCN154)')
    p_body(doc, f'Tên đề tài: {project_title}')

    # 2
    p_h(doc, 2, 'Mục tiêu & bài toán (Objective & Problem Statement)')
    p_body(doc, 'Bối cảnh: Quy trình “Checkout” thương mại điện tử thường trải qua nhiều dịch vụ/site độc lập (Đơn hàng – Kho – Thanh toán). Một giao dịch phân tán cần đảm bảo tính nguyên tử: hoặc tất cả cùng COMMIT, hoặc tất cả cùng ABORT.')
    p_body(doc, 'Vấn đề cần giải quyết (The “Why”): Khi có độ trễ mạng, lỗi kết nối, hoặc một site bị dừng đột ngột, việc phối hợp commit/abort trở nên khó khăn. Dự án mô phỏng môi trường này để đánh giá độ đúng và chi phí của giao thức cam kết phân tán.')
    p_body(doc, 'Lõi thuật toán (Core Logic): Cài đặt Two-Phase Commit (2PC) với tối ưu Presumed Abort (PA). Coordinator điều phối pha PREPARE lấy phiếu (YES/NO) từ các participant; nếu tất cả YES thì ra quyết định COMMIT, ngược lại ABORT. Theo Presumed Abort, Coordinator không cần force-write log ABORT xuống đĩa trong trường hợp giao dịch bị hủy, nhằm giảm chi phí I/O.')

    # 3
    p_h(doc, 3, 'Đặc tả dữ liệu (Dataset Specification)')
    p_body(doc, 'Nguồn dữ liệu: Bộ dữ liệu theo yêu cầu đề tài, gồm 3 bảng phân tán tại 3 site: Order_Header, Inventory_Stock, Payment_Status.')
    p_body(doc, 'Quy mô: Có thể cấu hình; mặc định vài trăm–vài nghìn bản ghi cho mỗi bảng để chạy benchmark nhanh trên máy cá nhân.')
    p_body(doc, 'Lược đồ (schema tối thiểu dùng trong demo theo đề tài):')
    p_bullet(doc, 'Order Site: Order_Header(order_id, customer_id, total_amount, status, created_at)')
    p_bullet(doc, 'Inventory Site: Inventory_Stock(product_id, stock, reserved)')
    p_bullet(doc, 'Payment Site: Payment_Status(payment_id, order_id, amount, status, method)')
    p_body(doc, 'Chiến lược phân mảnh: Phân mảnh ngang theo “site sở hữu” (mỗi site lưu các bảng nghiệp vụ của mình). Mỗi site là 1 SQLite DB độc lập, giúp mô phỏng phân tán và tự trị dữ liệu.')

    # 4
    p_h(doc, 4, 'Kiến trúc hệ thống (System Architecture)')
    p_body(doc, 'Số node/site mô phỏng: tối thiểu 3 site dữ liệu (Order, Inventory, Payment) và 1 Coordinator điều phối.')
    p_body(doc, 'Tầng giao tiếp: HTTP/REST (Flask). Coordinator gửi thông điệp PREPARE/COMMIT/ABORT; các site phản hồi vote và thực thi hành động cục bộ.')
    p_body(doc, 'Lưu trữ & logging: Mỗi site dùng SQLite và ghi log trạng thái giao dịch/metrics I/O (số lần ghi log, force-sync). Các logs phục vụ kiểm chứng độ đúng và so sánh chi phí giữa 2PC cơ bản và PA.')

    # 5
    p_h(doc, 5, 'Công nghệ & kế hoạch triển khai (Tech Stack & Implementation Plan)')
    p_body(doc, 'Ngôn ngữ: Python 3')
    p_body(doc, 'Triển khai: Chạy các service trên localhost bằng nhiều tiến trình (có script chạy demo/benchmark).')
    p_body(doc, 'Thư viện/chính: Flask (API), sqlite3 (CSDL), logging/metrics nội bộ; dashboard web để quan sát trạng thái và thống kê.')
    p_body(doc, 'Kế hoạch cài đặt (mức module):')
    p_bullet(doc, 'Coordinator: quản lý transaction context, gửi PREPARE, thu phiếu, ra quyết định và phát tán COMMIT/ABORT.')
    p_bullet(doc, 'Participants: xử lý PREPARE (kiểm tra điều kiện, “giữ chỗ”), ghi log cần thiết, trả vote; xử lý COMMIT/ABORT để chốt hoặc hoàn tác.')
    p_bullet(doc, 'Benchmark: chạy nhiều giao dịch COMMIT/ABORT; đo latency và I/O log; so sánh Basic 2PC vs Presumed Abort.')

    # 6
    p_h(doc, 6, 'Chỉ số đánh giá & kịch bản lỗi (Success Metrics & Analysis)')
    p_body(doc, 'Chỉ số định lượng (Quantitative metrics – bắt buộc):')
    p_bullet(doc, 'Đếm tổng số log write/force-write (disk I/O) cho 100 giao dịch COMMIT thành công')
    p_bullet(doc, 'Đếm tổng số log write/force-write (disk I/O) cho 100 giao dịch ABORT')
    p_bullet(doc, 'So sánh Basic 2PC và 2PC + Presumed Abort về số lần “Log Force-Writes” và độ trễ')
    p_body(doc, 'Kịch bản lỗi (Failure scenario) để chứng minh hệ thống hoạt động:')
    p_bullet(doc, 'Kill một node/participant giữa transaction (giữa PREPARE hoặc trước khi nhận quyết định)')
    p_bullet(doc, 'Mô phỏng timeout mạng trong PREPARE để tạo tình huống ABORT')
    p_bullet(doc, 'Khởi động lại node và thực hiện recovery dựa trên transaction log (mô phỏng)')

    # 7
    p_h(doc, 7, 'Mốc tiến độ (Project Milestones)')
    p_bullet(doc, 'Mốc 1 (Tuần 5): Hoàn tất khởi tạo service + CSDL từng site + sinh dữ liệu + demo luồng đơn giản.')
    p_bullet(doc, 'Mốc 2 (Tuần 8): Hoàn tất 2PC (prepare/decision), log/metrics; chạy được COMMIT & ABORT theo điều kiện dữ liệu.')
    p_bullet(doc, 'Mốc 3 (Tuần 12): Hoàn tất failure injection + benchmark so sánh Basic 2PC vs PA + tổng hợp kết quả báo cáo.')

    doc.save(output_path)


if __name__ == '__main__':
    build_proposal_vn('Proposal_2pages.docx')
    print('Rewritten: Proposal_2pages.docx')
