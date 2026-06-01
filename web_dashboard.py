#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
2PC Presumed Abort vs Basic 2PC - Web Dashboard
Topic #32: Category 3 - Transaction Processing & Recovery

Model writes per transaction:
  COMMIT (both PA & Basic): Coordinator(BEGIN+COMMIT+END=3) + 3 sites(PREPARE+COMMIT=2 each) = 9 writes
  ABORT Basic 2PC:          Coordinator(BEGIN+ABORT+END=3)  + 3 sites(PREPARE+ABORT=2 each)  = 9 writes
  ABORT PA:                 Coordinator(BEGIN+END=2)         + 3 sites(PREPARE=1 each)         = 5 writes
"""

from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import requests
import os
import uuid
import time
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')
STATIC_DIR = os.path.join(BASE_DIR, 'static')

if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR, exist_ok=True)

app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)
CORS(app)

# Service URLs
PA_URL      = "http://localhost:9000"   # Presumed Abort coordinator
BASIC_URL   = "http://localhost:9001"   # Basic 2PC coordinator
ORDER_URL   = "http://localhost:8001"
INVENTORY_URL = "http://localhost:8002"
PAYMENT_URL = "http://localhost:8003"

# Write model constants (per transaction, 3 participants)
WRITES_COMMIT         = 9   # PA & Basic: same on COMMIT
WRITES_ABORT_BASIC    = 9   # Basic 2PC: Coordinator(BEGIN+ABORT+END=3) + 3 sites(PREPARE+ABORT=2 each) = 9
WRITES_ABORT_PA       = 5   # PA: Coordinator(BEGIN+END=2) + 3 sites(PREPARE=1 each) = 5


def check_service(url: str, name: str = "service") -> bool:
    try:
        r = requests.get(f"{url}/status", timeout=2)
        return r.status_code == 200
    except Exception:
        return False


# ============================================================================
# Flask Routes
# ============================================================================

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/favicon.ico')
def favicon():
    return '', 204


@app.route('/api/pa/commit', methods=['POST'])
def pa_commit():
    """Run COMMIT via Presumed Abort coordinator (port 9000)."""
    transaction_id = f"PA_C_{int(time.time())}_{uuid.uuid4().hex[:4]}"
    data = request.get_json(silent=True) or {}
    order_id   = data.get('order_id',   10000 + int(time.time()) % 1000)
    payment_id = data.get('payment_id', 30000 + int(time.time()) % 1000)
    amount     = data.get('amount', 99.99)
    product_id = data.get('product_id', 200 + (int(time.time()) % 500))

    operations = [
        {"type": "INSERT_ORDER",      "site_id": 1, "order_id": order_id,
         "customer_id": 5000 + int(time.time()) % 100,
         "order_date": datetime.now().isoformat(), "total_amount": amount},
        {"type": "RESERVE_INVENTORY", "site_id": 2, "product_id": product_id, "quantity": 1},
        {"type": "INSERT_PAYMENT",    "site_id": 3, "payment_id": payment_id,
         "order_id": order_id, "amount": amount, "method": "credit_card"},
    ]

    start = time.time()
    try:
        r = requests.post(
            f"{PA_URL}/transaction/submit",
            json={"transaction_id": transaction_id, "participants": [1, 2, 3], "operations": operations},
            timeout=60,
        )
        duration_ms = (time.time() - start) * 1000
        if r.status_code == 200:
            result = r.json()
            result['duration_ms'] = duration_ms
            result['writes'] = WRITES_COMMIT
            return jsonify(result)
        return jsonify({"error": f"HTTP {r.status_code}", "status": "failed", "details": r.text}), r.status_code
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "Cannot connect to PA Coordinator", "status": "failed"}), 503
    except Exception as e:
        return jsonify({"error": str(e), "status": "failed"}), 500


@app.route('/api/pa/abort', methods=['POST'])
def pa_abort():
    """Run ABORT via Presumed Abort coordinator (port 9000)."""
    transaction_id = f"PA_A_{int(time.time())}_{uuid.uuid4().hex[:4]}"
    data = request.get_json(silent=True) or {}
    order_id   = data.get('order_id',   20000 + int(time.time()) % 1000)
    payment_id = data.get('payment_id', 40000 + int(time.time()) % 1000)
    product_id = data.get('product_id', 99999)  # Non-existent → guaranteed ABORT

    operations = [
        {"type": "INSERT_ORDER",      "site_id": 1, "order_id": order_id,
         "customer_id": 6000 + int(time.time()) % 100,
         "order_date": datetime.now().isoformat(), "total_amount": 199.99},
        {"type": "RESERVE_INVENTORY", "site_id": 2, "product_id": product_id, "quantity": 100},
        {"type": "INSERT_PAYMENT",    "site_id": 3, "payment_id": payment_id,
         "order_id": order_id, "amount": 199.99, "method": "bank_transfer"},
    ]

    start = time.time()
    try:
        r = requests.post(
            f"{PA_URL}/transaction/submit",
            json={"transaction_id": transaction_id, "participants": [1, 2, 3], "operations": operations},
            timeout=60,
        )
        duration_ms = (time.time() - start) * 1000
        if r.status_code == 200:
            result = r.json()
            result['duration_ms'] = duration_ms
            result['writes'] = WRITES_ABORT_PA
            return jsonify(result)
        return jsonify({"error": f"HTTP {r.status_code}", "status": "failed", "details": r.text}), r.status_code
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "Cannot connect to PA Coordinator", "status": "failed"}), 503
    except Exception as e:
        return jsonify({"error": str(e), "status": "failed"}), 500


@app.route('/api/basic/commit', methods=['POST'])
def basic_commit():
    """Run COMMIT via Basic 2PC coordinator (port 9001)."""
    transaction_id = f"BS_C_{int(time.time())}_{uuid.uuid4().hex[:4]}"
    data = request.get_json(silent=True) or {}
    order_id   = data.get('order_id',   10000 + int(time.time()) % 1000)
    payment_id = data.get('payment_id', 30000 + int(time.time()) % 1000)
    amount     = data.get('amount', 99.99)
    product_id = data.get('product_id', 200 + (int(time.time()) % 500))

    operations = [
        {"type": "INSERT_ORDER",      "site_id": 1, "order_id": order_id,
         "customer_id": 5000 + int(time.time()) % 100,
         "order_date": datetime.now().isoformat(), "total_amount": amount},
        {"type": "RESERVE_INVENTORY", "site_id": 2, "product_id": product_id, "quantity": 1},
        {"type": "INSERT_PAYMENT",    "site_id": 3, "payment_id": payment_id,
         "order_id": order_id, "amount": amount, "method": "credit_card"},
    ]

    start = time.time()
    try:
        r = requests.post(
            f"{BASIC_URL}/transaction/submit",
            json={"transaction_id": transaction_id, "participants": [1, 2, 3], "operations": operations},
            timeout=60,
        )
        duration_ms = (time.time() - start) * 1000
        if r.status_code == 200:
            result = r.json()
            result['duration_ms'] = duration_ms
            result['writes'] = WRITES_COMMIT
            return jsonify(result)
        return jsonify({"error": f"HTTP {r.status_code}", "status": "failed", "details": r.text}), r.status_code
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "Cannot connect to Basic Coordinator", "status": "failed"}), 503
    except Exception as e:
        return jsonify({"error": str(e), "status": "failed"}), 500


@app.route('/api/basic/abort', methods=['POST'])
def basic_abort():
    """Run ABORT via Basic 2PC coordinator (port 9001)."""
    transaction_id = f"BS_A_{int(time.time())}_{uuid.uuid4().hex[:4]}"
    data = request.get_json(silent=True) or {}
    order_id   = data.get('order_id',   20000 + int(time.time()) % 1000)
    payment_id = data.get('payment_id', 40000 + int(time.time()) % 1000)
    product_id = data.get('product_id', 99999)  # Non-existent → guaranteed ABORT

    operations = [
        {"type": "INSERT_ORDER",      "site_id": 1, "order_id": order_id,
         "customer_id": 6000 + int(time.time()) % 100,
         "order_date": datetime.now().isoformat(), "total_amount": 199.99},
        {"type": "RESERVE_INVENTORY", "site_id": 2, "product_id": product_id, "quantity": 100},
        {"type": "INSERT_PAYMENT",    "site_id": 3, "payment_id": payment_id,
         "order_id": order_id, "amount": 199.99, "method": "bank_transfer"},
    ]

    start = time.time()
    try:
        r = requests.post(
            f"{BASIC_URL}/transaction/submit",
            json={"transaction_id": transaction_id, "participants": [1, 2, 3], "operations": operations},
            timeout=60,
        )
        duration_ms = (time.time() - start) * 1000
        if r.status_code == 200:
            result = r.json()
            result['duration_ms'] = duration_ms
            result['writes'] = WRITES_ABORT_BASIC
            return jsonify(result)
        return jsonify({"error": f"HTTP {r.status_code}", "status": "failed", "details": r.text}), r.status_code
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "Cannot connect to Basic Coordinator", "status": "failed"}), 503
    except Exception as e:
        return jsonify({"error": str(e), "status": "failed"}), 500


# ============================================================================
# MAIN
# ============================================================================

def main():
    print("=" * 60)
    print("   2PC PRESUMED ABORT vs BASIC 2PC - WEB DASHBOARD")
    print("   http://localhost:5000")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)


if __name__ == "__main__":
    main()
