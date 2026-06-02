"""
Database Manager for Distributed Database Sites
Handles SQLite operations with logging for I/O metrics
"""

import sqlite3
import os
from typing import List, Tuple, Optional, Dict, Any
from pathlib import Path
import json

from ..common.config import CONFIG
from ..common.logger import get_metrics_collector


class SiteDatabase:
    """SQLite database wrapper for a distributed site"""
    
    def __init__(self, site_name: str, site_id: int):
        self.site_name = site_name
        self.site_id = site_id
        self.db_path = os.path.join(
            CONFIG["database"]["path"],
            f"{site_name}_site.db"
        )
        self.metrics = get_metrics_collector()
        self._log_count = 0   # in-memory counter — avoids SQLite COUNT query on every /status call
        self._init_connection()
        # seed_data() đã disabled - dữ liệu thật từ Olist đã được load sẵn
    
    def _init_connection(self):
        """Initialize database connection and create tables"""
        Path(CONFIG["database"]["path"]).mkdir(parents=True, exist_ok=True)
        
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=30.0)
        self.conn.execute("PRAGMA busy_timeout = 30000")   # wait up to 30s on lock
        self.conn.row_factory = sqlite3.Row
        self._create_tables()
    
    def _create_tables(self):
        """Create site-specific tables"""
        cursor = self.conn.cursor()
        
        # Bảng nghiệp vụ tùy theo loại site
        if self.site_name == "order":
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS order_header (
                    order_id INTEGER PRIMARY KEY,
                    customer_id INTEGER NOT NULL,
                    order_date TEXT NOT NULL,
                    total_amount REAL NOT NULL,
                    status TEXT DEFAULT 'pending'
                )
            ''')
        elif self.site_name == "inventory":
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS inventory_stock (
                    product_id INTEGER PRIMARY KEY,
                    product_name TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    reserved INTEGER DEFAULT 0,
                    site_id INTEGER NOT NULL
                )
            ''')
        elif self.site_name == "payment":
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS payment_status (
                    payment_id INTEGER PRIMARY KEY,
                    order_id INTEGER NOT NULL,
                    amount REAL NOT NULL,
                    method TEXT NOT NULL,
                    status TEXT DEFAULT 'pending'
                )
            ''')
        
        # Bảng log cho recovery
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transaction_log (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT NOT NULL,
                operation TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                details TEXT
            )
        ''')
        
        self.conn.commit()
    
    def _log_operation(self, transaction_id: str, operation: str, details: str = ""):
        """Log operation to transaction log table"""
        from datetime import datetime
        cursor = self.conn.cursor()
        cursor.execute(
            'INSERT INTO transaction_log (transaction_id, operation, timestamp, details) VALUES (?, ?, ?, ?)',
            (transaction_id, operation, datetime.now().isoformat(), details)
        )
        self.conn.commit()
        self._log_count += 1
        
        # Ghi metrics cho I/O
        self.metrics.log_io_operation(
            operation="write",
            transaction_id=transaction_id,
            site_id=self.site_id,
            log_type=operation,
            size_bytes=len(details) + 50,
            force_sync=True  # Force write for durability
        )
    
    def prepare(self, transaction_id: str, operation: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Prepare phase: Execute operation and vote.
        Returns (can_commit, error_message)
        """
        try:
            success = self._execute_operation(transaction_id, operation)
            
            if success:
                # Vote COMMIT - ghi PREPARE log
                self._log_operation(transaction_id, "PREPARE", json.dumps(operation))
                return True, ""
            else:
                # Vote ABORT
                self._log_operation(transaction_id, "VOTE_ABORT", "Operation failed")
                return False, "Operation failed"
        except Exception as e:
            self._log_operation(transaction_id, "VOTE_ABORT", str(e))
            return False, str(e)
    
    def _execute_operation(self, transaction_id: str, operation: Dict[str, Any]) -> bool:
        """Execute a database operation"""
        cursor = self.conn.cursor()
        op_type = operation.get("type")
        
        if op_type == "INSERT_ORDER":
            cursor.execute(
                '''INSERT INTO order_header (order_id, customer_id, order_date, total_amount, status)
                   VALUES (?, ?, ?, ?, ?)''',
                (operation["order_id"], operation["customer_id"],
                 operation["order_date"], operation["total_amount"], "pending")
            )
            self.conn.commit()
            return True
        
        elif op_type == "UPDATE_ORDER_STATUS":
            cursor.execute(
                'UPDATE order_header SET status = ? WHERE order_id = ?',
                (operation["status"], operation["order_id"])
            )
        
        elif op_type == "RESERVE_INVENTORY":
            # Giữ hàng - chỉ thành công nếu đủ hàng
            cursor.execute(
                'UPDATE inventory_stock SET reserved = reserved + ? WHERE product_id = ? AND quantity >= ?',
                (operation["quantity"], operation["product_id"], operation["quantity"])
            )
            self.conn.commit()
            if cursor.rowcount == 0:
                return False  # Không đủ hàng
            return True
        
        elif op_type == "UPDATE_INVENTORY":
            cursor.execute(
                'UPDATE inventory_stock SET quantity = quantity - ? WHERE product_id = ?',
                (operation["quantity"], operation["product_id"])
            )
        
        elif op_type == "INSERT_PAYMENT":
            cursor.execute(
                '''INSERT INTO payment_status (payment_id, order_id, amount, method, status) 
                   VALUES (?, ?, ?, ?, ?)''',
                (operation["payment_id"], operation["order_id"],
                 operation["amount"], operation["method"], "pending")
            )
        
        elif op_type == "UPDATE_PAYMENT_STATUS":
            cursor.execute(
                'UPDATE payment_status SET status = ? WHERE payment_id = ?',
                (operation["status"], operation["payment_id"])
            )
        
        self.conn.commit()
        return True
    
    def commit(self, transaction_id: str):
        """
        Commit phase: Finalize the transaction.
        Ghi COMMIT log (cần thiết cho recovery).
        """
        self._log_operation(transaction_id, "COMMIT")
        
        cursor = self.conn.cursor()
        cursor.execute(
            'SELECT operation, details FROM transaction_log WHERE transaction_id = ? ORDER BY log_id',
            (transaction_id,)
        )
        logs = cursor.fetchall()
        
        # Finalize từng operation
        for log in logs:
            if log["operation"] == "PREPARE" and log["details"]:
                details = json.loads(log["details"])
                op_type = details.get("type")
                
                # Cập nhật trạng thái theo loại site
                if self.site_name == "order" and op_type == "INSERT_ORDER":
                    cursor.execute(
                        'UPDATE order_header SET status = ? WHERE order_id = ?',
                        ("confirmed", details.get("order_id"))
                    )
                elif self.site_name == "inventory" and op_type == "RESERVE_INVENTORY":
                    # Giảm quantity thực tế, xóa reserved
                    cursor.execute(
                        'UPDATE inventory_stock SET quantity = quantity - ? WHERE product_id = ?',
                        (details.get("quantity"), details.get("product_id"))
                    )
                    cursor.execute(
                        'UPDATE inventory_stock SET reserved = reserved - ? WHERE product_id = ?',
                        (details.get("quantity"), details.get("product_id"))
                    )
                elif self.site_name == "payment" and op_type == "INSERT_PAYMENT":
                    cursor.execute(
                        'UPDATE payment_status SET status = ? WHERE payment_id = ?',
                        ("completed", details.get("payment_id"))
                    )
        
        self.conn.commit()
    
    def abort(self, transaction_id: str):
        """
        Abort phase: Rollback the transaction.

        PRESUMED ABORT OPTIMIZATION (for thesis/demo counting):
        - Participants do NOT write an ABORT record.
        - Absence of COMMIT implies ABORT.
        """
        cursor = self.conn.cursor()
        cursor.execute('SELECT operation, details FROM transaction_log WHERE transaction_id = ?', (transaction_id,))
        logs = cursor.fetchall()

        # Undo các operations đã prepare
        for log in logs:
            if log["operation"] == "PREPARE":
                details = json.loads(log["details"]) if log["details"] else {}
                self._undo_operation(transaction_id, details)

        self.conn.commit()

        # NOTE: Không ghi ABORT log ở participant (Presumed Abort model)
    
    def _undo_operation(self, transaction_id: str, operation: Dict[str, Any]):
        """Undo a prepared operation"""
        cursor = self.conn.cursor()
        op_type = operation.get("type")
        
        if op_type == "INSERT_ORDER":
            cursor.execute('DELETE FROM order_header WHERE order_id = ?', (operation["order_id"],))
        elif op_type == "RESERVE_INVENTORY":
            cursor.execute(
                'UPDATE inventory_stock SET reserved = reserved - ? WHERE product_id = ?',
                (operation["quantity"], operation["product_id"])
            )
        elif op_type == "INSERT_PAYMENT":
            cursor.execute('DELETE FROM payment_status WHERE payment_id = ?', (operation["payment_id"],))
    
    def get_status(self) -> Dict[str, Any]:
        """Get site status — uses in-memory counter, no SQLite query needed."""
        return {
            "site_id": self.site_id,
            "site_name": self.site_name,
            "database": self.db_path,
            "transaction_logs": self._log_count
        }
    
    def seed_data(self):
        """Seed initial data for testing"""
        cursor = self.conn.cursor()
        
        if self.site_name == "inventory":
            cursor.execute('SELECT COUNT(*) as count FROM inventory_stock')
            if cursor.fetchone()["count"] == 0:
                # Tạo 500 sản phẩm với quantity = 100
                product_names = [
                    'Laptop', 'Mouse', 'Keyboard', 'Monitor', 'Headphones',
                    'Smartphone', 'Tablet', 'Camera', 'Speaker', 'Charger'
                ]
                for i in range(500):
                    cursor.execute(
                        'INSERT INTO inventory_stock (product_id, product_name, quantity, reserved, site_id) VALUES (?, ?, ?, ?, ?)',
                        (200 + i, f"{product_names[i % len(product_names)]} {i}", 
                         100, 0, self.site_id)
                    )
                self.conn.commit()
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
