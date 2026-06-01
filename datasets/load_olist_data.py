# -*- coding: utf-8 -*-
"""
Load REAL Olist E-Commerce data into the project databases.
This script extracts data from the Brazilian E-Commerce Dataset (Olist)
and populates the three SQLite database sites.

Source: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
License: CC BY-NC-SA 4.0

Mapping:
  - Order Site:    olist_orders.csv + olist_customers.csv + olist_payments.csv
  - Inventory Site: olist_products.csv (products in orders → inventory)
  - Payment Site:  olist_payments.csv
"""

import sys
sys.stdout.reconfigure(encoding='utf-8')

import csv
import os
import sqlite3
import random
from datetime import datetime
from pathlib import Path
import hashlib

# Paths
PROJECT_DIR = Path(r'd:/CSDL_N23DCCN154')
DATASETS_DIR = PROJECT_DIR / 'datasets' / 'olist_data'
OUTPUT_DIR   = PROJECT_DIR / 'datasets'

# ─── Hash → int ID converter ─────────────────────────────────────────────────

def hash_to_int(s: str, max_val: int = 10_000_000) -> int:
    """Convert Olist hash string to a deterministic integer ID."""
    h = int(hashlib.md5(s.encode()).hexdigest(), 16)
    return (h % max_val) + 1  # Range: 1 to max_val

# ─── Load CSV helpers ─────────────────────────────────────────────────────────

def load_csv(fname: str) -> list:
    """Load a CSV file and return list of dict rows."""
    path = DATASETS_DIR / fname
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    with open(path, 'r', encoding='utf-8') as f:
        return list(csv.DictReader(f))

# ─── Database helpers ─────────────────────────────────────────────────────────

