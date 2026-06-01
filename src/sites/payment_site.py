"""
Payment Site - Site C for Payment Service
Handles Payment_Status table operations
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.sites.base_site import BaseSite
from src.database.db_manager import SiteDatabase


class PaymentSite(BaseSite):
    """Payment Service Site - handles payment_status operations"""

    def __init__(self, port: int = 8003):
        super().__init__(site_name="payment", site_id=3, port=port)
        self.db = SiteDatabase("payment", self.site_id)

    def get_database(self):
        return self.db

    def prepare_operation(self, transaction_id: str, operations: list) -> tuple:
        """Prepare payment operations"""
        if not operations:
            return True, ""

        for op in operations:
            success, error = self.db.prepare(transaction_id, op)
            if not success:
                return False, error

        return True, ""

    def commit_transaction(self, transaction_id: str):
        """Commit payment transaction"""
        self.db.commit(transaction_id)

    def abort_transaction(self, transaction_id: str):
        """Abort payment transaction"""
        self.db.abort(transaction_id)


def main():
    site = PaymentSite(port=8003)
    site.run()


if __name__ == "__main__":
    main()
