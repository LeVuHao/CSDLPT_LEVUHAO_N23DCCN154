#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Auto-run script: Start all services and run demo
"""
import subprocess
import time
import sys
import os
import requests

# Change to project directory
os.chdir(os.path.dirname(os.path.abspath(__file__)))

FAST_DEMO = os.environ.get("FAST_DEMO", "1") != "0"
STARTUP_TIMEOUT = 6 if FAST_DEMO else 10
POLL_INTERVAL = 0.25 if FAST_DEMO else 0.5
TRANSACTION_TIMEOUT = 20 if FAST_DEMO else 30
POST_TX_DELAY = 0.5 if FAST_DEMO else 2
METRICS_DELAY = 0.5 if FAST_DEMO else 1


def start_service(module_name, port):
    """Start a service in background"""
    print("Starting %s on port %d..." % (module_name, port))
    p = subprocess.Popen(
        [sys.executable, "-m", module_name],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    return p


def wait_for_service(url, name, timeout=15):
    """Wait for service to be ready"""
    print("Waiting for %s..." % name)
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get(url, timeout=1)
            if r.status_code == 200:
                print("  [OK] %s ready" % name)
                return True
        except:
            pass
        time.sleep(POLL_INTERVAL)
    print("  [FAIL] %s failed to start" % name)
    return False


def main():
    print("=" * 60)
    print("   2PC PRESUMED ABORT - AUTO DEMO")
    print("=" * 60)
    
    # Start all services
    print("\n[1/4] Starting Order Site (8001)...")
    p1 = start_service("src.sites.order_site", 8001)
    wait_for_service("http://localhost:8001/status", "Order Site", timeout=STARTUP_TIMEOUT)
    
    print("[2/4] Starting Inventory Site (8002)...")
    p2 = start_service("src.sites.inventory_site", 8002)
    wait_for_service("http://localhost:8002/status", "Inventory Site", timeout=STARTUP_TIMEOUT)
    
    print("[3/4] Starting Payment Site (8003)...")
    p3 = start_service("src.sites.payment_site", 8003)
    wait_for_service("http://localhost:8003/status", "Payment Site", timeout=STARTUP_TIMEOUT)
    
    print("[4/4] Starting Coordinator (9000)...")
    p0 = start_service("src.coordinator.coordinator", 9000)
    wait_for_service("http://localhost:9000/status", "Coordinator", timeout=STARTUP_TIMEOUT)
    
    # Wait for all services
    print("\n" + "=" * 60)
    print("   WAITING FOR SERVICES")
    print("=" * 60)
    
    all_ready = True
    all_ready &= wait_for_service("http://localhost:8001/status", "Order Site")
    all_ready &= wait_for_service("http://localhost:8002/status", "Inventory Site")
    all_ready &= wait_for_service("http://localhost:8003/status", "Payment Site")
    all_ready &= wait_for_service("http://localhost:9000/status", "Coordinator")
    
    if not all_ready:
        print("\n[ERROR] Some services failed to start!")
        return
    
    print("\n" + "=" * 60)
    print("   ALL SERVICES READY! Running Demo...")
    print("=" * 60)
    
    # Run demo transaction
    print("\n" + "-" * 60)
    print("   DEMO: E-Commerce Checkout Transaction")
    print("-" * 60)
    
    # Test COMMIT
    print("\n>>> Test COMMIT (giao dich thanh cong)...")
    transaction_id = "TXN_DEMO_COMMIT"
    operations = [
        {"type": "INSERT_ORDER", "site_id": 1, "order_id": 9999, 
         "customer_id": 8888, "order_date": "2026-05-19", "total_amount": 299.99},
        {"type": "RESERVE_INVENTORY", "site_id": 2, "product_id": 201, "quantity": 2},
        {"type": "INSERT_PAYMENT", "site_id": 3, "payment_id": 7777, 
         "order_id": 9999, "amount": 299.99, "method": "credit_card"}
    ]
    
    try:
        r = requests.post(
            "http://localhost:9000/transaction/submit",
            json={"transaction_id": transaction_id, "participants": [1, 2, 3], "operations": operations},
            timeout=TRANSACTION_TIMEOUT
        )
        result = r.json()
        print("    Status: %s" % result.get('status', 'unknown').upper())
        print("    Duration: %.2f ms" % result.get('duration_ms', 0))
        print("    Votes: %s" % result.get('votes', {}))
    except Exception as e:
        print("    Error: %s" % e)
    
    time.sleep(POST_TX_DELAY)
    
    # Test ABORT
    print("\n>>> Test ABORT (giao dich that bai - product 99999 khong ton tai)...")
    transaction_id = "TXN_DEMO_ABORT"
    operations = [
        {"type": "INSERT_ORDER", "site_id": 1, "order_id": 9998,
         "customer_id": 8887, "order_date": "2026-05-19", "total_amount": 599.99},
        {"type": "RESERVE_INVENTORY", "site_id": 2, "product_id": 99999, "quantity": 100},  # INVALID!
        {"type": "INSERT_PAYMENT", "site_id": 3, "payment_id": 7776,
         "order_id": 9998, "amount": 599.99, "method": "bank_transfer"}
    ]
    
    try:
        r = requests.post(
            "http://localhost:9000/transaction/submit",
            json={"transaction_id": transaction_id, "participants": [1, 2, 3], "operations": operations},
            timeout=TRANSACTION_TIMEOUT
        )
        result = r.json()
        print("    Status: %s" % result.get('status', 'unknown').upper())
        print("    Duration: %.2f ms" % result.get('duration_ms', 0))
        print("    Votes: %s" % result.get('votes', {}))
    except Exception as e:
        print("    Error: %s" % e)
    
    # Get metrics
    time.sleep(METRICS_DELAY)
    print("\n" + "-" * 60)
    print("   METRICS (Disk I/O)")
    print("-" * 60)
    
    try:
        r = requests.get("http://localhost:9000/metrics", timeout=5)
        metrics = r.json()
        print("    Total transactions: %d" % metrics['total_transactions'])
        print("    Committed: %d" % metrics['committed'])
        print("    Aborted: %d" % metrics['aborted'])
        print("    Total log writes: %d" % metrics['total_log_writes'])
        print("    Total force-syncs: %d" % metrics['total_force_syncs'])
    except Exception as e:
        print("    Error getting metrics: %s" % e)
    
    print("\n" + "=" * 60)
    print("   DEMO COMPLETE!")
    print("=" * 60)
    print("\n>>> Presumed Abort Optimization:")
    print("    - COMMIT: Ghi PREPARE + COMMIT log = 2 writes")
    print("    - ABORT: Chi ghi PREPARE log = 1 write (khong ghi ABORT log!)")
    print("\n>>> Services still running. Press Ctrl+C to stop.")
    print("=" * 60)
    
    # Keep running
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\nStopping services...")
        for p in [p0, p1, p2, p3]:
            p.terminate()
        print("Done!")

if __name__ == "__main__":
    main()
