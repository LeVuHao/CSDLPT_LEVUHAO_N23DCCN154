"""
Import Real Dataset: Brazilian E-Commerce (Olist)
Dataset source: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
Size: ~100K orders, ~113K order items
"""

import csv
import os
import sqlite3
from pathlib import Path
from datetime import datetime


class RealDataImporter:
    """Import real Olist e-commerce dataset into our 2PC system"""

    # Configuration - chỉ lấy một phần nhỏ dataset để demo
    SAMPLE_SIZE = 2000  # Chỉ lấy 2000 orders thôi

    def __init__(self, data_dir: str, db_dir: str):
        self.data_dir = Path(data_dir)
        self.db_dir = Path(db_dir)
        self.db_dir.mkdir(parents=True, exist_ok=True)

    def create_order_site_db(self):
        """Create Order Site database with real data"""
        db_path = self.db_dir / "order_site.db"
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Create tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_header (
                order_id TEXT PRIMARY KEY,
                customer_id TEXT,
                order_date TEXT,
                total_amount REAL,
                status TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transaction_log (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT,
                operation TEXT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Import from CSV
        orders_file = self.data_dir / "olist_orders_dataset.csv"
        payments_file = self.data_dir / "olist_order_payments_dataset.csv"

        # Read payments to calculate total_amount
        payments = {}
        with open(payments_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                order_id = row['order_id']
                if order_id not in payments:
                    payments[order_id] = 0
                payments[order_id] += float(row['payment_value'])

        # Read and import orders (chỉ lấy SAMPLE_SIZE records)
        count = 0
        all_orders = []
        with open(orders_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row['order_id'] not in payments:
                    continue
                all_orders.append(row)

        # Random sample
        import random
        random.seed(42)  # Reproducible
        sampled_orders = random.sample(all_orders, min(self.SAMPLE_SIZE, len(all_orders)))

        for row in sampled_orders:
            cursor.execute("""
                INSERT OR IGNORE INTO order_header
                (order_id, customer_id, order_date, total_amount, status)
                VALUES (?, ?, ?, ?, ?)
            """, (
                row['order_id'],
                row['customer_id'],
                row['order_purchase_timestamp'],
                payments.get(row['order_id'], 0),
                row['order_status']
            ))
            count += 1

        conn.commit()
        conn.close()
        print(f"[Order Site] Imported {count} orders to {db_path}")
        return count

    def create_inventory_site_db(self):
        """Create Inventory Site database with real data"""
        db_path = self.db_dir / "inventory_site.db"
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Create tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory_stock (
                product_id TEXT PRIMARY KEY,
                product_name TEXT,
                quantity INTEGER,
                reserved INTEGER DEFAULT 0,
                site_id INTEGER DEFAULT 2
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transaction_log (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT,
                operation TEXT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Import from CSV - lấy 500 sản phẩm thôi
        products_file = self.data_dir / "olist_products_dataset.csv"

        count = 0
        products_list = []
        with open(products_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                products_list.append(row)

        # Random sample 500 products
        import random
        random.seed(42)
        sampled_products = random.sample(products_list, min(500, len(products_list)))

        for row in sampled_products:
            cursor.execute("""
                INSERT OR IGNORE INTO inventory_stock
                (product_id, product_name, quantity, reserved, site_id)
                VALUES (?, ?, ?, ?, ?)
            """, (
                row['product_id'],
                row['product_category_name'],
                random.randint(10, 100),  # Random stock
                0,
                2
            ))
            count += 1

        conn.commit()
        conn.close()
        print(f"[Inventory Site] Imported {count} products to {db_path}")
        return count

    def create_payment_site_db(self):
        """Create Payment Site database with real data"""
        db_path = self.db_dir / "payment_site.db"
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Create tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS payment_status (
                payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT,
                amount REAL,
                method TEXT,
                status TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transaction_log (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT,
                operation TEXT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Import from CSV - lấy payment của các orders đã lấy ở order site
        payments_file = self.data_dir / "olist_order_payments_dataset.csv"
        orders_file = self.data_dir / "olist_orders_dataset.csv"

        # Get the sampled order IDs (chỉ payment của orders đã lấy)
        import random
        random.seed(42)

        # Re-read to get order IDs
        all_orders = []
        payments = {}
        with open(orders_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                all_orders.append(row)

        sampled_orders = random.sample(all_orders, min(self.SAMPLE_SIZE, len(all_orders)))
        sampled_order_ids = set(row['order_id'] for row in sampled_orders)

        # Read payments
        with open(payments_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row['order_id'] in sampled_order_ids:
                    payments[row['order_id']] = row

        # Import payments
        count = 0
        for order_id, row in payments.items():
            cursor.execute("""
                INSERT INTO payment_status
                (order_id, amount, method, status)
                VALUES (?, ?, ?, ?)
            """, (
                row['order_id'],
                row['payment_value'],
                row['payment_type'],
                'completed'
            ))
            count += 1

        conn.commit()
        conn.close()
        print(f"[Payment Site] Imported {count} payments to {db_path}")
        return count

    def import_all(self):
        """Import all datasets"""
        print("=" * 60)
        print("Importing Real Dataset: Brazilian E-Commerce (Olist)")
        print("=" * 60)
        print(f"\nData source: {self.data_dir}")
        print(f"Database output: {self.db_dir}\n")

        print("[1/3] Creating Order Site database...")
        order_count = self.create_order_site_db()

        print("\n[2/3] Creating Inventory Site database...")
        inventory_count = self.create_inventory_site_db()

        print("\n[3/3] Creating Payment Site database...")
        payment_count = self.create_payment_site_db()

        print("\n" + "=" * 60)
        print("Import Summary:")
        print(f"  - Orders: {order_count:,}")
        print(f"  - Products (Inventory): {inventory_count:,}")
        print(f"  - Payments: {payment_count:,}")
        print("=" * 60)
        print("\nDataset imported successfully!")
        print("Source: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce")


def main():
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    data_dir = script_dir / "olist_data"
    db_dir = script_dir

    if not data_dir.exists():
        print(f"Error: Data directory not found: {data_dir}")
        print("Please run this script after extracting the Olist dataset.")
        return

    importer = RealDataImporter(str(data_dir), str(db_dir))
    importer.import_all()


if __name__ == "__main__":
    main()
