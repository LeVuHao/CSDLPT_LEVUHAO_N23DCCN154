from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.shared import OxmlElement, qn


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

    # ensure eastAsia font too
    rFonts = style.element.rPr.rFonts
    rFonts.set(qn('w:ascii'), name)
    rFonts.set(qn('w:hAnsi'), name)
    rFonts.set(qn('w:eastAsia'), name)
    rFonts.set(qn('w:cs'), name)


def add_title(doc, text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(16)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER


def add_meta_line(doc, label, value):
    p = doc.add_paragraph()
    r1 = p.add_run(label)
    r1.bold = True
    p.add_run(value)


def add_heading_numbered(doc, num, text):
    p = doc.add_paragraph()
    r = p.add_run(f"{num}. {text}")
    r.bold = True


def add_body(doc, text):
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(6)


def build_proposal(output_path):
    doc = Document()
    set_default_font(doc, 'Times New Roman', 12)
    sec = doc.sections[0]
    set_doc_margins(sec, 2.0, 2.0, 2.5, 2.0)

    # Title block
    add_title(doc, 'Distributed Database Project Proposal')
    p = doc.add_paragraph('Course: Cơ sở dữ liệu (Distributed Database Project)')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)

    add_meta_line(doc, 'Student: ', 'Lê Vũ Hảo (N23DCCN154)')
    add_meta_line(doc, 'Instructor: ', 'Lê Hà Thanh')
    add_meta_line(doc, 'Project Category/ID: ', 'Topic #32: Transaction Processing & Recovery')
    add_meta_line(doc, 'Due Date: ', '[Insert Date - Week 3]')

    doc.add_paragraph()

    # Sections following template
    add_heading_numbered(doc, 1, 'Project Identity')
    add_body(doc, 'Team Name: N23DCCN154')
    add_body(doc, 'Team Members: Lê Vũ Hảo (N23DCCN154)')
    add_body(doc, 'Project Title: Two-Phase Commit (2PC) with Presumed Abort for an E-commerce Order Workflow')

    add_heading_numbered(doc, 2, 'Objective & Problem Statement')
    add_body(doc, 'The “Why”: In distributed transaction processing, coordinating atomic commit across multiple sites is challenging under latency and failures. This project implements and evaluates 2PC with the Presumed Abort optimization to reduce logging and recovery overhead for aborting transactions.')
    add_body(doc, 'Core Logic: Implement a Coordinator driving the 2PC protocol across three participants (Order, Inventory, Payment). Each participant executes local actions, votes YES/NO in the PREPARE phase, then commits or aborts in the DECISION phase with basic crash/failure simulation.')

    add_heading_numbered(doc, 3, 'Dataset Specification')
    add_body(doc, 'Source: Synthetic dataset generated for demo (optionally import Olist e-commerce dataset).')
    add_body(doc, 'Size: ~1,000 orders / ~1,000 payments / ~1,000 inventory rows (configurable).')
    add_body(doc, 'Schema (key attributes): Orders(order_id, customer_id, total_amount, status), Inventory(product_id, stock, reserved), Payments(payment_id, order_id, amount, status).')
    add_body(doc, 'Fragmentation Strategy: Horizontal partitioning by site ownership (each table stored at its corresponding site as an independent SQLite database).')

    add_heading_numbered(doc, 4, 'System Architecture')
    add_body(doc, 'Nodes: 4 processes – 1 Coordinator + 3 participant sites (Order, Inventory, Payment).')
    add_body(doc, 'Communication Layer: HTTP/REST (Flask) between Coordinator and sites for PREPARE/COMMIT/ABORT messages.')
    add_body(doc, 'Storage: Separate SQLite database per site, including a lightweight log for transaction states and metrics.')

    add_heading_numbered(doc, 5, 'Tech Stack & Implementation Plan')
    add_body(doc, 'Programming Language: Python 3')
    add_body(doc, 'Deployment: Localhost multi-process services (optional Dockerization).')
    add_body(doc, 'Libraries/Frameworks: Flask for networking, sqlite3 for storage, python-docx for reporting, matplotlib (optional) for plots.')

    add_heading_numbered(doc, 6, 'Success Metrics & Analysis')
    add_body(doc, 'Quantitative Metrics: (1) End-to-end transaction latency, (2) Number of log writes/force-syncs, (3) Commit/abort rate under induced failures.')
    add_body(doc, 'Failure Scenario: Simulate participant crash or network timeout during PREPARE/DECISION to observe blocking behavior and validate recovery semantics under Presumed Abort.')

    add_heading_numbered(doc, 7, 'Project Milestones')
    add_body(doc, 'Milestone 1 (Week 5): Environment setup, dataset generation, and per-site storage initialized.')
    add_body(doc, 'Milestone 2 (Week 8): Implement Coordinator + participant APIs; 2PC happy path working.')
    add_body(doc, 'Milestone 3 (Week 12): Failure injection, recovery behavior, benchmarking, and report finalization.')

    doc.save(output_path)


