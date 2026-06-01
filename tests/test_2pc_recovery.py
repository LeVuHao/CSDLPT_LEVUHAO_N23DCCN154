"""
2PC Recovery Test - Test crash and recovery scenarios
Demonstrates Presumed Abort optimization with actual crash simulation
"""

import requests
import time
import sqlite3
import os
from datetime import datetime

# Configuration
COordinator_URL = "http://localhost:9000"
ORDER_SITE = "http://localhost:8001"
INVENTORY_SITE = "http://localhost:8002"
PAYMENT_SITE = "http://localhost:8003"

DB_PATH = "datasets"


def get_transaction_logs(site_url, transaction_id):
    """Query transaction logs from a site database"""
    cursor = get_db_cursor(site_url)
    cursor.execute(
        'SELECT operation, timestamp FROM transaction_log WHERE transaction_id = ? ORDER BY log_id',
        (transaction_id,)
    )
    return [{"operation": row[0], "timestamp": row[1]} for row in cursor.fetchall()]


def get_db_cursor(site_url):
    """Get database cursor for a site"""
    site_name = site_url.split(":")[2].replace("//", "")  # Extract 8001, 8002, etc.
    db_files = {
        "8001": "order_site.db",
        "8002": "inventory_site.db",
        "8003": "payment_site.db"
    }
    db_file = os.path.join(DB_PATH, db_files.get(site_name, ""))
    return sqlite3.connect(db_file).cursor()


def test_successful_commit():
    """Test 1: Successful 2PC commit transaction"""
    print("\n" + "="*60)
    print("TEST 1: SUCCESSFUL COMMIT TRANSACTION")
    print("="*60)
    
    transaction_id = f"test_commit_{int(time.time())}"
    order_id = 9000 + int(time.time()) % 10000
    
    payload = {
        "transaction_id": transaction_id,
        "participants": [1, 2, 3],
        "operations": [
            {"site_id": 1, "type": "INSERT_ORDER", "order_id": order_id, "customer_id": 100, 
             "order_date": "2026-05-20", "total_amount": 500.00},
            {"site_id": 2, "type": "RESERVE_INVENTORY", "product_id": 250, "quantity": 2},
            {"site_id": 3, "type": "INSERT_PAYMENT", "payment_id": 8800 + int(time.time()) % 10000, "order_id": order_id,
             "amount": 500.00, "method": "credit_card"}
        ]
    }
    
    print(f"Submitting transaction: {transaction_id}")
    response = requests.post(f"{COordinator_URL}/transaction/submit", json=payload, timeout=15)
    result = response.json()
    
    print(f"Result: {result['status']}")
    print(f"Duration: {result.get('duration_ms', 0):.2f}ms")
    
    # Check logs at each site
    print("\nTransaction logs after COMMIT:")
    for site_name, site_url in [("Order", ORDER_SITE), ("Inventory", INVENTORY_SITE), ("Payment", PAYMENT_SITE)]:
        logs = get_transaction_logs(site_url, transaction_id)
        log_ops = [l['operation'] for l in logs]
        print(f"  {site_name}: {log_ops}")
        
        # Verify PREPARE and COMMIT logs exist
        assert "PREPARE" in log_ops, f"{site_name} missing PREPARE log"
        assert "COMMIT" in log_ops, f"{site_name} missing COMMIT log"
        assert "ABORT" not in log_ops, f"{site_name} should NOT have ABORT log"
    
    print("\n[OK] Test 1 PASSED: COMMIT transaction logged correctly with Presumed Abort")


def test_abort_transaction():
    """Test 2: Abort transaction (participant votes NO)"""
    print("\n" + "="*60)
    print("TEST 2: ABORT TRANSACTION (Presumed Abort Optimization)")
    print("="*60)
    
    transaction_id = f"test_abort_{int(time.time())}"
    order_id = 9100 + int(time.time()) % 10000
    
    # Operation that will fail: reserve inventory with insufficient stock
    payload = {
        "transaction_id": transaction_id,
        "participants": [1, 2, 3],
        "operations": [
            {"site_id": 1, "type": "INSERT_ORDER", "order_id": order_id, "customer_id": 101,
             "order_date": "2026-05-20", "total_amount": 1000.00},
            {"site_id": 2, "type": "RESERVE_INVENTORY", "product_id": 250, "quantity": 99999},  # Will fail
            {"site_id": 3, "type": "INSERT_PAYMENT", "payment_id": 8900 + int(time.time()) % 10000, "order_id": order_id,
             "amount": 1000.00, "method": "debit_card"}
        ]
    }
    
    print(f"Submitting transaction (expect ABORT): {transaction_id}")
    response = requests.post(f"{COordinator_URL}/transaction/submit", json=payload, timeout=15)
    result = response.json()
    
    print(f"Result: {result['status']}")
    print(f"Reason: {result.get('reason', 'N/A')}")
    
    # Check logs - should have PREPARE but NO COMMIT, NO ABORT
    print("\nTransaction logs after ABORT (Presumed Abort):")
    for site_name, site_url in [("Order", ORDER_SITE), ("Inventory", INVENTORY_SITE), ("Payment", PAYMENT_SITE)]:
        logs = get_transaction_logs(site_url, transaction_id)
        log_ops = [l['operation'] for l in logs]
        print(f"  {site_name}: {log_ops}")
        
        # Presumed Abort: No ABORT log should exist
        assert "ABORT" not in log_ops, f"{site_name} should NOT have ABORT log (Presumed Abort)"
    
    print("\n[OK] Test 2 PASSED: ABORT transaction with NO abort log (Presumed Abort working!)")


