"""
Base Site class for 2PC Distributed Database Participants
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple
import logging
import requests
import json
import os
from flask import Flask, request, jsonify

from ..common.logger import get_metrics_collector, reset_metrics
from ..common.config import CONFIG


class BaseSite(ABC):
    """Base class for distributed database sites"""

    def __init__(self, site_name: str, site_id: int, port: int):
        self.site_name = site_name
        self.site_id = site_id
        self.port = port
        self.url = f"http://localhost:{port}"
        self.metrics = get_metrics_collector()
        
        self.app = Flask(__name__)
        self.pending_transactions: Dict[str, Dict] = {}
        self.logger = logging.getLogger(f"Site-{site_name}")
        
        self._setup_routes()
    
    @abstractmethod
    def get_database(self):
        """Return site-specific database instance"""
        pass
    
    @abstractmethod
    def prepare_operation(self, transaction_id: str, operations: list) -> Tuple[bool, str]:
        """Prepare the transaction. Returns (can_commit, error_message)"""
        pass
    
    @abstractmethod
    def commit_transaction(self, transaction_id: str):
        """Commit the transaction locally"""
        pass
    
    @abstractmethod
    def abort_transaction(self, transaction_id: str):
        """Abort/rollback the transaction locally"""
        pass
    
    def _setup_routes(self):
        """Setup Flask routes for site"""
        
        @self.app.route('/status', methods=['GET'])
        def status():
            db = self.get_database()
            return jsonify(db.get_status())

        @self.app.route('/metrics', methods=['GET'])
        def metrics():
            summary = self.metrics.get_summary()
            summary.update({
                "service": self.site_name,
                "site_id": self.site_id,
                "role": "participant",
            })
            return jsonify(summary)

        @self.app.route('/reset', methods=['POST'])
        def reset_site():
            self.metrics = reset_metrics()
            db = self.get_database()
            if hasattr(db, 'metrics'):
                db.metrics = self.metrics
            self.pending_transactions = {}
            return jsonify({
                "status": "reset",
                "message": f"{self.site_name} metrics reset",
                "site_id": self.site_id,
            })

        @self.app.route('/reset-db', methods=['POST'])
        def reset_site_db():
            """Hard reset: delete the SQLite database file and reinitialize."""
            db = self.get_database()
            db_path = db.db_path

            # Close existing connection
            if db.conn:
                db.conn.close()

            # Delete DB file
            deleted = False
            if os.path.exists(db_path):
                try:
                    os.remove(db_path)
                    deleted = True
                except Exception as e:
                    return jsonify({
                        "status": "error",
                        "message": f"Failed to delete {db_path}: {e}",
                        "site_id": self.site_id,
                    }), 500

            # Reinitialize
            db._init_connection()
            db.seed_data()

            # Reset in-memory state too
            self.metrics = reset_metrics()
            self.pending_transactions = {}

            return jsonify({
                "status": "reset",
                "message": f"{self.site_name} DB deleted and reinitialized",
                "site_id": self.site_id,
                "db_deleted": deleted,
                "db_path": db_path,
            })
        
        @self.app.route('/prepare', methods=['POST'])
        def prepare():
            """
            PREPARE phase: Execute operation and vote.
            Returns VOTE_COMMIT or VOTE_ABORT.
            """
            data = request.get_json(force=True) if request.is_json else {}
            transaction_id = data.get('transaction_id')
            operations = data.get('operations', [])
            
            self.logger.info(f"Received PREPARE for {transaction_id}")
            
            try:
                # Lọc operations cho site này
                site_operations = [
                    op for op in operations 
                    if op.get('site_id') == self.site_id
                ]
                
                can_commit, error = self.prepare_operation(transaction_id, site_operations)
                
                if can_commit:
                    return jsonify({
                        "vote": True,
                        "message": "VOTE_COMMIT",
                        "transaction_id": transaction_id
                    })
                else:
                    return jsonify({
                        "vote": False,
                        "message": "VOTE_ABORT",
                        "error": error,
                        "transaction_id": transaction_id
                    })
                    
            except Exception as e:
                self.logger.error(f"Prepare failed for {transaction_id}: {e}")
                return jsonify({
                    "vote": False,
                    "message": "VOTE_ABORT",
                    "error": str(e),
                    "transaction_id": transaction_id
                })
        
        @self.app.route('/commit', methods=['POST'])
        def commit():
            """COMMIT phase: Finalize the transaction"""
            data = request.json
            transaction_id = data.get('transaction_id')
            
            self.logger.info(f"Received COMMIT for {transaction_id}")
            
            try:
                self.commit_transaction(transaction_id)
                return jsonify({
                    "status": "committed",
                    "transaction_id": transaction_id
                })
            except Exception as e:
                self.logger.error(f"Commit failed for {transaction_id}: {e}")
                return jsonify({
                    "status": "error",
                    "error": str(e)
                })
        
        @self.app.route('/abort', methods=['POST'])
        def abort():
            """
            ABORT phase: Rollback the transaction.
            PRESUMED ABORT: Không ghi ABORT log (tiết kiệm I/O).
            """
            data = request.json
            transaction_id = data.get('transaction_id')
            
            self.logger.info(f"Received ABORT for {transaction_id}")
            
            try:
                self.abort_transaction(transaction_id)
                return jsonify({
                    "status": "aborted",
                    "transaction_id": transaction_id
                })
            except Exception as e:
                self.logger.error(f"Abort failed for {transaction_id}: {e}")
                return jsonify({
                    "status": "error",
                    "error": str(e)
                })
        
        @self.app.route('/recovery', methods=['GET'])
        def recovery():
            """
            Recovery interface for handling uncertain transactions.
            PRESUMED ABORT: Nếu không có COMMIT log → coi như ABORT.
            """
            transaction_id = request.args.get('transaction_id')
            
            db = self.get_database()
            cursor = db.conn.cursor()
            cursor.execute(
                'SELECT operation FROM transaction_log WHERE transaction_id = ? ORDER BY log_id',
                (transaction_id,)
            )
            logs = [row['operation'] for row in cursor.fetchall()]
            
            if 'COMMIT' in logs:
                return jsonify({
                    "transaction_id": transaction_id,
                    "status": "committed",
                    "recovery_action": "none"
                })
            else:
                # PRESUMED ABORT: Không có COMMIT log = abort
                return jsonify({
                    "transaction_id": transaction_id,
                    "status": "aborted",
                    "recovery_action": "rollback",
                    "note": "Presumed Abort: No commit log found"
                })
    
    def run(self):
        """Run the site server"""
        self.logger.info(f"Starting {self.site_name} site on port {self.port}")
        self.app.run(host='0.0.0.0', port=self.port, debug=False, threaded=True, use_reloader=False)
