"""
Configuration module for 2PC Distributed Database System
"""

import os

# BASE_DIR = thư mục gốc của project
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CONFIG = {
    "coordinator": {
        "host": "localhost",
        "port": 9000,
        "sites": {
            "order": {"host": "localhost", "port": 8001},
            "inventory": {"host": "localhost", "port": 8002},
            "payment": {"host": "localhost", "port": 8003},
        }
    },
    "database": {
        "path": os.path.join(BASE_DIR, "datasets"),
        "order_db": "order_site.db",
        "inventory_db": "inventory_site.db",
        "payment_db": "payment_site.db",
    },
    "logging": {
        "path": os.path.join(BASE_DIR, "logs"),
        "level": "INFO",
    },
    "results": {
        "path": os.path.join(BASE_DIR, "results"),
    },
    "benchmark": {
        "num_transactions": 100,
        "timeout": 30,
        "success_ratio": 0.7,
    }
}

# Site IDs: 1=Order, 2=Inventory, 3=Payment
SITE_IDS = {
    "order": 1,
    "inventory": 2,
    "payment": 3,
}

SITE_NAMES = {v: k for k, v in SITE_IDS.items()}
