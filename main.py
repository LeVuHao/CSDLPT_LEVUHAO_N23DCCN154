"""
Main entry point for 2PC Distributed Database System
Topic #32: Category 3 - Transaction Processing & Recovery
2PC with Presumed Abort - E-Commerce Checkout
"""

import sys
import os
import argparse
import subprocess
import time
import requests
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.common.logger import get_metrics_collector, reset_metrics


# ============================================================================
# INTERACTIVE MENU - For Demo
# ============================================================================

def print_banner():
    """Print welcome banner"""
    print("\n" + "=" * 60)
    print("   2PC DISTRIBUTED DATABASE - PRESUMED ABORT")
    print("   Topic #32: Transaction Processing & Recovery")
    print("=" * 60)


def check_services():
    """Check which services are running"""
    services = {
        "Coordinator (9000)": "http://localhost:9000/status",
        "Order Site (8001)": "http://localhost:8001/status",
        "Inventory Site (8002)": "http://localhost:8002/status",
        "Payment Site (8003)": "http://localhost:8003/status",
    }
    
    running = {}
    print("\n[Kiem tra dich vu]")
    for name, url in services.items():
        try:
            response = requests.get(url, timeout=1)
            if response.status_code == 200:
                print(f"  [OK] {name}")
                running[name] = True
            else:
                print(f"  [--] {name}")
                running[name] = False
        except:
            print(f"  [X] {name}")
            running[name] = False
    
    return running


def start_all_services():
    """Start all 3PC services"""
    print("\n[Dang khoi dong tat ca dich vu...]")
    
    # Start sites
    print("  - Khoi dong Order Site (8001)...")
    p1 = subprocess.Popen([sys.executable, "-m", "src.sites.order_site"], 
                         cwd=os.path.dirname(os.path.abspath(__file__)))
    
    print("  - Khoi dong Inventory Site (8002)...")
    p2 = subprocess.Popen([sys.executable, "-m", "src.sites.inventory_site"], 
                         cwd=os.path.dirname(os.path.abspath(__file__)))
    
    print("  - Khoi dong Payment Site (8003)...")
    p3 = subprocess.Popen([sys.executable, "-m", "src.sites.payment_site"], 
                         cwd=os.path.dirname(os.path.abspath(__file__)))
    
    time.sleep(2)
    
    # Start coordinator
    print("  - Khoi dong Coordinator (9000)...")
    p0 = subprocess.Popen([sys.executable, "-m", "src.coordinator.coordinator"], 
                          cwd=os.path.dirname(os.path.abspath(__file__)))
    
    time.sleep(2)
    print("\n  [OK] Tat ca dich vu da khoi dong!")
    print("  Nhan Enter de quay lai menu...")
    input()


def test_commit():
    """Test a successful transaction (COMMIT)"""
    print("\n" + "=" * 60)
    print("   TEST COMMIT - Giao dich thanh cong")
    print("=" * 60)
    
    coordinator_url = "http://localhost:9000"
    transaction_id = f"TXN_COMMIT_{datetime.now().strftime('%H%M%S')}"
    
    operations = [
        {
            "type": "INSERT_ORDER",
            "site_id": 1,
            "order_id": 1001,
            "customer_id": 5001,
            "order_date": datetime.now().isoformat(),
            "total_amount": 299.99
        },
        {
            "type": "RESERVE_INVENTORY",
            "site_id": 2,
            "product_id": 201,  # San pham ton tai
            "quantity": 2
        },
        {
            "type": "INSERT_PAYMENT",
            "site_id": 3,
            "payment_id": 3001,
            "order_id": 1001,
            "amount": 299.99,
            "method": "credit_card"
        }
    ]
    
    print(f"\nTransaction ID: {transaction_id}")
    print("Participants: Order, Inventory, Payment")
    print("\n[1] Gui PREPARE toi tat ca sites...")
    
    try:
        start = time.time()
        response = requests.post(
            f"{coordinator_url}/transaction/submit",
            json={
                "transaction_id": transaction_id,
                "participants": [1, 2, 3],
                "operations": operations
            },
            timeout=30
        )
        
        result = response.json()
        duration = (time.time() - start) * 1000
        
        print("\n[2] Nhan Votes tu cac sites:")
        votes = result.get('votes', {})
        for site_id, vote in votes.items():
            site_name = {1: "Order", 2: "Inventory", 3: "Payment"}.get(int(site_id), f"Site {site_id}")
            status = "VOTE YES" if vote else "VOTE NO"
            print(f"    {site_name}: {status}")
        
        print(f"\n[3] Ket qua: {result.get('status', 'unknown').upper()}")
        print(f"    Thoi gian: {duration:.2f} ms")
        
        # Chi tiet cua Presumed Abort
        print("\n[Presumed Abort - Ghi log]")
        print("    - PREPARE log: Co ghi")
        print("    - COMMIT log: Co ghi")
        print("    - ABORT log: Khong can (vi COMMIT)")
        
    except Exception as e:
        print(f"\n[Loi] {e}")
    
    print("\n" + "-" * 60)
    print("Nhan Enter de quay lai menu...")
    input()


