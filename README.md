# 2PC Presumed Abort — Distributed Transaction Demo

<p align="center">
  <img src="https://img.shields.io/badge/Topic-32%20Transaction%20Processing-6366f1?style=for-the-badge" alt="Topic">
  <img src="https://img.shields.io/badge/Category-3%20Recovery-8b5cf6?style=for-the-badge" alt="Category">
  <img src="https://img.shields.io/badge/Python-3.10+-10b981?style=for-the-badge" alt="Python">
  <img src="https://img.shields.io/badge/Flask-REST-bb2649?style=for-the-badge" alt="Flask">
</p>

<p align="center">
  <strong>Đồ án môn: Xử lý Giao dịch Phân tán & Phục hồi</strong><br>
  So sánh <strong>Presumed Abort</strong> vs <strong>Basic 2PC</strong> qua số thao tác ghi log
</p>

---

## 📋 Mục lục

- [Giới thiệu](#-giới-thiệu)
- [Kiến trúc hệ thống](#-kiến-trúc-hệ-thống)
- [Giao thức Two-Phase Commit (2PC)](#-giao-thức-two-phase-commit-2pc)
- [Tối ưu Presumed Abort](#-tối-ưu-presumed-abort)
- [Mô hình ghi log](#-mô-hình-ghi-log)
- [Cài đặt & Chạy](#-cài-đặt--chạy)
- [Web Dashboard](#-web-dashboard)
- [API Reference](#-api-reference)
- [Benchmark & Kết quả](#-benchmark--kết-quả)
- [Cấu trúc dự án](#-cấu-trúc-dự-án)

---

## 🎯 Giới thiệu

Hệ thống **2PC Presumed Abort** là đồ án minh họa giao thức **Two-Phase Commit (2PC)** trong xử lý giao dịch phân tán, kết hợp tối ưu **Presumed Abort** để giảm số thao tác ghi log khi giao dịch bị hủy (abort).

### 🎯 Mục tiêu

- Hiểu và triển khai giao thức **Two-Phase Commit (2PC)**
- So sánh hiệu năng giữa **Basic 2PC** và **Presumed Abort**
- Đo lường số thao tác ghi log (I/O) cho mỗi loại giao dịch
- Xây dựng hệ thống phân tán hoàn chỉnh với **5 service độc lập**

### 📊 Workflow E-commerce

```
┌──────────┐     ┌──────────┐     ┌──────────┐
│  Order   │     │Inventory │     │ Payment  │
│  Site    │     │  Site    │     │  Site    │
│ :8001    │     │ :8002    │     │ :8003    │
└────┬─────┘     └────┬─────┘     └────┬─────┘
     │                │                │
     └────────────────┼────────────────┘
                      │
              ┌───────┴───────┐
              │  Coordinator  │
              │   :9000/:9001 │
              └───────────────┘
```

---

## 🏗 Kiến trúc hệ thống

Hệ thống gồm **5 service chạy độc lập**:

| Service | Port | Vai trò | Database |
|---------|------|---------|----------|
| **PA Coordinator** | `:9000` | Coordinator Presumed Abort | — |
| **Basic Coordinator** | `:9001` | Coordinator Basic 2PC (baseline) | — |
| **Order Site** | `:8001` | Quản lý đơn hàng | `order_site.db` |
| **Inventory Site** | `:8002` | Quản lý tồn kho | `inventory_site.db` |
| **Payment Site** | `:8003` | Xử lý thanh toán | `payment_site.db` |

### Các thành phần

- **`src/coordinator/coordinator.py`** — Triển khai Presumed Abort coordinator
- **`src/coordinator/basic_coordinator.py`** — Triển khai Basic 2PC coordinator
- **`src/sites/`** — 3 participant site (Order, Inventory, Payment)
- **`src/database/db_manager.py`** — SQLite wrapper với transaction logging
- **`src/common/logger.py`** — Metrics collector (đếm log writes & force-syncs)
- **`web_dashboard.py`** — Flask web UI trên port 5000

---

## 🔄 Giao thức Two-Phase Commit (2PC)

### Phase 1: Voting (Prepare)

```
Client                    Coordinator                Sites
  │                           │                      │
  │──── Submit TX ────────────▶│                      │
  │                           │──── PREPARE ─────────▶│
  │                           │                      │
  │                           │◀─── Vote ────────────│
  │                           │   (YES / NO)         │
```

1. Coordinator nhận yêu cầu từ client
2. Gửi `PREPARE` đến tất cả participants (parallel)
3. Mỗi site thực thi operations và vote:
   - **YES** = sẵn sàng commit
   - **NO** = phải abort (ví dụ: sản phẩm không tồn tại)

### Phase 2: Decision (Commit/Abort)

```
                    Coordinator                Sites
                      │                        │
                      ▼                        │
              ┌───────────────┐                │
              │   Decision    │                │
              │ ALL YES → C   │                │
              │ ANY NO → A    │                │
              └───────┬───────┘                │
                      │                        │
              ┌───────┴───────┐                │
              ▼               ▼                │
        ┌──────────┐    ┌──────────┐           │
        │  COMMIT  │    │  ABORT   │           │
        └────┬─────┘    └────┬─────┘           │
             │──── COMMIT ──▶│                  │
             │──── COMMIT ──▶│                  │
             │──── COMMIT ──▶│                  │
```

---

## ⚡ Tối ưu Presumed Abort

### Vấn đề

Trong **Basic 2PC**, khi coordinator quyết định **ABORT**, nó **luôn ghi ABORT log**:

```
BEGIN | TXN_001 | ABORT | 2026-06-01  ← coordinator ghi log ABORT
```

### Giải pháp Presumed Abort

> *"Khi recovery, không tìm thấy COMMIT log = coi như đã ABORT"*

- **Không ghi ABORT log** khi quyết định ABORT
- Khi recovery kiểm tra: **không có COMMIT log → tự động coi là ABORT**
- Tiết kiệm 1 thao tác ghi log cho mỗi giao dịch abort

### So sánh

| Đặc điểm | Basic 2PC | Presumed Abort |
|-----------|-----------|----------------|
| Ghi COMMIT log | ✅ Có | ✅ Có |
| Ghi ABORT log | ✅ Có | ❌ Không |
| Recovery: không COMMIT log | Coi như ABORT | Coi như ABORT |

---

## 📝 Mô hình ghi log

### Cấu trúc ghi log (3 participants)

```
┌─────────────────────────────────────────────────────┐
│              PRESUMED ABORT vs BASIC 2PC            │
├──────────────┬──────────┬─────────┬─────────────────┤
│    Phase     │Coordinator│ Site 1-3│  Total / TX    │
├──────────────┼──────────┼─────────┼─────────────────┤
│              │          │         │                 │
│  COMMIT      │          │         │                 │
│  (both PA &  │BEGIN=1   │PREPARE=1│                 │
│   Basic)     │COMMIT=1  │COMMIT=1 │                 │
│              │END=1     │         │                 │
│              │  = 3     │  = 2 ea │  ▶ 9 writes   │
├──────────────┼──────────┼─────────┼─────────────────┤
│  ABORT       │          │         │                 │
│  Basic 2PC   │BEGIN=1   │PREPARE=1│                 │
│              │ABORT=1   │ABORT=1  │                 │
│              │END=1     │         │                 │
│              │  = 3     │  = 2 ea │  ▶ 9 writes   │
├──────────────┼──────────┼─────────┼─────────────────┤
│  ABORT       │          │         │                 │
│  Presumed    │BEGIN=1   │PREPARE=1│                 │
│  Abort       │END=1     │         │                 │
│              │ABORT=0 ❌│ABORT=0 ❌│                 │
│              │  = 2     │  = 1 ea │  ▶ 5 writes   │
└──────────────┴──────────┴─────────┴─────────────────┘
```

### Chi tiết theo Phase

#### ✅ COMMIT (cả PA & Basic giống nhau) — **9 writes/tx**

| Thành phần | Ghi log | Số lần |
|-----------|---------|---------|
| Coordinator | BEGIN, COMMIT, END | 3 |
| Site 1 | PREPARE, COMMIT | 2 |
| Site 2 | PREPARE, COMMIT | 2 |
| Site 3 | PREPARE, COMMIT | 2 |
| **Tổng** | | **9** |

#### ❌ ABORT — Basic 2PC — **9 writes/tx**

| Thành phần | Ghi log | Số lần |
|-----------|---------|---------|
| Coordinator | BEGIN, **ABORT**, END | 3 |
| Site 1 | PREPARE, **ABORT** | 2 |
| Site 2 | PREPARE, **ABORT** | 2 |
| Site 3 | PREPARE, **ABORT** | 2 |
| **Tổng** | | **9** |

#### ❌ ABORT — Presumed Abort — **5 writes/tx**

| Thành phần | Ghi log | Số lần |
|-----------|---------|---------|
| Coordinator | BEGIN, END | 2 |
| Site 1 | PREPARE | 1 |
| Site 2 | PREPARE | 1 |
| Site 3 | PREPARE | 1 |
| **Tổng** | | **5** |

### 💡 Kết luận

> **Presumed Abort tiết kiệm 4 writes/tx trên path ABORT**
> = Giảm **~44%** thao tác ghi log cho các giao dịch bị hủy

---

## 🚀 Cài đặt & Chạy

### Yêu cầu

- **Python 3.10+**
- **pip** package manager

### 1. Cài đặt dependencies

```bash
pip install -r requirements.txt
```

### 2. Khởi động toàn bộ hệ thống

```bash
# Terminal 1: Khởi động 5 services
python start_all_services.py
```

Output:
```
================================================================
   2PC DISTRIBUTED TRANSACTION SYSTEM
   Starting all services...
================================================================
✓ Order Site     : http://localhost:8001
✓ Inventory Site : http://localhost:8002
✓ Payment Site   : http://localhost:8003
✓ PA Coordinator : http://localhost:9000
✓ Basic Coord    : http://localhost:9001
All services started!
```

### 3. Mở Web Dashboard

```bash
# Terminal 2: Khởi động dashboard
python web_dashboard.py
```

Mở trình duyệt: **http://localhost:5000**

### 4. Hoặc sử dụng Interactive Menu

```bash
python main.py
```

```
╔══════════════════════════════════════════════╗
║   2PC PRESUMED ABORT - INTERACTIVE MENU     ║
╠══════════════════════════════════════════════╣
║  1. Start All Services                      ║
║  2. Test COMMIT Transaction                 ║
║  3. Test ABORT Transaction                  ║
║  4. Run Benchmark (10 transactions)         ║
║  5. View Logs & Metrics                     ║
║  6. Reset Database                         ║
║  0. Exit                                   ║
╚══════════════════════════════════════════════╝
Select option:
```

### 5. Chạy Unit Tests

```bash
# Đảm bảo services đang chạy
python tests/test_presumed_abort.py
```

---

## 🌐 Web Dashboard

Dashboard cung cấp giao diện trực quan để:

### Panel Presumed Abort (`:9000`)
- Xem mô hình ghi log
- Chạy **COMMIT** → +9 writes
- Chạy **ABORT** → +5 writes (không ghi ABORT log)
- Xem metrics: Total TX, Committed, Aborted, Total Writes

### Panel Basic 2PC (`:9001`)
- Xem mô hình ghi log
- Chạy **COMMIT** → +9 writes
- Chạy **ABORT** → +9 writes (có ghi ABORT log)
- Xem metrics tương tự

### Comparison Table
- Bảng chi tiết so sánh từng phase, từng site
- Highlight điểm khác biệt giữa PA và Basic

### Services Status
- Kiểm tra online/offline của 5 services
- Tự động refresh mỗi 10 giây

---

## 📡 API Reference

### PA Coordinator — `http://localhost:9000`

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `GET` | `/status` | Health check |
| `POST` | `/transaction/submit` | Submit giao dịch |
| `GET` | `/transaction/<id>/status` | Trạng thái giao dịch |
| `GET` | `/metrics` | I/O metrics |
| `POST` | `/reset` | Reset metrics |
| `GET` | `/recovery?transaction_id=X` | Recovery interface |

### Basic Coordinator — `http://localhost:9001`
(Các endpoint giống PA Coordinator)

### Sites — `http://localhost:8001-8003`

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `GET` | `/status` | Site status |
| `POST` | `/prepare` | Prepare phase |
| `POST` | `/commit` | Commit phase |
| `POST` | `/abort` | Abort phase |
| `GET` | `/recovery` | Recovery check |

### Submit Transaction

```bash
curl -X POST http://localhost:9000/transaction/submit \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "TXN_001",
    "participants": [1, 2, 3],
    "operations": [
      {"type": "INSERT_ORDER", "site_id": 1, "order_id": 10001, "customer_id": 5001, "total_amount": 99.99},
      {"type": "RESERVE_INVENTORY", "site_id": 2, "product_id": 200, "quantity": 1},
      {"type": "INSERT_PAYMENT", "site_id": 3, "payment_id": 30001, "order_id": 10001, "amount": 99.99}
    ]
  }'
```

### Response

```json
{
  "transaction_id": "TXN_001",
  "status": "committed",
  "duration_ms": 45.23,
  "votes": {"1": true, "2": true, "3": true}
}
```

---

## 📊 Benchmark & Kết quả

### Cách đọc kết quả

| Metric | Presumed Abort | Basic 2PC | Improvement |
|--------|---------------|-----------|-------------|
| COMMIT writes/tx | 9 | 9 | 0% |
| ABORT writes/tx | **5** | **9** | **44%** |

### Ví dụ

Sau **10 giao dịch** (7 COMMIT + 3 ABORT):

| Protocol | Tổng writes |
|----------|-------------|
| Basic 2PC | (7×9) + (3×9) = **90 writes** |
| Presumed Abort | (7×9) + (3×5) = **78 writes** |
| **Tiết kiệm** | **12 writes** |

---

## 📁 Cấu trúc dự án

```
CSDL_N23DCCN154/
│
├── main.py                          # Interactive CLI menu
├── start_all_services.py            # Khởi động 5 services
├── web_dashboard.py                 # Flask web dashboard (:5000)
├── generate_reports.py               # Tạo báo cáo DOCX
├── requirements.txt                 # Python dependencies
│
├── src/
│   ├── coordinator/
│   │   ├── coordinator.py           # PA Coordinator (:9000)
│   │   └── basic_coordinator.py     # Basic 2PC (:9001)
│   │
│   ├── sites/
│   │   ├── base_site.py             # Abstract base class
│   │   ├── order_site.py            # Order service (:8001)
│   │   ├── inventory_site.py        # Inventory service (:8002)
│   │   └── payment_site.py          # Payment service (:8003)
│   │
│   ├── database/
│   │   └── db_manager.py            # SQLite wrapper + logging
│   │
│   └── common/
│       ├── config.py                # Configuration
│       ├── messages.py              # 2PC message types
│       └── logger.py               # Metrics collector
│
├── templates/
│   └── index.html                  # Web dashboard HTML
│
├── tests/
│   └── test_presumed_abort.py      # Unit tests
│
└── datasets/                        # SQLite databases (auto-created)
    ├── order_site.db
    ├── inventory_site.db
    └── payment_site.db
```

---

## 🔑 Key Features

- ✅ **Presumed Abort Optimization** — Không ghi ABORT log
- ✅ **Basic 2PC Baseline** — Để so sánh trực tiếp
- ✅ **I/O Metrics** — Đếm log writes & force-syncs
- ✅ **Recovery Interface** — Xử lý in-doubt transactions
- ✅ **E-commerce Workflow** — Order + Inventory + Payment
- ✅ **SQLite Persistence** — Mỗi site có database riêng
- ✅ **Parallel Execution** — PREPARE gửi song song
- ✅ **RESTful Architecture** — Dễ mở rộng

---

## 📖 Tài liệu tham khảo

1. **Two-Phase Commit Protocol** — Silberschatz et al., Database System Concepts
2. **Presumed Abort Optimization** — Bernstein & Newcomer, Principles of Transaction Processing
3. **Flask REST API** — https://flask.palletsprojects.com/
4. **Python SQLite** — https://docs.python.org/3/library/sqlite3.html

---

<p align="center">
  <strong>Topic #32 · Category 3 · Transaction Processing & Recovery</strong><br>
  Sinh viên: <strong>Lê Vũ Hảo</strong> · MSSV: <strong>N23DCCN154</strong>
</p>