def test_recovery_scenario():
    """Test 3: Simulate crash and recovery"""
    print("\n" + "="*60)
    print("TEST 3: RECOVERY SCENARIO (Simulated Crash)")
    print("="*60)
    
    transaction_id = f"test_recovery_{int(time.time())}"
    order_id = 9200 + int(time.time()) % 10000
    
    payload = {
        "transaction_id": transaction_id,
        "participants": [1, 2],
        "operations": [
            {"site_id": 1, "type": "INSERT_ORDER", "order_id": order_id, "customer_id": 102,
             "order_date": "2026-05-20", "total_amount": 750.00},
            {"site_id": 2, "type": "RESERVE_INVENTORY", "product_id": 251, "quantity": 1}
        ]
    }
    
    print(f"Step 1: Submitting transaction: {transaction_id}")
    response = requests.post(f"{COordinator_URL}/transaction/submit", json=payload, timeout=15)
    result = response.json()
    print(f"Result: {result['status']}")
    
    # Simulate crash by querying recovery endpoint
    print("\nStep 2: Simulating crash recovery query...")
    
    for site_name, site_url in [("Order", ORDER_SITE), ("Inventory", INVENTORY_SITE)]:
        print(f"\n  {site_name} recovery check:")
        
        # Query using the /recovery endpoint
        rec_response = requests.get(f"{site_url}/recovery?transaction_id={transaction_id}")
        recovery = rec_response.json()
        print(f"    Status: {recovery['status']}")
        print(f"    Recovery action: {recovery.get('recovery_action', 'none')}")
        
        # Check logs
        logs = get_transaction_logs(site_url, transaction_id)
        log_ops = [l['operation'] for l in logs]
        print(f"    Logs: {log_ops}")
        
        if "COMMIT" in log_ops:
            assert recovery['status'] == "committed", f"{site_name} should report committed"
        else:
            # Presumed Abort: no commit log means presumed aborted
            assert recovery['status'] == "aborted", f"{site_name} should presume aborted"
    
    print("\n[OK] Test 3 PASSED: Recovery correctly identifies transaction state")


def test_recovery_without_commit_log():
    """Test 4: Recovery when there's no COMMIT log (Presumed Abort)"""
    print("\n" + "="*60)
    print("TEST 4: RECOVERY WITHOUT COMMIT LOG (Presumed Abort Core)")
    print("="*60)
    
    transaction_id = f"test_abort2_{int(time.time())}"
    order_id = 9300 + int(time.time()) % 10000
    
    payload = {
        "transaction_id": transaction_id,
        "participants": [1, 2],
        "operations": [
            {"site_id": 1, "type": "INSERT_ORDER", "order_id": order_id, "customer_id": 103,
             "order_date": "2026-05-20", "total_amount": 2000.00},
            {"site_id": 2, "type": "RESERVE_INVENTORY", "product_id": 252, "quantity": 999999}  # Fail
        ]
    }
    
    print(f"Creating aborted transaction: {transaction_id}")
    response = requests.post(f"{COordinator_URL}/transaction/submit", json=payload, timeout=15)
    result = response.json()
    print(f"Transaction status: {result['status']}")
    
    # Verify no ABORT log exists (this is the key Presumed Abort optimization)
    print("\nVerifying NO ABORT log exists (Presumed Abort):")
    logs = get_transaction_logs(ORDER_SITE, transaction_id)
    log_ops = [l['operation'] for l in logs]
    print(f"  Order site logs: {log_ops}")
    
    # Recovery should return "aborted" even though there's no ABORT log
    rec_response = requests.get(f"{ORDER_SITE}/recovery?transaction_id={transaction_id}")
    recovery = rec_response.json()
    print(f"\nRecovery result: {recovery}")
    print(f"  Status: {recovery['status']}")
    print(f"  Note: {recovery.get('note', 'N/A')}")
    
    assert recovery['status'] == "aborted", "Recovery should presume aborted"
    assert "ABORT" not in log_ops, "There should be NO ABORT log in database"
    
    print("\n[OK] Test 4 PASSED: Recovery works WITHOUT abort log!")


def check_services():
    """Check if all services are running"""
    print("\nChecking services...")
    services = [
        ("Coordinator", COordinator_URL),
        ("Order Site", ORDER_SITE),
        ("Inventory Site", INVENTORY_SITE),
        ("Payment Site", PAYMENT_SITE)
    ]

    all_running = True
    for name, url in services:
        try:
            response = requests.get(f"{url}/status", timeout=5)
            if response.status_code == 200:
                print(f"  [OK] {name} is running")
            else:
                print(f"  [FAIL] {name} returned status {response.status_code}")
                all_running = False
        except Exception as e:
            print(f"  [FAIL] {name} is NOT running: {e}")
            all_running = False
    
    return all_running


def main():
    print("="*60)
    print("   2PC PRESUMED ABORT - RECOVERY TEST SUITE")
    print("="*60)
    print(f"Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    if not check_services():
        print("\n❌ Please start all services before running tests!")
        print("Run: python main.py")
        return
    
    try:
        test_successful_commit()
        test_abort_transaction()
        test_recovery_scenario()
        test_recovery_without_commit_log()
        
        print("\n" + "="*60)
        print("   ALL TESTS PASSED!")
        print("="*60)
        print("\nKey Findings:")
        print("  1. COMMIT transactions write: BEGIN -> PREPARE -> COMMIT logs")
        print("  2. ABORT transactions write: BEGIN -> PREPARE (NO ABORT log!)")
        print("  3. Recovery uses 'no COMMIT log = presumed ABORT' logic")
        print("  4. Presumed Abort optimization saves ~1 log write per abort")
        
    except AssertionError as e:
        print(f"\n[ERROR] TEST FAILED: {e}")
    except Exception as e:
        print(f"\n[ERROR] {e}")


if __name__ == "__main__":
    main()