def test_abort():
    """Test a failed transaction (ABORT)"""
    print("\n" + "=" * 60)
    print("   TEST ABORT - Giao dich that bai")
    print("=" * 60)
    
    coordinator_url = "http://localhost:9000"
    transaction_id = f"TXN_ABORT_{datetime.now().strftime('%H%M%S')}"
    
    operations = [
        {
            "type": "INSERT_ORDER",
            "site_id": 1,
            "order_id": 2001,
            "customer_id": 5002,
            "order_date": datetime.now().isoformat(),
            "total_amount": 599.99
        },
        {
            "type": "RESERVE_INVENTORY",
            "site_id": 2,
            "product_id": 99999,  # San pham KHONG ton tai -> ABORT
            "quantity": 100
        },
        {
            "type": "INSERT_PAYMENT",
            "site_id": 3,
            "payment_id": 4001,
            "order_id": 2001,
            "amount": 599.99,
            "method": "bank_transfer"
        }
    ]
    
    print(f"\nTransaction ID: {transaction_id}")
    print("Participants: Order, Inventory, Payment")
    print("\n[1] Gui PREPARE toi tat ca sites...")
    
    try:
        start = time.time()
        response = requests.post(
            f"{coordinator_url}/transaction/submit",
            json={
                "transaction_id": transaction_id,
                "participants": [1, 2, 3],
                "operations": operations
            },
            timeout=30
        )
        
        result = response.json()
        duration = (time.time() - start) * 1000
        
        print("\n[2] Nhan Votes tu cac sites:")
        votes = result.get('votes', {})
        for site_id, vote in votes.items():
            site_name = {1: "Order", 2: "Inventory", 3: "Payment"}.get(int(site_id), f"Site {site_id}")
            status = "VOTE YES" if vote else "VOTE NO"
            print(f"    {site_name}: {status}")
        
        print(f"\n[3] Ket qua: {result.get('status', 'unknown').upper()}")
        print(f"    Thoi gian: {duration:.2f} ms")
        
        # Chi tiet cua Presumed Abort
        print("\n[Presumed Abort - Ghi log]")
        print("    - PREPARE log: Co ghi")
        print("    - COMMIT log: Khong ghi")
        print("    - ABORT log: Khong can ghi! <- TOI uu nay")
        
    except Exception as e:
        print(f"\n[Loi] {e}")
    
    print("\n" + "-" * 60)
    print("Nhan Enter de quay lai menu...")
    input()


