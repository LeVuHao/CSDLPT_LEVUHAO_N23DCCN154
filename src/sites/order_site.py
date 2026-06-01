"""
Order Site - Site A for Order Service
Handles Order_Header table operations
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.sites.base_site import BaseSite
from src.database.db_manager import SiteDatabase


class OrderSite(BaseSite):
    """Order Service Site - handles order_header operations"""

    def __init__(self, port: int = 8001):
        super().__init__(site_name="order", site_id=1, port=port)
        self.db = SiteDatabase("order", self.site_id)

    def get_database(self):
        return self.db

    def prepare_operation(self, transaction_id: str, operations: list) -> tuple:
        """Prepare order operations"""
        if not operations:
            return True, ""  # Không có op = vote yes

        for op in operations:
            success, error = self.db.prepare(transaction_id, op)
            if not success:
                return False, error

        return True, ""

    def commit_transaction(self, transaction_id: str):
        """Commit order transaction"""
        self.db.commit(transaction_id)

    def abort_transaction(self, transaction_id: str):
        """Abort order transaction"""
        self.db.abort(transaction_id)


def main():
    site = OrderSite(port=8001)
    site.run()


if __name__ == "__main__":
    main()