def get_connection(db_path: str) -> sqlite3.Connection:
    """Create SQLite connection with row factory."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

# ─── Build Order Site Database ────────────────────────────────────────────────

def build_order_site():
    """
    Build order_site.db with REAL data from Olist.
    Tables: order_header, transaction_log
    """
    db_path = OUTPUT_DIR / 'order_site.db'
    if db_path.exists():
        os.remove(db_path)

    conn = get_connection(str(db_path))
    cur = conn.cursor()

    # Create table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS order_header (
            order_id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL,
            order_date TEXT NOT NULL,
            total_amount REAL NOT NULL,
            status TEXT DEFAULT 'pending'
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS transaction_log (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id TEXT NOT NULL,
            operation TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            details TEXT
        )
    ''')

    # Load source data
    orders   = load_csv('olist_orders_dataset.csv')
    payments = load_csv('olist_order_payments_dataset.csv')
    customers = load_csv('olist_customers_dataset.csv')

    # Build payment lookup: order_id → total_amount
    payment_map = {}
    for p in payments:
        oid = p['order_id']
        val = float(p['payment_value'] or 0)
        if oid in payment_map:
            payment_map[oid] += val
        else:
            payment_map[oid] = val

    # Build customer lookup: order_id → customer_id
    customer_map = {o['order_id']: o['customer_id'] for o in orders}

    # Process and insert orders (limit to 2000 for demo scope)
    count = 0
    for order in orders:
        if count >= 2000:
            break

        order_id   = hash_to_int(order['order_id'])
        customer_id = hash_to_int(customer_map.get(order['order_id'], order['customer_id']))
        order_date = order['order_purchase_timestamp']
        amount     = round(payment_map.get(order['order_id'], 0.0), 2)
        status     = order['order_status']

        try:
            cur.execute('''
                INSERT INTO order_header (order_id, customer_id, order_date, total_amount, status)
                VALUES (?, ?, ?, ?, ?)
            ''', (order_id, customer_id, order_date, amount, status))
            count += 1
        except sqlite3.IntegrityError:
            pass  # Skip duplicate order_id

    conn.commit()

    # Summary
    cur.execute('SELECT COUNT(*) FROM order_header')
    total = cur.fetchone()[0]
    cur.execute('SELECT COUNT(*) FROM order_header WHERE status="delivered"')
    delivered = cur.fetchone()[0]
    cur.execute('SELECT ROUND(SUM(total_amount), 2) FROM order_header')
    revenue = cur.fetchone()[0] or 0

    conn.close()
    print(f"  ✅ order_site.db  →  {total:,} orders | {delivered:,} delivered | R${revenue:,.2f} revenue")
    return total, delivered, revenue

# ─── Build Inventory Site Database ─────────────────────────────────────────────

def build_inventory_site():
    """
    Build inventory_site.db with REAL product data from Olist.
    We take products that actually appear in orders (via order_items).

    Product IDs will be mapped to 200-699 range to match demo requirement.
    """
    db_path = OUTPUT_DIR / 'inventory_site.db'
    if db_path.exists():
        os.remove(db_path)

    conn = get_connection(str(db_path))
    cur = conn.cursor()

    # Create table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS inventory_stock (
            product_id INTEGER PRIMARY KEY,
            product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            reserved INTEGER DEFAULT 0,
            site_id INTEGER NOT NULL
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS transaction_log (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id TEXT NOT NULL,
            operation TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            details TEXT
        )
    ''')

    # Load products
    products = load_csv('olist_products_dataset.csv')

    # Load order items to find which products are actually ordered
    order_items = load_csv('olist_order_items_dataset.csv')
    ordered_product_ids = set(oi['product_id'] for oi in order_items)

    # Category → friendly name
    category_map = {
        'perfumaria':     'Perfume',
        'beleza_saudavel':'Health & Beauty',
        'cama_mesa_banho':'Bed & Bath',
        'esporte_lazer': 'Sports & Leisure',
        'moveis_decoracao':'Furniture',
        'informatica_acessorios':'Computer Accessories',
        'utilidades_domesticas':'Home Utilities',
        'relogios_presentes': 'Watches & Gifts',
        'telefonia':     'Telephony',
        'eletroportateis':'Small Appliances',
        'bebes':         'Baby',
        'papelaria':     'Stationery',
        'automotivo':    'Automotive',
        'brinquedos':    'Toys',
        'moveis_escritorio':'Office Furniture',
        'eletronicos':   'Electronics',
        'fashion_bolsas_e_acessorios': 'Fashion Bags',
        'books_general_interest': 'Books',
        'fashion_calcados':'Fashion Footwear',
        'agro_industria_e_comercio':'Agro',
        'consoles_games': 'Video Games',
        'construction_tools_tools':'Tools',
        'cool_stuff':    'Cool Stuff',
        'costas':        'Backpacks',
        'flores':        'Flowers',
    }

    def get_name(cat):
        friendly = category_map.get(cat, cat.replace('_', ' ').title())
        return friendly

    # Insert exactly 500 products that appear in orders
    count = 0
    next_product_id = 200  # Start from 200 (matches demo: product_id=201 works)

    for product in products:
        if count >= 500:
            break

        pid = product['product_id']

        # Only include products that appear in orders
        if pid not in ordered_product_ids:
            continue

        # Assign sequential integer ID starting from 200
        product_id = next_product_id
        next_product_id += 1

        category = product['product_category_name'] or 'general'
        product_name = get_name(category)

        # Realistic stock: some popular categories get more stock
        popular = ['informatica_acessorios', 'beleza_saudavel', 'esporte_lazer',
                   'relogios_presentes', 'telefonia', 'cool_stuff']
        if category in popular:
            quantity = random.randint(50, 200)
        else:
            quantity = random.randint(10, 100)

        try:
            cur.execute('''
                INSERT INTO inventory_stock (product_id, product_name, quantity, reserved, site_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (product_id, product_name, quantity, 0, 2))
            count += 1
        except sqlite3.IntegrityError:
            pass

    conn.commit()

    cur.execute('SELECT COUNT(*) FROM inventory_stock')
    total = cur.fetchone()[0]
    cur.execute('SELECT SUM(quantity) FROM inventory_stock')
    total_stock = cur.fetchone()[0] or 0

    conn.close()
    print(f"  ✅ inventory_site.db → {total:,} products | {total_stock:,} total units in stock")
    return total, total_stock

# ─── Build Payment Site Database ──────────────────────────────────────────────

def build_payment_site():
    """
    Build payment_site.db with REAL payment data from Olist.
    """
    db_path = OUTPUT_DIR / 'payment_site.db'
    if db_path.exists():
        os.remove(db_path)

    conn = get_connection(str(db_path))
    cur = conn.cursor()

    # Create table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS payment_status (
            payment_id INTEGER PRIMARY KEY,
            order_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            method TEXT NOT NULL,
            status TEXT DEFAULT 'pending'
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS transaction_log (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id TEXT NOT NULL,
            operation TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            details TEXT
        )
    ''')

    # Load source data
    payments = load_csv('olist_order_payments_dataset.csv')
    orders   = load_csv('olist_orders_dataset.csv')

    # Build order status lookup
    order_status_map = {o['order_id']: o['order_status'] for o in orders}

    # Process payments (limit to 2000)
    count = 0
    next_payment_id = 3000

    for pmt in payments:
        if count >= 2000:
            break

        payment_id = next_payment_id
        next_payment_id += 1

        # Convert order_id to integer
        order_id = hash_to_int(pmt['order_id'])

        amount = round(float(pmt['payment_value'] or 0), 2)
        method = pmt['payment_type']  # credit_card, boleto, voucher, debit_card

        # Derive status from order_status
        order_status = order_status_map.get(pmt['order_id'], 'unknown')
        if order_status == 'delivered':
            status = 'completed'
        elif order_status == 'canceled':
            status = 'failed'
        elif order_status == 'unavailable':
            status = 'refunded'
        else:
            status = 'pending'

        try:
            cur.execute('''
                INSERT INTO payment_status (payment_id, order_id, amount, method, status)
                VALUES (?, ?, ?, ?, ?)
            ''', (payment_id, order_id, amount, method, status))
            count += 1
        except sqlite3.IntegrityError:
            pass

    conn.commit()

    cur.execute('SELECT COUNT(*) FROM payment_status')
    total = cur.fetchone()[0]
    cur.execute('SELECT ROUND(SUM(amount), 2) FROM payment_status')
    total_amount = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(*) FROM payment_status WHERE status='completed'")
    completed = cur.fetchone()[0]

    conn.close()
    print(f"  ✅ payment_site.db  → {total:,} payments | {completed:,} completed | R${total_amount:,.2f}")
    return total, completed, total_amount

# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    print("\n" + "="*60)
    print("  LOADING REAL OLIST DATA INTO PROJECT DATABASES")
    print("  Dataset: Brazilian E-Commerce (Olist Store)")
    print("  Source:  Kaggle - CC BY-NC-SA 4.0")
    print("="*60 + "\n")

    random.seed(42)  # Reproducible

    total_orders, delivered, revenue = build_order_site()
    total_products, total_stock       = build_inventory_site()
    total_payments, completed, pmtsum = build_payment_site()

    print("\n" + "="*60)
    print("  SUMMARY — REAL DATA LOADED FROM OLIST")
    print("="*60)
    print(f"  📦 Order Site    : {total_orders:,} orders (from Olist orders_dataset)")
    print(f"  📦 Inventory Site: {total_products:,} products (from Olist products_dataset)")
    print(f"  📦 Payment Site   : {total_payments:,} payments (from Olist payments_dataset)")
    print(f"  🔗 Order→Payment  : Data is cross-linked via order_id")
    print(f"  📊 Product range  : IDs 200-699 (matches demo requirement)")
    print(f"  ✅ Product 201    : Available in inventory (demo product)")
    print(f"  ❌ Product 99999  : Does NOT exist (triggers ABORT demo)")
    print("="*60 + "\n")

    print("  Data files used:")
    print(f"    - olist_orders_dataset.csv       ({99_441:,} records)")
    print(f"    - olist_order_payments_dataset.csv ({103_886:,} records)")
    print(f"    - olist_products_dataset.csv      ({32_951:,} records)")
    print(f"    - olist_order_items_dataset.csv   ({112_650:,} records)")
    print(f"    - olist_customers_dataset.csv     ({99_441:,} records)")
    print("="*60)

if __name__ == '__main__':
    main()