def run_benchmark():
    """Run benchmark with reduced transactions"""
    print("\n" + "=" * 60)
    print("   RUN BENCHMARK - 10 Transactions")
    print("=" * 60)
    print("\nDang chay 10 giao dich (7 COMMIT, 3 ABORT)...")
    
    reset_metrics()
    
    committed = 0
    aborted = 0
    
    for i in range(10):
        will_succeed = i < 7  # 7 COMMIT, 3 ABORT
        txn_id = f"TXN_BM_{i+1:02d}"
        
        operations = [
            {
                "type": "INSERT_ORDER",
                "site_id": 1,
                "order_id": 5000 + i,
                "customer_id": 6000 + i,
                "order_date": datetime.now().isoformat(),
                "total_amount": 99.99 + i
            },
            {
                "type": "RESERVE_INVENTORY",
                "site_id": 2,
                "product_id": 201 if will_succeed else 99999,
                "quantity": 1
            },
            {
                "type": "INSERT_PAYMENT",
                "site_id": 3,
                "payment_id": 7000 + i,
                "order_id": 5000 + i,
                "amount": 99.99 + i,
                "method": "credit_card"
            }
        ]
        
        try:
            response = requests.post(
                "http://localhost:9000/transaction/submit",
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
                status = "COMMIT"
            else:
                aborted += 1
                status = "ABORT"
            
            print(f"  [{i+1:2d}] {txn_id}: {status}")
            
        except Exception as e:
            print(f"  [{i+1:2d}] {txn_id}: ERROR - {e}")
    
    print("\n" + "-" * 60)
    print("KET QUA BENCHMARK:")
    print(f"  Committed: {committed}")
    print(f"  Aborted: {aborted}")
    
    # Get metrics
    metrics = get_metrics_collector()
    summary = metrics.get_summary()
    
    print("\n[TONG KET LOG I/O]")
    print(f"  Tong log writes: {summary['total_log_writes']}")
    print(f"  Tong force-syncs: {summary['total_force_syncs']}")
    
    print("\n" + "-" * 60)
    print("Nhan Enter de quay lai menu...")
    input()


def view_logs():
    """View transaction logs"""
    print("\n" + "=" * 60)
    print("   XEM LOG GIAO DICH")
    print("=" * 60)
    
    metrics = get_metrics_collector()
    summary = metrics.get_summary()
    
    print(f"\n[Tong quan]")
    print(f"  Tong log writes: {summary['total_log_writes']}")
    print(f"  Tong force-syncs: {summary['total_force_syncs']}")
    print(f"  Trung binh writes/tx: {summary['avg_log_writes_per_tx']:.2f}")
    
    print("\n[Theo Site]")
    for site_id, site_m in summary['site_metrics'].items():
        site_name = {1: "Order", 2: "Inventory", 3: "Payment"}.get(site_id, f"Site {site_id}")
        print(f"  {site_name}: {site_m['writes']} writes, {site_m['force_syncs']} force-syncs")
    
    print("\n" + "-" * 60)
    print("Nhan Enter de quay lai menu...")
    input()


def reset_database():
    """Reset all database files"""
    print("\n" + "=" * 60)
    print("   RESET DATABASE")
    print("=" * 60)
    print("\n[Xac nhan] Xoa tat ca database? (y/n): ", end="")
    
    confirm = input().lower()
    if confirm == 'y':
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datasets")
        deleted = 0
        
        for f in os.listdir(db_path):
            if f.endswith('.db'):
                try:
                    os.remove(os.path.join(db_path, f))
                    print(f"  Da xoa: {f}")
                    deleted += 1
                except:
                    print(f"  Loi xoa: {f}")
        
        print(f"\n[OK] Da xoa {deleted} file database")
        reset_metrics()
        print("[OK] Metrics da reset")
    else:
        print("[Huy] Khong xoa gi ca")
    
    print("\nNhan Enter de quay lai menu...")
    input()


def interactive_menu():
    """Main interactive menu for demo"""
    while True:
        print_banner()
        running = check_services()
        
        print("\n" + "=" * 60)
        print("   MENU CHINH")
        print("=" * 60)
        print("  1. Khoi dong tat ca dich vu")
        print("  2. Test COMMIT (giao dich thanh cong)")
        print("  3. Test ABORT (giao dich that bai)")
        print("  4. Chay Benchmark (10 giao dich)")
        print("  5. Xem Logs/Metrics")
        print("  6. Reset Database")
        print("  0. Thoat")
        print("=" * 60)
        print()
        
        choice = input("  Chon (0-6): ").strip()
        
        if choice == '1':
            start_all_services()
        elif choice == '2':
            test_commit()
        elif choice == '3':
            test_abort()
        elif choice == '4':
            run_benchmark()
        elif choice == '5':
            view_logs()
        elif choice == '6':
            reset_database()
        elif choice == '0':
            print("\nTam biet!")
            break
        else:
            print("\n[Loi] Lua chon khong hop le!")
            time.sleep(1)


# ============================================================================
# ORIGINAL FUNCTIONS
# ============================================================================

def start_coordinator():
    """Start the 2PC Coordinator"""
    print("=" * 60)
    print("Starting 2PC Coordinator (Presumed Abort Optimization)")
    print("=" * 60)
    
    from src.coordinator.coordinator import create_coordinator
    coordinator = create_coordinator(host="localhost", port=9000)
    coordinator.run()


def start_sites():
    """Start all distributed sites"""
    print("=" * 60)
    print("Starting Distributed Database Sites")
    print("=" * 60)
    
    processes = []
    
    # Start Order Site
    print("\n[1/3] Starting Order Site (Port 8001)...")
    p1 = subprocess.Popen([
        sys.executable, "-m", "src.sites.order_site"
    ], cwd=os.path.dirname(os.path.abspath(__file__)))
    processes.append(("Order Site", p1))
    
    time.sleep(0.5)
    
    # Start Inventory Site
    print("[2/3] Starting Inventory Site (Port 8002)...")
    p2 = subprocess.Popen([
        sys.executable, "-m", "src.sites.inventory_site"
    ], cwd=os.path.dirname(os.path.abspath(__file__)))
    processes.append(("Inventory Site", p2))
    
    time.sleep(0.5)
    
    # Start Payment Site
    print("[3/3] Starting Payment Site (Port 8003)...")
    p3 = subprocess.Popen([
        sys.executable, "-m", "src.sites.payment_site"
    ], cwd=os.path.dirname(os.path.abspath(__file__)))
    processes.append(("Payment Site", p3))
    
    print("\nAll sites started!")
    print("-" * 60)
    
    return processes


def wait_for_sites(timeout: int = 10):
    """Wait for all sites to be ready"""
    import requests
    
    sites = [
        ("Order Site", "http://localhost:8001/status"),
        ("Inventory Site", "http://localhost:8002/status"),
        ("Payment Site", "http://localhost:8003/status"),
    ]
    
    print("\nWaiting for sites to be ready...")
    
    for name, url in sites:
        start = time.time()
        while time.time() - start < timeout:
            try:
                response = requests.get(url, timeout=1)
                if response.status_code == 200:
                    print(f"  [OK] {name} is ready")
                    break
            except:
                time.sleep(0.5)
        else:
            print(f"  [WARN] {name} did not respond within {timeout}s")


def main():
    parser = argparse.ArgumentParser(
        description="2PC Distributed Database System with Presumed Abort"
    )
    parser.add_argument(
        "--mode",
        choices=["all", "coordinator", "sites", "client", "menu"],
        default="menu",
        help="Which component to start (default: menu)"
    )
    parser.add_argument(
        "--skip-setup",
        action="store_true",
        help="Skip database setup"
    )
    parser.add_argument(
        "--test",
        choices=["commit", "abort"],
        help="Run a single test (requires services running)"
    )
    
    args = parser.parse_args()
    
    # Default: show interactive menu
    if args.mode == "menu" and not args.test:
        interactive_menu()
        return
    
    # Run specific test
    if args.test == "commit":
        test_commit()
        return
    elif args.test == "abort":
        test_abort()
        return
    
    if args.mode in ["all", "coordinator"]:
        start_coordinator()
    
    elif args.mode == "sites":
        start_sites()
    
    elif args.mode == "client":
        wait_for_sites()
        run_demo()


def run_demo():
    """Run a demo transaction"""
    import requests
    from datetime import datetime
    
    print("\n" + "=" * 60)
    print("Running Demo E-Commerce Checkout Transaction")
    print("=" * 60)
    
    coordinator_url = "http://localhost:9000"
    
    # Create a sample checkout transaction
    transaction_id = f"TXN_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    operations = [
        {
            "type": "INSERT_ORDER",
            "site_id": 1,
            "order_id": 1001,
            "customer_id": 5001,
            "order_date": datetime.now().isoformat(),
            "total_amount": 299.99
        },
        {
            "type": "RESERVE_INVENTORY",
            "site_id": 2,
            "product_id": 201,
            "quantity": 2
        },
        {
            "type": "INSERT_PAYMENT",
            "site_id": 3,
            "payment_id": 3001,
            "order_id": 1001,
            "amount": 299.99,
            "method": "credit_card"
        }
    ]
    
    print(f"\nTransaction ID: {transaction_id}")
    print(f"Operations: {len(operations)}")
    
    try:
        response = requests.post(
            f"{coordinator_url}/transaction/submit",
            json={
                "transaction_id": transaction_id,
                "participants": [1, 2, 3],
                "operations": operations
            },
            timeout=30
        )
        
        result = response.json()
        print(f"\nResult: {result.get('status', 'unknown').upper()}")
        print(f"Duration: {result.get('duration_ms', 0):.2f} ms")
        
        if result.get('votes'):
            print("\nVotes received:")
            for site_id, vote in result['votes'].items():
                print(f"  Site {site_id}: {'COMMIT' if vote else 'ABORT'}")
                
    except Exception as e:
        print(f"\nError: {e}")


if __name__ == "__main__":
    main()
