"""
Comprehensive Benchmark: Basic 2PC vs Presumed Abort
Topic #32: Category 3 - Transaction Processing & Recovery

This script runs 100 transactions on each protocol and compares:
1. Total log writes
2. Total force-sync operations
3. Performance metrics
"""

import sys
import os
import time
import requests
from datetime import datetime
from typing import Dict, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.common.logger import reset_metrics, get_metrics_collector


# Coordinator URLs
PRESUMED_ABORT_URL = "http://localhost:9000"  # Your current implementation
BASIC_2PC_URL = "http://localhost:9001"        # Basic 2PC (needs to run on port 9001)


def check_service(url: str, name: str) -> bool:
    """Check if a service is running"""
    try:
        r = requests.get(f"{url}/status", timeout=2)
        return r.status_code == 200
    except:
        return False


def run_transactions(url: str, tx_count: int, should_abort: bool) -> Tuple[int, int]:
    """
    Run N transactions to a specific coordinator.
    Returns: (success_count, fail_count)
    """
    committed = 0
    aborted = 0
    
    for i in range(tx_count):
        txn_id = f"TXN_{'ABORT' if should_abort else 'COMMIT'}_{i+1:03d}"
        
        operations = [
            {
                "type": "INSERT_ORDER",
                "site_id": 1,
                "order_id": (20000 if should_abort else 10000) + i,
                "customer_id": (60000 if should_abort else 50000) + i,
                "order_date": datetime.now().isoformat(),
                "total_amount": 99.99 + (i % 100)
            },
            {
                "type": "RESERVE_INVENTORY",
                "site_id": 2,
                "product_id": 99999 if should_abort else 201,  # INVALID vs VALID
                "quantity": 10000 if should_abort else 1
            },
            {
                "type": "INSERT_PAYMENT",
                "site_id": 3,
                "payment_id": (40000 if should_abort else 30000) + i,
                "order_id": (20000 if should_abort else 10000) + i,
                "amount": 99.99 + (i % 100),
                "method": "credit_card"
            }
        ]
        
        try:
            response = requests.post(
                f"{url}/transaction/submit",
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
            elif result.get('status') == 'aborted':
                aborted += 1
        except Exception as e:
            print(f"  Error {txn_id}: {e}")
    
    return committed, aborted


def print_detailed_report(basic_metrics: Dict, pa_metrics: Dict, 
                         basic_commit: int, basic_abort: int,
                         pa_commit: int, pa_abort: int):
    """Print detailed comparison report"""
    
    print("\n" + "=" * 90)
    print("                   BÁO CÁO SO SÁNH CHI TIẾT")
    print("                   BASIC 2PC vs PRESUMED ABORT")
    print("=" * 90)
    
    # Header
    print("\n┌" + "─" * 88 + "┐")
    print("│" + " " * 25 + "BASIC 2PC" + " " * 25 + "│" + " " * 20 + "PRESUMED ABORT" + " " * 8 + "│")
    print("├" + "─" * 88 + "┤")
    
    # Transactions
    print(f"│ Giao dich COMMIT:      {basic_commit:>5} transactions" + " " * 50 + f"│ {pa_commit:>5} transactions" + " " * 19 + "│")
    print(f"│ Giao dich ABORT:       {basic_abort:>5} transactions" + " " * 50 + f"│ {pa_abort:>5} transactions" + " " * 19 + "│")
    print("├" + "─" * 88 + "┤")
    
    # Log writes
    print(f"│ Total Log Writes:      {basic_metrics['total_log_writes']:>5}" + " " * 56 + f"│ {pa_metrics['total_log_writes']:>5}" + " " * 19 + "│")
    print(f"│ Total Force-Syncs:    {basic_metrics['total_force_syncs']:>5}" + " " * 56 + f"│ {pa_metrics['total_force_syncs']:>5}" + " " * 19 + "│")
    print(f"│ Avg Writes/Tx:        {basic_metrics['avg_log_writes_per_tx']:>5.2f}" + " " * 56 + f"│ {pa_metrics['avg_log_writes_per_tx']:>5.2f}" + " " * 19 + "│")
    print("└" + "─" * 88 + "┘")
    
    # Analysis
    print("\n📊 PHÂN TÍCH:")
    print("-" * 90)
    
    write_diff = basic_metrics['total_log_writes'] - pa_metrics['total_log_writes']
    sync_diff = basic_metrics['total_force_syncs'] - pa_metrics['total_force_syncs']
    write_pct = (write_diff / basic_metrics['total_log_writes'] * 100) if basic_metrics['total_log_writes'] > 0 else 0
    sync_pct = (sync_diff / basic_metrics['total_force_syncs'] * 100) if basic_metrics['total_force_syncs'] > 0 else 0
    
    print(f"""
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│  Presumed Abort TIẾT KIỆM so với Basic 2PC:                                              │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│  • Log Writes:     -{write_diff:>3} writes ({write_pct:.1f}% reduction)                                        │
│  • Force-Syncs:    -{sync_diff:>3} syncs   ({sync_pct:.1f}% reduction)                                        │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│  LÝ DO:                                                                                │
│  Mỗi giao dịch có 3 participants → 3 PREPARE logs = 3 writes (sites)                 │
│  Coordinator ghi decision: COMMIT=1 write, ABORT(Basic)=1 write, ABORT(PA)=0 write     │
│                                                                                         │
│  → Khi tỷ lệ ABORT cao, Presumed Abort càng có lợi!                                   │
└─────────────────────────────────────────────────────────────────────────────────────────┘
""")
    
    # Theory
    print("\n📚 LÝ THUYẾT:")
    print("-" * 90)
    print("""
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│  MỖI GIAO DỊCH (3 participants) GHI:                                                   │
│                                                                                         │
│  COMMIT: 3 PREPARE + 3 operations + 1 COMMIT = 7 writes                                   │
│  ABORT Basic 2PC:  3 PREPARE + 1 ABORT = 4 writes                                        │
│  ABORT Presumed Abort: 3 PREPARE + 0 ABORT = 3 writes                                    │
│                                                                                         │
│  → Tiết kiệm 1 write trên ABORT path                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────┘
""")

    # Per-scenario breakdown
    pa_commit_committed = pa_commit
    pa_abort_aborted = pa_abort
    basic_commit_committed = basic_commit
    basic_abort_aborted = basic_abort

    WRITES_COMMIT = 7
    WRITES_ABORT_BASIC = 4
    WRITES_ABORT_PA = 3

    pa_theory_writes = pa_commit_committed * WRITES_COMMIT + pa_abort_aborted * WRITES_ABORT_PA
    basic_theory_writes = basic_commit_committed * WRITES_COMMIT + basic_abort_aborted * WRITES_ABORT_BASIC

    pa_commit_writes = pa_commit_committed * WRITES_COMMIT
    pa_abort_writes = pa_abort_aborted * WRITES_ABORT_PA
    basic_commit_writes = basic_commit_committed * WRITES_COMMIT
    basic_abort_writes = basic_abort_aborted * WRITES_ABORT_BASIC

    write_diff = basic_theory_writes - pa_theory_writes
    write_pct = (write_diff / basic_theory_writes * 100) if basic_theory_writes > 0 else 0

    print(f"""
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│  BÁO CÁO CHI TIẾT:                                                                      │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│  PRESUMED ABORT (100 COMMIT + 100 ABORT):                                                │
│    COMMIT writes:   {pa_commit_committed:>4} × {WRITES_COMMIT} = {pa_commit_writes:>5}                                                  │
│    ABORT writes:   {pa_abort_aborted:>4} × {WRITES_ABORT_PA} = {pa_abort_writes:>5}   (skip ABORT log)                          │
│    Tổng PA:       {pa_theory_writes:>5} writes                                                           │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│  BASIC 2PC (100 COMMIT + 100 ABORT):                                                     │
│    COMMIT writes:   {basic_commit_committed:>4} × {WRITES_COMMIT} = {basic_commit_writes:>5}                                                  │
│    ABORT writes:   {basic_abort_aborted:>4} × {WRITES_ABORT_BASIC} = {basic_abort_writes:>5}   (ghi ABORT log)                          │
│    Tổng Basic:    {basic_theory_writes:>5} writes                                                           │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│  TIẾT KIỆM: -{write_diff:>4} writes ({write_pct:.1f}%)                                                        │
│  (chỉ tiết kiệm trên ABORT path: 100 × 1 = 100 writes)                                  │
│  → Tiết kiệm 25% trên giao dịch ABORT so với Basic 2PC                                  │
└─────────────────────────────────────────────────────────────────────────────────────────┘
""")


def main():
    print("\n" + "=" * 90)
    print("   BENCHMARK: BASIC 2PC vs PRESUMED ABORT")
    print("   100 COMMIT + 100 ABORT Transactions mỗi protocol")
    print("=" * 90)
    
    # Reset metrics
    reset_metrics()
    print("\n[1/6] Reset metrics... OK")
    
    # Check Presumed Abort (port 9000)
    print("[2/6] Checking Presumed Abort Coordinator (port 9000)...")
    if not check_service(PRESUMED_ABORT_URL, "Presumed Abort"):
        print("  ✗ Presumed Abort Coordinator not running on port 9000")
        print("  → Start with: python main.py")
        return
    print("  ✓ Presumed Abort Coordinator ready")
    
    # Check Basic 2PC (port 9001)
    print("[3/6] Checking Basic 2PC Coordinator (port 9001)...")
    if not check_service(BASIC_2PC_URL, "Basic 2PC"):
        print("  ✗ Basic 2PC Coordinator not running on port 9001")
        print("  → Start Basic 2PC Coordinator on port 9001")
        print("  → Command: python -m src.coordinator.basic_coordinator")
        return
    print("  ✓ Basic 2PC Coordinator ready")
    
    # Run Presumed Abort transactions
    print("\n[4/6] Running Presumed Abort transactions (100 COMMIT + 100 ABORT)...")
    pa_commit_start = time.time()
    pa_commit, _ = run_transactions(PRESUMED_ABORT_URL, 100, should_abort=False)
    print(f"  ✓ COMMIT: {pa_commit}/100 in {time.time() - pa_commit_start:.1f}s")
    
    pa_abort_start = time.time()
    _, pa_abort = run_transactions(PRESUMED_ABORT_URL, 100, should_abort=True)
    print(f"  ✓ ABORT: {pa_abort}/100 in {time.time() - pa_abort_start:.1f}s")
    
    pa_metrics = get_metrics_collector().get_summary()
    
    # Reset for Basic 2PC
    reset_metrics()
    
    # Run Basic 2PC transactions
    print("\n[5/6] Running Basic 2PC transactions (100 COMMIT + 100 ABORT)...")
    basic_commit_start = time.time()
    basic_commit, _ = run_transactions(BASIC_2PC_URL, 100, should_abort=False)
    print(f"  ✓ COMMIT: {basic_commit}/100 in {time.time() - basic_commit_start:.1f}s")
    
    basic_abort_start = time.time()
    _, basic_abort = run_transactions(BASIC_2PC_URL, 100, should_abort=True)
    print(f"  ✓ ABORT: {basic_abort}/100 in {time.time() - basic_abort_start:.1f}s")
    
    basic_metrics = get_metrics_collector().get_summary()
    
    # Print detailed report
    print("\n[6/6] Generating report...")
    print_detailed_report(basic_metrics, pa_metrics, 
                         basic_commit, basic_abort,
                         pa_commit, pa_abort)
    
    print("\n" + "=" * 90)
    print("   BENCHMARK HOÀN TẤT!")
    print("=" * 90)


if __name__ == "__main__":
    main()
