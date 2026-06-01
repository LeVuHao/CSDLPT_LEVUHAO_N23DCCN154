"""
Dataset Generator for E-Commerce Checkout System
Generates synthetic data for Order_Header, Inventory_Stock, and Payment_Status tables
"""

import csv
import random
import os
from datetime import datetime, timedelta
from pathlib import Path


class DatasetGenerator:
    """Generate synthetic dataset for distributed database testing"""

    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_order_header(self, num_records: int = 1000) -> list:
        """Generate Order_Header data"""
        orders = []
        status_options = ['pending', 'confirmed', 'shipped', 'delivered', 'cancelled']
        
        start_date = datetime.now() - timedelta(days=365)
        
        for i in range(num_records):
            order_date = start_date + timedelta(
                days=random.randint(0, 365),
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59)
            )
            
            order = {
                'order_id': 1000 + i,
                'customer_id': 5000 + random.randint(1, 200),
                'order_date': order_date.isoformat(),
                'total_amount': round(random.uniform(10, 1000), 2),
                'status': random.choice(status_options)
            }
            orders.append(order)
        
        return orders
    
    def generate_inventory_stock(self, num_records: int = 500) -> list:
        """Generate Inventory_Stock data"""
        inventory = []
        product_names = [
            'Laptop', 'Mouse', 'Keyboard', 'Monitor', 'Headphones',
            'Smartphone', 'Tablet', 'Camera', 'Speaker', 'Charger',
            'Cable', 'Adapter', 'Battery', 'Screen Protector', 'Case',
            'Watch', 'Fitness Tracker', 'Smart Speaker', 'Router', 'Webcam'
        ]
        
        for i in range(num_records):
            product = {
                'product_id': 200 + i,
                'product_name': f"{random.choice(product_names)} {random.choice(['Pro', 'Plus', 'Max', 'Ultra', 'Elite'])} {random.randint(1, 100)}",
                'quantity': random.randint(0, 100),
                'reserved': 0,
                'site_id': 2
            }
            inventory.append(product)
        
        return inventory
    
    def generate_payment_status(self, num_records: int = 1000) -> list:
        """Generate Payment_Status data"""
        payments = []
        methods = ['credit_card', 'bank_transfer', 'e-wallet', 'cash_on_delivery']
        status_options = ['pending', 'completed', 'failed', 'refunded']
        
        for i in range(num_records):
            payment = {
                'payment_id': 3000 + i,
                'order_id': 1000 + random.randint(0, min(999, i)),
                'amount': round(random.uniform(10, 1000), 2),
                'method': random.choice(methods),
                'status': random.choice(status_options)
            }
            payments.append(payment)
        
        return payments
    
    def save_csv(self, data: list, filename: str):
        """Save data to CSV file"""
        if not data:
            return
        
        filepath = self.output_dir / filename
        keys = data[0].keys()
        
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(data)
        
        print(f"Generated: {filepath} ({len(data)} records)")
    
    def generate_all(self):
        """Generate all datasets"""
        print("=" * 50)
        print("Dataset Generator for E-Commerce System")
        print("=" * 50)
        print(f"\nOutput directory: {self.output_dir}")
        print()
        
        print("[1/3] Generating Order_Header data...")
        orders = self.generate_order_header(1000)
        self.save_csv(orders, 'order_header.csv')
        
        print("\n[2/3] Generating Inventory_Stock data...")
        inventory = self.generate_inventory_stock(500)
        self.save_csv(inventory, 'inventory_stock.csv')
        
        print("\n[3/3] Generating Payment_Status data...")
        payments = self.generate_payment_status(1000)
        self.save_csv(payments, 'payment_status.csv')
        
        print("\n" + "=" * 50)
        print("Dataset generation complete!")
        print("=" * 50)


def main():
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from src.common.config import CONFIG
    
    generator = DatasetGenerator(CONFIG["database"]["path"])
    generator.generate_all()


if __name__ == "__main__":
    main()
