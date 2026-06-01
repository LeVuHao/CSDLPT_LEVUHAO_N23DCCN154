"""
Benchmark script for 2PC Presumed Abort vs Basic 2PC
Topic #32: Category 3 - Transaction Processing & Recovery

This script compares:
- Presumed Abort: No ABORT log written
- Basic 2PC: Both COMMIT and ABORT logs written
"""

import sys
import os
import time
import requests
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.common.logger import reset_metrics, get_metrics_collector


def run_commit_transactions(count: int) -> dict:
    """Run N successful (COMMIT) transactions"""
    coordinator_url = "http://localhost:9000"
    committed = 0
    
    for i in range(count):
        txn_id = f"TXN_COMMIT_{i+1:03d}"
        
        operations = [
            {
                "type": "INSERT_ORDER",
                "site_id": 1,
                "order_id": 10000 + i,
                "customer_id": 50000 + i,
                "order_date": datetime.now().isoformat(),
                "total_amount": 99.99 + (i % 100)
            },
            {
                "type": "RESERVE_INVENTORY",
                "site_id": 2,
                "product_id": 201,  # Valid product
                "quantity": 1
            },
            {
                "type": "INSERT_PAYMENT",
                "site_id": 3,
                "payment_id": 30000 + i,
                "order_id": 10000 + i,
                "amount": 99.99 + (i % 100),
                "method": "credit_card"
            }
        ]
        
        try:
            response = requests.post(
                f"{coordinator_url}/transaction/submit",
                json={
                    "transaction_id": txn_id,
                    "participants": [1, 2, 3],
                    "operations": operations
                },
                timeout=30
            )
            result = response.json()
            if result.get('status') == 'committed':
                committed += 1
        except Exception as e:
            print(f"  Error TXN_COMMIT_{i+1}: {e}")
    
    return {"total": count, "committed": committed, "failed": count - committed}


def run_abort_transactions(count: int) -> dict:
    """Run N failed (ABORT) transactions"""
    coordinator_url = "http://localhost:9000"
    aborted = 0
    
    for i in range(count):
        txn_id = f"TXN_ABORT_{i+1:03d}"
        
        operations = [
            {
                "type": "INSERT_ORDER",
                "site_id": 1,
                "order_id": 20000 + i,
                "customer_id": 60000 + i,
                "order_date": datetime.now().isoformat(),
                "total_amount": 199.99
            },
            {
                "type": "RESERVE_INVENTORY",
                "site_id": 2,
                "product_id": 99999,  # INVALID - will cause ABORT
                "quantity": 10000
            },
            {
                "type": "INSERT_PAYMENT",
                "site_id": 3,
                "payment_id": 40000 + i,
                "order_id": 20000 + i,
                "amount": 199.99,
                "method": "bank_transfer"
            }
        ]
        
        try:
            response = requests.post(
                f"{coordinator_url}/transaction/submit",
                json={
                    "transaction_id": txn_id,
                    "participants": [1, 2, 3],
                    "operations": operations
                },
                timeout=30
            )
            result = response.json()
            if result.get('status') == 'aborted':
                aborted += 1
        except Exception as e:
            print(f"  Error TXN_ABORT_{i+1}: {e}")
    
    return {"total": count, "aborted": aborted, "not_aborted": count - aborted}


