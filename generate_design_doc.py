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
    p.paragraph_format.space_after = Pt(4)


def p_subtitle(doc, text):
    p = doc.add_paragraph(text)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)


def p_kv(doc, k, v):
    p = doc.add_paragraph()
    r1 = p.add_run(k)
    r1.bold = True
    p.add_run(v)


def p_h(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = True
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)


def p_body(doc, text, after=3):
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(after)


def p_bullet(doc, text):
    p = doc.add_paragraph(text, style='List Bullet')
    p.paragraph_format.space_after = Pt(0)


def build_design_doc(output_path):
    doc = Document()
    set_default_font(doc, 'Times New Roman', 12)
    sec = doc.sections[0]
    set_doc_margins(sec, 2.0, 2.0, 2.5, 2.0)

    project_title = '2PC with Presumed Abort (PA): “E-Commerce Checkout”'

    p_title(doc, 'TÀI LIỆU THIẾT KẾ HỆ THỐNG (DESIGN DOCUMENT)')
    p_subtitle(doc, project_title)

    p_kv(doc, 'Sinh viên: ', 'Lê Vũ Hảo (N23DCCN154)')
    p_kv(doc, 'Giảng viên: ', 'Lê Hà Thanh')
    p_kv(doc, 'Môn học: ', 'Cơ sở dữ liệu phân tán')

    doc.add_paragraph()

    p_h(doc, '1. Tổng quan & mục tiêu')
    p_body(doc, 'Hệ thống mô phỏng một cơ sở dữ liệu phân tán cho quy trình “E-Commerce Checkout”, trong đó một giao dịch checkout phải cập nhật đồng thời 3 site dữ liệu độc lập. Mục tiêu là cài đặt giao thức cam kết phân tán Two-Phase Commit (2PC) có tối ưu Presumed Abort (PA) và chứng minh hiệu quả giảm “log force-writes” so với Basic 2PC.')

    p_h(doc, '2. Thành phần & vai trò các node')
    p_body(doc, 'Hệ thống gồm tối thiểu 3 participant site dữ liệu và 1 Coordinator điều phối:')
    p_bullet(doc, 'Order site (Order_Header): tạo/đổi trạng thái đơn hàng của phiên checkout.')
    p_bullet(doc, 'Inventory site (Inventory_Stock): kiểm tra và giữ tồn kho cho sản phẩm trong đơn.')
    p_bullet(doc, 'Payment site (Payment_Status): tạo/đổi trạng thái thanh toán của đơn hàng.')
    p_bullet(doc, 'Coordinator: nhận yêu cầu checkout, khởi tạo transaction, gửi PREPARE và phát quyết định COMMIT/ABORT.')

    p_h(doc, '3. Mô hình dữ liệu & phân mảnh')
    p_body(doc, 'Dữ liệu được phân mảnh theo site sở hữu (mỗi site quản lý một phần dữ liệu riêng biệt). Bộ dữ liệu yêu cầu gồm 3 bảng phân tán:')
    p_bullet(doc, 'Order_Header(order_id, customer_id, total_amount, status, created_at, ...)')
    p_bullet(doc, 'Inventory_Stock(product_id, stock, reserved, ...)')
    p_bullet(doc, 'Payment_Status(payment_id, order_id, amount, status, method, ...)')
    p_body(doc, 'Mỗi site lưu trữ cục bộ (ví dụ SQLite) và có transaction log riêng để mô phỏng recovery.')

    p_h(doc, '4. Giao tiếp liên node')
    p_body(doc, 'Coordinator và các participant giao tiếp qua REST API (HTTP). Mỗi site chạy service riêng (port riêng). Thông điệp chính: PREPARE, COMMIT, ABORT; phản hồi: VOTE_COMMIT/VOTE_ABORT và ACK.')

    p_h(doc, '5. Luồng xử lý giao dịch (2PC)')
    p_body(doc, 'Pha 0 – Khởi tạo: Coordinator tạo transaction_id và gửi yêu cầu chuẩn bị tới 3 participant.')
    p_body(doc, 'Pha 1 – PREPARE/VOTING:')
    p_bullet(doc, 'Order: tạo bản ghi Order_Header ở trạng thái PENDING và ghi log “prepare”.')
    p_bullet(doc, 'Inventory: kiểm tra tồn kho; nếu đủ thì “reserve” và ghi log prepare; nếu không đủ thì vote abort.')
    p_bullet(doc, 'Payment: tạo Payment_Status PENDING và ghi log prepare (hoặc kiểm tra điều kiện thanh toán giả lập).')
    p_body(doc, 'Coordinator thu phiếu: nếu tất cả vote commit ⇒ quyết định COMMIT; nếu có ít nhất 1 vote abort/timeout ⇒ quyết định ABORT.')
    p_body(doc, 'Pha 2 – DECISION:')
    p_bullet(doc, 'COMMIT: Coordinator gửi COMMIT; các site áp dụng thay đổi cuối cùng (Order CONFIRMED, trừ stock, Payment SUCCESS) và ACK.')
    p_bullet(doc, 'ABORT: Coordinator gửi ABORT; các site rollback/huỷ reserve và đặt trạng thái FAILED/CANCELLED tương ứng rồi ACK.')

    p_h(doc, '6. Logging, Presumed Abort & Recovery')
    p_body(doc, 'Logging: Mỗi site ghi log trạng thái transaction (PREPARED/COMMITTED/ABORTED) và thống kê số lần log write/force-write (disk I/O).')
    p_body(doc, 'Presumed Abort: Theo yêu cầu đề tài, Coordinator không cần force-write log ABORT xuống đĩa. Mặc định transaction là abort trừ khi có bằng chứng commit bền vững. Do đó đường đi ABORT giảm số lần force-write so với Basic 2PC.')
    p_body(doc, 'Recovery (mô phỏng): Khi node bị kill giữa transaction, khi khởi động lại, node đọc log để khôi phục trạng thái. Với PA, nếu không thấy commit record hợp lệ cho transaction_id thì xử lý theo hướng ABORT an toàn.')

    p_h(doc, '7. Benchmark, metrics & kịch bản demo')
    p_body(doc, 'Benchmark bắt buộc: chạy tự động 100 giao dịch COMMIT thành công và 100 giao dịch ABORT. Thu thập:')
    p_bullet(doc, 'Tổng số log write/force-write (disk I/O) của Coordinator và participant')
    p_bullet(doc, 'Thời gian xử lý giao dịch (latency)')
    p_bullet(doc, 'So sánh Basic 2PC và 2PC + Presumed Abort về số “Log Force-Writes”')
    p_body(doc, 'Kịch bản demo: (1) commit thành công; (2) abort do inventory không đủ; (3) kill 1 node giữa PREPARE; (4) bật lại và quan sát recovery; (5) hiển thị log/metrics để quay video 3–5 phút.')

    doc.save(output_path)


if __name__ == '__main__':
    build_design_doc('Design_Document_2pages.docx')
    print('Generated: Design_Document_2pages.docx')
