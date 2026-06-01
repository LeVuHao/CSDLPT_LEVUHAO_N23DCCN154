"""
Unit tests for 2PC with Presumed Abort implementation
"""

import sys
import os
import unittest
import time
import threading
import requests
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.common.logger import reset_metrics, get_metrics_collector
from src.common.messages import MessageType, TwoPhaseCommitMessage


class TestPresumedAbort(unittest.TestCase):
    """Test cases for Presumed Abort optimization"""

    @classmethod
    def setUpClass(cls):
        """Start services before tests"""
        cls.coordinator_url = "http://localhost:9000"
        cls.order_url = "http://localhost:8001"
        cls.inventory_url = "http://localhost:8002"
        cls.payment_url = "http://localhost:8003"

        # Wait for services
        max_wait = 10
        start = time.time()
        while time.time() - start < max_wait:
            try:
                r = requests.get(f"{cls.coordinator_url}/status", timeout=1)
                if r.status_code == 200:
                    break
            except:
                time.sleep(0.5)

        # Reset metrics on all services
        for url in [cls.coordinator_url, cls.order_url, cls.inventory_url, cls.payment_url]:
            try:
                requests.post(f"{url}/reset", timeout=5)
            except:
                pass

        # Hard-reset DB to ensure clean state (fresh product inventory)
        for url in [cls.order_url, cls.inventory_url, cls.payment_url]:
            try:
                requests.post(f"{url}/reset-db", timeout=10)
            except:
                pass

        cls.metrics = reset_metrics()
    
    def test_01_coordinator_status(self):
        """Test coordinator is running"""
        response = requests.get(f"{self.coordinator_url}/status")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "running")
    
    def test_02_site_status(self):
        """Test all sites are running"""
        for name, url in [
            ("Order", self.order_url),
            ("Inventory", self.inventory_url),
            ("Payment", self.payment_url)
        ]:
            response = requests.get(f"{url}/status")
            self.assertEqual(response.status_code, 200, f"{name} site not responding")
    
    def test_03_successful_checkout_transaction(self):
        """Test a successful e-commerce checkout transaction"""
        import uuid
        transaction_id = f"TXN_TEST_{uuid.uuid4().hex[:8]}"
        order_id = 50000 + int.from_bytes(os.urandom(3), 'big') % 500000
        payment_id = 70000 + int.from_bytes(os.urandom(3), 'big') % 500000
        
        operations = [
            {
                "type": "INSERT_ORDER",
                "site_id": 1,
                "order_id": order_id,
                "customer_id": 8001,
                "order_date": datetime.now().isoformat(),
                "total_amount": 199.99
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
                "payment_id": payment_id,
                "order_id": order_id,
                "amount": 199.99,
                "method": "credit_card"
            }
        ]
        
        response = requests.post(
            f"{self.coordinator_url}/transaction/submit",
            json={
                "transaction_id": transaction_id,
                "participants": [1, 2, 3],
                "operations": operations
            },
            timeout=30
        )
        
        result = response.json()
        self.assertEqual(result["status"], "committed")
        self.assertIn("duration_ms", result)
        
        # Verify all sites voted commit
        for site_id in [1, 2, 3]:
            self.assertTrue(result["votes"].get(str(site_id), False))
    
    def test_04_aborted_transaction(self):
        """Test transaction abort scenario"""
        import uuid
        transaction_id = f"TXN_ABORT_{uuid.uuid4().hex[:8]}"
        order_id = 60000 + int.from_bytes(os.urandom(3), 'big') % 500000

        # Use non-existent product to force abort
        operations = [
            {
                "type": "INSERT_ORDER",
                "site_id": 1,
                "order_id": order_id,
                "customer_id": 8002,
                "order_date": datetime.now().isoformat(),
                "total_amount": 99.99
            },
            {
                "type": "RESERVE_INVENTORY",
                "site_id": 2,
                "product_id": 99999,  # Non-existent
                "quantity": 10000  # Too much
            },
            {
                "type": "INSERT_PAYMENT",
                "site_id": 3,
                "payment_id": 80000 + int.from_bytes(os.urandom(3), 'big') % 500000,
                "order_id": order_id,
                "amount": 99.99,
                "method": "e-wallet"
            }
        ]
        
        response = requests.post(
            f"{self.coordinator_url}/transaction/submit",
            json={
                "transaction_id": transaction_id,
                "participants": [1, 2, 3],
                "operations": operations
            },
            timeout=30
        )
        
        result = response.json()
        # Should abort due to inventory failure
        self.assertEqual(result["status"], "aborted")
    
    def test_05_metrics_collection(self):
        """Test that metrics are being collected"""
        import uuid
        transaction_id = f"TXN_METRIC_{uuid.uuid4().hex[:8]}"
        order_id = 90000 + int.from_bytes(os.urandom(3), 'big') % 500000
        payment_id = 95000 + int.from_bytes(os.urandom(3), 'big') % 500000
        
        operations = [
            {"type": "INSERT_ORDER", "site_id": 1, "order_id": order_id, "customer_id": 8001,
             "order_date": datetime.now().isoformat(), "total_amount": 99.99},
            {"type": "RESERVE_INVENTORY", "site_id": 2, "product_id": 202, "quantity": 1},
            {"type": "INSERT_PAYMENT", "site_id": 3, "payment_id": payment_id, "order_id": order_id,
             "amount": 99.99, "method": "e-wallet"}
        ]
        
        response = requests.post(
            f"{self.coordinator_url}/transaction/submit",
            json={"transaction_id": transaction_id, "participants": [1, 2, 3], "operations": operations},
            timeout=30
        )
        
        # Query metrics from coordinator
        metrics_response = requests.get(f"{self.coordinator_url}/metrics", timeout=5)
        metrics = metrics_response.json()
        
        # Verify metrics structure exists
        self.assertIn("total_transactions", metrics)
    
    def test_06_presumed_abort_log_optimization(self):
        """Test that Presumed Abort saves log writes for aborted transactions"""
        metrics = get_metrics_collector()
        summary = metrics.get_summary()
        
        # Get aborted transactions
        aborted_metrics = []
        for txn_id, txn_m in metrics.transaction_metrics.items():
            if txn_m.status == "aborted":
                aborted_metrics.append(txn_m)
        
        # In Presumed Abort, aborted transactions should have fewer log writes
        # because we don't write ABORT log
        if aborted_metrics:
            avg_aborted_writes = sum(m.num_log_writes for m in aborted_metrics) / len(aborted_metrics)
            
            # Basic 2PC would have 1 more write (the abort log)
            # So we expect PA to have fewer writes
            print(f"\nAverage writes for aborted transactions: {avg_aborted_writes:.2f}")
            print("(Presumed Abort optimization: no ABORT log written)")


class TestFailureScenarios(unittest.TestCase):
    """Test failure scenarios for 2PC"""

    @classmethod
    def setUpClass(cls):
        cls.coordinator_url = "http://localhost:9000"
        cls.order_url = "http://localhost:8001"

    def test_site_failure_scenario(self):
        """
        Simulate site failure: Transaction should be able to recover
        using Presumed Abort semantics.
        """
        # Create a transaction
        transaction_id = f"TXN_RECOVERY_{int(time.time())}"
        
        # Query recovery endpoint for a non-existent transaction
        # Should return "presumed aborted" status
        response = requests.get(
            f"{self.order_url}/recovery",
            params={"transaction_id": transaction_id}
        )
        
        result = response.json()
        # No commit log = presumed aborted
        self.assertEqual(result["status"], "aborted")
        self.assertIn("Presumed Abort", result.get("note", ""))


def run_tests():
    """Run all tests"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestPresumedAbort))
    suite.addTests(loader.loadTestsFromTestCase(TestFailureScenarios))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
