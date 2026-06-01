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
    r.font.size = Pt(13)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)


def p_body(doc, text, after=4):
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(after)


def p_bullet(doc, text):
    p = doc.add_paragraph(text, style='List Bullet')
    p.paragraph_format.space_after = Pt(0)


def build_analysis_vn(output_path):
    doc = Document()
    set_default_font(doc, 'Times New Roman', 12)
    sec = doc.sections[0]
    set_doc_margins(sec, 2.0, 2.0, 2.5, 2.0)

    project_title = '2PC with Presumed Abort (PA): “E-Commerce Checkout”'

    p_title(doc, 'BÁO CÁO PHÂN TÍCH THIẾT KẾ (THE ANALYSIS)')
    p_subtitle(doc, 'Biện minh lựa chọn thiết kế theo lý thuyết Özsu & Valduriez')

    p_kv(doc, 'Đề tài: ', project_title)
    p_kv(doc, 'Sinh viên: ', 'Lê Vũ Hảo (N23DCCN154)')
    p_kv(doc, 'Giảng viên: ', 'Lê Hà Thanh')

    p_body(doc, 'Tài liệu này giải thích và biện minh các lựa chọn thiết kế của hệ thống mô phỏng CSDL phân tán cho bài toán “E-Commerce Checkout”, dựa trên các khái niệm cốt lõi trong Özsu & Valduriez (Distributed Database Systems): quản lý giao dịch phân tán, giao thức atomic commit, logging/recovery, và đánh đổi hiệu năng dưới lỗi/độ trễ mạng.')

    p_h(doc, '1. Bài toán và tiêu chí đúng đắn (Correctness)')
    p_body(doc, 'Trong checkout thương mại điện tử, một “giao dịch logic” có thể bao gồm: (i) tạo/đổi trạng thái đơn hàng (Order), (ii) trừ/giữ tồn kho (Inventory), (iii) ghi nhận trạng thái thanh toán (Payment). Đây là các tài nguyên độc lập trên các site khác nhau. Theo lý thuyết CSDL phân tán, tính đúng đắn cần đảm bảo tối thiểu:')
    p_bullet(doc, 'Atomicity xuyên site: hoặc cả 3 site cùng commit, hoặc tất cả cùng abort (không có partial commit).')
    p_bullet(doc, 'Durability: khi đã commit thì quyết định commit phải bền vững trước lỗi.')
    p_bullet(doc, 'Consistency nghiệp vụ: không xuất hiện trạng thái “đã thanh toán nhưng không có order”, “trừ kho nhưng order bị hủy”, v.v.')
    p_body(doc, 'Các tiêu chí này dẫn đến yêu cầu về một giao thức atomic commit và cơ chế log/recovery phù hợp.')

    p_h(doc, '2. Lý do chọn Two-Phase Commit (2PC)')
    p_body(doc, 'Özsu & Valduriez xem 2PC là giao thức atomic commit kinh điển trong môi trường phân tán: Coordinator thu phiếu (voting) rồi phát quyết định (decision). Lý do chọn 2PC cho đề tài:')
    p_bullet(doc, 'Phù hợp với mô hình “1 coordinator – nhiều participant” trong mô phỏng.')
    p_bullet(doc, 'Đảm bảo atomicity mạnh: mọi participant đi tới cùng quyết định commit/abort.')
    p_bullet(doc, 'Dễ quan sát và đo lường chi phí: số lần ghi log, số lần force-write, độ trễ do round-trip mạng.')
    p_body(doc, 'Đánh đổi quan trọng trong lý thuyết: 2PC có thể bị “blocking” khi Coordinator hỏng sau khi participant đã PREPARE (đang chờ quyết định). Vì vậy hệ thống cần mô phỏng lỗi (kill node/timeout) để thể hiện rõ đánh đổi này.')

    p_h(doc, '3. Presumed Abort (PA) và lý do tối ưu hóa logging')
    p_body(doc, 'Presumed Abort là một tối ưu logging/recovery dựa trên “presumed outcome”: mặc định transaction là ABORT trừ khi có bằng chứng bền vững của COMMIT. Trong Özsu & Valduriez, mục tiêu của presumed outcome là giảm chi phí I/O bắt buộc (force-write) trên đường đi phổ biến.')
    p_body(doc, 'Với đề tài này, yêu cầu rõ: Coordinator không cần force-write abort log xuống đĩa khi transaction bị hủy. Điều này làm giảm “log force-writes”, đặc biệt khi workload có nhiều ABORT (ví dụ: inventory không đủ hàng).')
    p_body(doc, 'Hệ quả thiết kế quan trọng:')
    p_bullet(doc, 'Đường đi ABORT: tối thiểu hoá ghi log bền vững ở Coordinator (giảm force-sync).')
    p_bullet(doc, 'Đường đi COMMIT: vẫn cần bằng chứng commit bền vững để đảm bảo durability và recovery chính xác.')
    p_bullet(doc, 'Khi recovery: nếu không thấy commit record thì suy ra abort an toàn (fail-safe).')

    p_h(doc, '4. Mô hình dữ liệu, phân mảnh và tính tự trị (Autonomy)')
    p_body(doc, 'Theo yêu cầu đề tài, dữ liệu được phân tán tại 3 site với 3 bảng: Order_Header, Inventory_Stock, Payment_Status. Thiết kế này tương thích với quan điểm của Özsu & Valduriez về phân phối dữ liệu theo locality và tính tự trị của site:')
    p_bullet(doc, 'Mỗi site quản lý dữ liệu và log riêng (local autonomy), mô phỏng đúng bối cảnh phân tán.')
    p_bullet(doc, 'Phân mảnh theo “ownership” giúp giảm truy cập dữ liệu từ xa trong xử lý cục bộ của từng nghiệp vụ.')
    p_body(doc, 'Điểm phải trả: để đảm bảo atomicity xuyên site, ta cần 2PC và phải chấp nhận chi phí giao tiếp + khả năng blocking dưới lỗi.')

    p_h(doc, '5. Mô hình giao tiếp và tác động của độ trễ mạng')
    p_body(doc, 'Giao tiếp Coordinator–participant theo request/response (REST/HTTP) mô phỏng chi phí communication trong hệ phân tán. Theo lý thuyết, chi phí thời gian của 2PC chịu ảnh hưởng bởi:')
    p_bullet(doc, 'Số vòng RTT: tối thiểu 2 vòng (prepare + decision), chưa kể ACK.')
    p_bullet(doc, 'Timeout và retry có thể làm tăng độ trễ và tăng xác suất ABORT.')
    p_bullet(doc, 'Độ trễ mạng làm kéo dài thời gian giữ tài nguyên/khóa (nếu có), làm giảm concurrency.')
    p_body(doc, 'Vì vậy trong đánh giá, latency end-to-end và abort rate dưới các điều kiện lỗi/timeout là các chỉ số quan trọng.')

    p_h(doc, '6. Logging & Recovery: biện minh theo cơ chế WAL/redo-undo')
    p_body(doc, 'Özsu & Valduriez nhấn mạnh vai trò của logging (WAL) để khôi phục sau lỗi. Trong mô phỏng, mỗi site có transaction log (trạng thái PREPARED/COMMITTED/ABORTED) và bộ đếm I/O (log write, force-write).')
    p_body(doc, 'Kịch bản kill node giữa transaction là bắt buộc để chứng minh tính bền vững của quyết định và khả năng khôi phục trạng thái. Với Presumed Abort, nếu một transaction chưa có commit evidence thì phục hồi theo hướng abort là an toàn, tránh tạo “commit ma”.')
    p_body(doc, 'Lưu ý về đúng đắn: PA chỉ tối ưu đường đi abort ở Coordinator; participants vẫn cần ghi nhận trạng thái cần thiết để đảm bảo không làm sai lệch quyết định toàn cục khi đã PREPARE.')

    p_h(doc, '7. Thiết kế benchmark & metrics (bám yêu cầu giảng viên)')
    p_body(doc, 'Yêu cầu bắt buộc của đề tài: đo mức giảm số lần “Log Force-Writes” khi dùng Presumed Abort so với Basic 2PC. Thiết kế đo lường gồm:')
    p_bullet(doc, 'Chạy 100 giao dịch COMMIT thành công và 100 giao dịch ABORT (do inventory không đủ/điều kiện fail).')
    p_bullet(doc, 'Đếm tổng số thao tác disk I/O hoặc log write/force-write ở Coordinator và các site.')
    p_bullet(doc, 'So sánh 2 cấu hình: Basic 2PC vs 2PC + Presumed Abort (giữ nguyên workload).')
    p_body(doc, 'Kỳ vọng theo lý thuyết:')
    p_bullet(doc, 'Với ABORT-heavy workload, PA giảm rõ rệt force-write tại Coordinator (vì bỏ abort force-log).')
    p_bullet(doc, 'Với COMMIT path, chênh lệch nhỏ hơn do commit vẫn cần log bền vững.')

    p_h(doc, '8. Phân tích rủi ro/đánh đổi & cách trình bày trong demo')
    p_body(doc, 'Các đánh đổi chính theo Özsu & Valduriez và cách chứng minh trong demo video 3–5 phút:')
    p_bullet(doc, 'Blocking của 2PC: kill coordinator/participant tại thời điểm nhạy cảm (sau PREPARE) để quan sát trạng thái chờ quyết định.')
    p_bullet(doc, 'Chi phí logging: hiển thị thống kê log force-writes của Basic 2PC vs PA cho 100 commit/100 abort.')
    p_bullet(doc, 'Trade-off độ trễ: cho thấy latency tăng theo timeout/độ trễ mạng và lý do (thêm RTT, retry).')
    p_bullet(doc, 'Tính đúng đắn: trình diễn 1 commit thành công và 1 abort do hết hàng, đảm bảo không có trạng thái “lệch”.')

    p_h(doc, '9. Kết luận')
    p_body(doc, 'Thiết kế 2PC + Presumed Abort phù hợp với mục tiêu đề tài: vừa đảm bảo atomicity xuyên site, vừa đo lường được lợi ích tối ưu hóa logging (giảm log force-writes trên đường đi abort). Theo lý thuyết Özsu & Valduriez, hệ thống thể hiện rõ đánh đổi cốt lõi của giao dịch phân tán: chi phí giao tiếp và khả năng blocking dưới lỗi vs tính đúng đắn và độ bền vững của cam kết toàn cục.')

    doc.save(output_path)


if __name__ == '__main__':
    build_analysis_vn('The_Analysis_Ozsu_Valduriez_UPDATED.docx')
    print('Generated: The_Analysis_Ozsu_Valduriez_UPDATED.docx')