def build_analysis(output_path):
    doc = Document()
    set_default_font(doc, 'Times New Roman', 12)
    sec = doc.sections[0]
    set_doc_margins(sec, 2.0, 2.0, 2.5, 2.0)

    add_title(doc, 'The Analysis: Design Justification (Özsu & Valduriez)')
    p = doc.add_paragraph('Project: Two-Phase Commit (2PC) with Presumed Abort for an E-commerce Order Workflow')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)

    add_meta_line(doc, 'Student: ', 'Lê Vũ Hảo (N23DCCN154)')
    add_meta_line(doc, 'Instructor: ', 'Lê Hà Thanh')
    doc.add_paragraph()

    # Structured analysis
    add_heading_numbered(doc, 1, 'Problem Context (Distributed Transaction Processing)')
    add_body(doc, 'Following Özsu & Valduriez, a distributed DBMS must provide correctness (atomicity, consistency, isolation, durability) while coping with distribution transparency costs such as communication latency and partial failures. In a multi-site order workflow, a single logical transaction spans autonomous resource managers, so atomic commit becomes the central problem.')

    add_heading_numbered(doc, 2, 'Why 2PC (Atomic Commit Protocol)')
    add_body(doc, '2PC is a standard atomic commit protocol that ensures all participants reach a consistent decision (commit or abort). It separates voting (PREPARE) from decision (COMMIT/ABORT). This design is appropriate when strong atomicity is required across sites and when a coordinator can be used to serialize the decision.')
    add_body(doc, 'Trade-off: Özsu & Valduriez highlight the blocking nature of 2PC under coordinator failure, and the protocol’s sensitivity to delays (participants may hold locks/resources while waiting). The project therefore includes failure injection to observe blocking and to measure performance impact.')

    add_heading_numbered(doc, 3, 'Why Presumed Abort (Logging Optimization)')
    add_body(doc, 'Presumed Abort reduces logging overhead by assuming transactions abort unless a commit record exists. This matches typical workloads where a fraction of transactions abort due to validation failures (e.g., out-of-stock inventory). As described in the theory, presumed outcomes can reduce forced log writes for abort paths and accelerate recovery because missing commit evidence implies abort.')
    add_body(doc, 'Design implication: The coordinator and participants record durable state primarily for commit, while abort may require minimal/no forced logging, improving throughput under high abort rates.')

    add_heading_numbered(doc, 4, 'Data Placement & Fragmentation Rationale')
    add_body(doc, 'The system uses fragmentation by ownership: orders at Order site, inventory at Inventory site, payments at Payment site. This aligns with distributed design principles where data is placed close to the primary access path to reduce remote I/O. In Özsu & Valduriez terms, this is a pragmatic distribution of relations to match transaction locality and simplify concurrency control within each site.')

    add_heading_numbered(doc, 5, 'Communication Model & Autonomy')
    add_body(doc, 'Sites communicate via request/response messages (HTTP/REST). This models message delays and failures while keeping implementation tractable. Each site is autonomous with its own storage and log, which reflects the multi-database / distributed DBMS setting emphasized by Özsu & Valduriez, where local DBMSs execute subtransactions and the coordinator manages global atomicity.')

    add_heading_numbered(doc, 6, 'Correctness Criteria & Failure Handling')
    add_body(doc, 'Correctness is evaluated via: (1) atomicity—no partial commit across sites; (2) durability—commit decisions persist; (3) recovery semantics—after crashes, sites reconcile using log evidence under presumed abort. Failures include participant crash, coordinator crash (to expose blocking), and network timeouts. Metrics capture latency and logging I/O to connect implementation outcomes to theoretical trade-offs.')

    add_heading_numbered(doc, 7, 'Evaluation Plan (Linking Theory to Measurements)')
    add_body(doc, 'The evaluation follows the theory’s emphasis on communication and logging costs: compare basic 2PC vs presumed abort by measuring log writes and forced syncs, plus transaction latency under varying network delay and abort probability. The hypothesis is that presumed abort reduces I/O overhead on abort-heavy workloads while maintaining the same atomicity guarantees.')

    doc.save(output_path)


if __name__ == '__main__':
    build_proposal('Proposal_2pages.docx')
    build_analysis('The_Analysis_Ozsu_Valduriez.docx')
    print('Generated: Proposal_2pages.docx, The_Analysis_Ozsu_Valduriez.docx')
