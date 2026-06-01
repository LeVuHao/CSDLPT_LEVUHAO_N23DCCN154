"""
Inventory Site - Site B for Inventory Service
Handles Inventory_Stock table operations
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.sites.base_site import BaseSite
from src.database.db_manager import SiteDatabase


class InventorySite(BaseSite):
    """Inventory Service Site - handles inventory_stock operations"""

    def __init__(self, port: int = 8002):
        super().__init__(site_name="inventory", site_id=2, port=port)
        self.db = SiteDatabase("inventory", self.site_id)

    def get_database(self):
        return self.db

    def prepare_operation(self, transaction_id: str, operations: list) -> tuple:
        """Prepare inventory operations"""
        if not operations:
            return True, ""

        for op in operations:
            success, error = self.db.prepare(transaction_id, op)
            if not success:
                return False, error

        return True, ""

    def commit_transaction(self, transaction_id: str):
        """Commit inventory transaction"""
        self.db.commit(transaction_id)

    def abort_transaction(self, transaction_id: str):
        """Abort inventory transaction"""
        self.db.abort(transaction_id)


def main():
    site = InventorySite(port=8002)
    site.run()


if __name__ == "__main__":
    main()
