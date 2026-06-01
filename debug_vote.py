import requests, time, uuid
from datetime import datetime

txn = f"TXN_DEBUG_{uuid.uuid4().hex[:8]}"
oid = 50000
pid = 70000

ops = [
    {"type": "INSERT_ORDER", "site_id": 1, "order_id": oid, "customer_id": 8001, "order_date": datetime.now().isoformat(), "total_amount": 199.99},
    {"type": "RESERVE_INVENTORY", "site_id": 2, "product_id": 201, "quantity": 2},
    {"type": "INSERT_PAYMENT", "site_id": 3, "payment_id": pid, "order_id": oid, "amount": 199.99, "method": "credit_card"},
]

print("=== Direct PREPARE calls to each site ===")
for name, url, sid in [("order", 8001, 1), ("inv", 8002, 2), ("pay", 8003, 3)]:
    site_ops = [o for o in ops if o.get("site_id") == sid]
    try:
        r = requests.post(f"http://localhost:{url}/prepare", json={"transaction_id": txn, "operations": site_ops}, timeout=5)
        print(f"{name}: HTTP {r.status_code} -> {r.json()}")
    except Exception as e:
        print(f"{name}: ERROR -> {e}")
    time.sleep(0.2)

time.sleep(1)

print("\n=== Submit via Coordinator ===")
try:
    r = requests.post("http://localhost:9000/transaction/submit", json={"transaction_id": txn, "participants": [1, 2, 3], "operations": ops}, timeout=30)
    print(f"Coordinator response: {r.json()}")
except Exception as e:
    print(f"Coordinator ERROR: {e}")