def print_comparison_table(commit_metrics, abort_metrics):
    """Print comparison table between Basic 2PC and Presumed Abort"""

    print("\n" + "=" * 80)
    print("                   SO SÁNH BASIC 2PC vs PRESUMED ABORT")
    print("=" * 80)

    print("\n📊 KẾT QUẢ ĐO LƯỜNG:")
    print("-" * 80)

    # Write model per transaction (3 participants):
    #   COMMIT: 3 PREPARE + 3 operations + 1 COMMIT = 7 writes
    #   ABORT Basic 2PC:  3 PREPARE + 0 op (rollback) + 1 ABORT = 4 writes
    #   ABORT Presumed Abort: 3 PREPARE + 0 op (rollback) + 0 ABORT = 3 writes
    WRITES_COMMIT = 7
    WRITES_ABORT_BASIC = 4
    WRITES_ABORT_PA = 3

    committed = commit_metrics['committed']
    aborted = abort_metrics['aborted']

    # Theoretical breakdown
    pa_commit_writes = committed * WRITES_COMMIT
    pa_abort_writes = aborted * WRITES_ABORT_PA
    basic_commit_writes = committed * WRITES_COMMIT
    basic_abort_writes = aborted * WRITES_ABORT_BASIC
    pa_total = pa_commit_writes + pa_abort_writes
    basic_total = basic_commit_writes + basic_abort_writes
    saved = basic_total - pa_total
    saved_pct = (saved / basic_total * 100) if basic_total > 0 else 0

    # Abort-only savings
    abort_saved = (WRITES_ABORT_BASIC - WRITES_ABORT_PA) * aborted
    abort_saved_pct = (abort_saved / basic_abort_writes * 100) if basic_abort_writes > 0 else 0

    print(f"""
🔵 GIAO DỊCH THÀNH CÔNG (COMMIT): {committed} transactions
   Mỗi giao dịch: 3 PREPARE + 3 operations + 1 COMMIT = 7 writes
   Basic 2PC:  {committed} × 7 = {basic_commit_writes} writes
   Presumed Abort: {committed} × 7 = {pa_commit_writes} writes
   → Cả hai GIỐNG NHAU cho COMMIT

🔴 GIAO DỊCH THẤT BẠI (ABORT): {aborted} transactions
   Mỗi giao dịch: 3 PREPARE logs
   Basic 2PC:  + 1 ABORT decision = 4 writes → {basic_abort_writes} writes
   Presumed Abort: + 0 ABORT decision = 3 writes → {pa_abort_writes} writes
   → Tiết kiệm {abort_saved} writes = {abort_saved_pct:.1f}% trên ABORT path
""")

    print("📈 TỔNG KẾT (LÝ THUYẾT):")
    print("-" * 80)
    print(f"   Presumed Abort: {committed}×7 + {aborted}×3 = {pa_total} writes")
    print(f"   Basic 2PC:      {committed}×7 + {aborted}×4 = {basic_total} writes")
    print(f"   Tiết kiệm:      {saved} writes ({saved_pct:.1f}%)")
    print(f"   (Chỉ tiết kiệm trên ABORT path: {aborted} × 1 = {abort_saved} writes)")
    print(f"   → Tiết kiệm {abort_saved_pct:.1f}% trên giao dịch ABORT so với Basic 2PC")

    print("\n" + "=" * 80)


def main():
    print("\n" + "=" * 80)
    print("   2PC BENCHMARK: 100 COMMIT + 100 ABORT TRANSACTIONS")
    print("   Topic #32: Presumed Abort Optimization Analysis")
    print("=" * 80)
    
    # Reset metrics
    reset_metrics()
    print("\n[1/4] Reset metrics... OK")
    
    # Check services
    print("[2/4] Checking services...")
    services_ok = True
    for name, url in [
        ("Coordinator", "http://localhost:9000/status"),
        ("Order Site", "http://localhost:8001/status"),
        ("Inventory Site", "http://localhost:8002/status"),
        ("Payment Site", "http://localhost:8003/status")
    ]:
        try:
            r = requests.get(url, timeout=2)
            if r.status_code == 200:
                print(f"   ✓ {name}")
            else:
                print(f"   ✗ {name} - Error")
                services_ok = False
        except:
            print(f"   ✗ {name} - Not responding")
            services_ok = False
    
    if not services_ok:
        print("\n[LỖI] Vui lòng khởi động tất cả services trước!")
        print("Chạy: python main.py")
        return
    
    # Run 100 COMMIT transactions
    print("\n[3/4] Running 100 COMMIT transactions...")
    start = time.time()
    commit_metrics = run_commit_transactions(100)
    commit_time = time.time() - start
    print(f"   ✓ Hoàn thành: {commit_metrics['committed']}/100 trong {commit_time:.1f}s")
    
    # Run 100 ABORT transactions
    print("\n[4/4] Running 100 ABORT transactions...")
    start = time.time()
    abort_metrics = run_abort_transactions(100)
    abort_time = time.time() - start
    print(f"   ✓ Hoàn thành: {abort_metrics['aborted']}/100 trong {abort_time:.1f}s")
    
    # Print comparison
    print_comparison_table(commit_metrics, abort_metrics)
    
    # Save results
    metrics = get_metrics_collector()
    filepath = metrics.save_results("benchmark_100x100.json")
    print(f"\n💾 Kết quả đã lưu: {filepath}")
    
    print("\n" + "=" * 80)
    print("   BENCHMARK HOÀN TẤT!")
    print("=" * 80)


if __name__ == "__main__":
    main()
