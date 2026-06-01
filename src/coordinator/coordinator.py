"""
2PC Coordinator with Presumed Abort Optimization
Topic #32: Category 3 - Transaction Processing & Recovery
"""

import time
import json
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from flask import Flask, request, jsonify

from ..common.config import CONFIG, SITE_IDS
from ..common.messages import MessageType, TwoPhaseCommitMessage, TransactionContext
from ..common.logger import get_metrics_collector


class CoordinatorState(Enum):
    """Coordinator states in 2PC"""
    INIT = "init"
    VOTING = "voting"
    COMMIT = "commit"
    ABORT = "abort"
    COMMITTED = "committed"
    ABORTED = "aborted"


@dataclass
class CoordinatorTransaction:
    """Transaction state maintained by coordinator"""
    transaction_id: str
    participants: List[int]
    state: CoordinatorState
    votes: Dict[int, bool] = field(default_factory=dict)
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    abort_log_written: bool = False
    commit_log_written: bool = False


class TwoPhaseCommitCoordinator:
    """
    2PC Coordinator implementing Presumed Abort optimization.
    
    Key Optimization (Presumed Abort):
    - Coordinator does NOT write abort log when decision is ABORT
    - On recovery, if no commit log found, transaction is presumed aborted
    """

    def __init__(self, host: str = "0.0.0.0", port: int = 9000):
        self.host = host
        self.port = port
        self.url = f"http://{host}:{port}"
        self.metrics = get_metrics_collector()
        
        self.transactions: Dict[str, CoordinatorTransaction] = {}
        self.app = Flask(__name__)
        self.coordinator_log: List[Dict] = []
        
        self._setup_routes()
        self.logger = logging.getLogger("2PC-Coordinator")
    
    def _setup_routes(self):
        """Setup Flask routes for coordinator"""
        
        @self.app.route('/', methods=['GET'])
        def index():
            return jsonify({
                "service": "2PC Coordinator with Presumed Abort",
                "version": "1.0",
                "endpoints": {
                    "GET /": "This page",
                    "GET /status": "Coordinator status",
                    "POST /transaction/submit": "Submit a transaction",
                    "GET /transaction/<id>/status": "Get transaction status",
                    "GET /metrics": "I/O metrics"
                },
                "sites": {
                    "order": "http://localhost:8001",
                    "inventory": "http://localhost:8002",
                    "payment": "http://localhost:8003"
                }
            })
        
        @self.app.route('/status', methods=['GET'])
        def status():
            return jsonify({
                "service": "2PC Coordinator",
                "status": "running",
                "port": self.port,
                "active_transactions": len(self.transactions)
            })
        
        @self.app.route('/transaction/<transaction_id>/status', methods=['GET'])
        def get_transaction_status(transaction_id):
            if transaction_id in self.transactions:
                tx = self.transactions[transaction_id]
                return jsonify({
                    "transaction_id": transaction_id,
                    "state": tx.state.value,
                    "votes": {str(k): v for k, v in tx.votes.items()},
                    "duration_ms": (time.time() - tx.start_time) * 1000
                })
            return jsonify({"error": "Transaction not found"}), 404
        
        @self.app.route('/transaction/submit', methods=['POST'])
        def submit_transaction():
            """Submit a new transaction for 2PC processing"""
            data = request.get_json(force=True) if request.is_json else {}
            transaction_id = data.get('transaction_id')
            participants = data.get('participants', [1, 2, 3])
            operations = data.get('operations', [])
            
            if not transaction_id:
                return jsonify({"error": "transaction_id required"}), 400
            
            result = self.submit_transaction(transaction_id, participants, operations)
            return jsonify(result)
        
        @self.app.route('/transaction/<transaction_id>/vote', methods=['POST'])
        def receive_vote(transaction_id):
            """Receive vote from a participant"""
            data = request.get_json(force=True) if request.is_json else {}
            site_id = data.get('site_id')
            vote = data.get('vote')
            
            result = self.receive_vote(transaction_id, site_id, vote)
            return jsonify(result)
        
        @self.app.route('/metrics', methods=['GET'])
        def get_metrics():
            """Get coordinator metrics"""
            return jsonify(self.metrics.get_summary())

        @self.app.route('/reset', methods=['POST'])
        def reset_metrics():
            """Reset all metrics"""
            from ..common.logger import reset_metrics
            self.metrics = reset_metrics()
            self.transactions = {}
            self.coordinator_log = []
            return jsonify({"status": "reset", "message": "Metrics reset"})

        @self.app.route('/recovery', methods=['GET'])
        def recover_transactions():
            """Recovery endpoint: find in-doubt transactions"""
            transaction_id = request.args.get('transaction_id')
            if transaction_id:
                if transaction_id in self.transactions:
                    tx = self.transactions[transaction_id]
                    return jsonify({
                        "transaction_id": transaction_id,
                        "state": tx.state.value,
                        "votes": {str(k): v for k, v in tx.votes.items()},
                        "commit_log_written": tx.commit_log_written,
                        "abort_log_written": tx.abort_log_written,
                        "recovery_decision": (
                            "commit" if tx.commit_log_written
                            else "abort" if tx.abort_log_written
                            else "presumed_abort" if tx.state in (CoordinatorState.ABORT, CoordinatorState.ABORTED)
                            else "in_doubt"
                        )
                    })
                return jsonify({"error": "Transaction not found"}), 404
            else:
                in_doubt = []
                for txn_id, tx in self.transactions.items():
                    if tx.state in (CoordinatorState.VOTING, CoordinatorState.COMMIT, CoordinatorState.ABORT):
                        in_doubt.append({
                            "transaction_id": txn_id,
                            "state": tx.state.value,
                            "commit_log_written": tx.commit_log_written,
                            "abort_log_written": tx.abort_log_written
                        })
                return jsonify({
                    "in_doubt_transactions": in_doubt,
                    "total": len(in_doubt)
                })
    
    def _log_coordinator(self, transaction_id: str, action: str, details: str = "",
                         force_sync: bool = True):
        """Log coordinator action"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "transaction_id": transaction_id,
            "action": action,
            "details": details
        }
        self.coordinator_log.append(entry)
        
        # Record I/O metric
        self.metrics.log_io_operation(
            operation="write",
            transaction_id=transaction_id,
            site_id=0,  # Coordinator
            log_type=action,
            size_bytes=len(json.dumps(entry)),
            force_sync=force_sync
        )
    
    def submit_transaction(self, transaction_id: str, participants: List[int],
                          operations: List[Dict]) -> Dict:
        """
        Submit a new transaction for 2PC processing.
        
        Flow:
        1. Create transaction context
        2. Send PREPARE to all participants (Phase 1)
        3. Wait for votes
        4. Make decision (COMMIT/ABORT) (Phase 2)
        5. Send decision to participants
        """
        self.logger.info(f"Submitting transaction {transaction_id}")
        self.metrics.start_transaction(transaction_id)
        
        # Tạo transaction context
        self.transactions[transaction_id] = CoordinatorTransaction(
            transaction_id=transaction_id,
            participants=participants,
            state=CoordinatorState.VOTING
        )
        
        # PHASE 1: PREPARE
        vote_results = self._send_prepare(transaction_id, participants, operations)
        
        # Kiểm tra votes
        all_vote_yes = all(v for v in vote_results.values())
        any_vote_no = any(not v for v in vote_results.values())
        
        start_time = time.time()
        
        # PHASE 2: Quyết định
        if all_vote_yes:
            # COMMIT
            self.logger.info(f"Transaction {transaction_id}: All votes YES - COMMIT")
            self.transactions[transaction_id].state = CoordinatorState.COMMIT
            
            # Ghi COMMIT log (cần thiết cho recovery)
            self._log_coordinator(transaction_id, "COMMIT", "Decision: COMMIT", force_sync=True)
            self.transactions[transaction_id].commit_log_written = True
            
            self._send_commit(transaction_id, participants)
            self.transactions[transaction_id].state = CoordinatorState.COMMITTED
            
            duration_ms = (time.time() - start_time) * 1000
            self.metrics.end_transaction(transaction_id, "committed", 
                                         protocol_type="presumed_abort",
                                         duration_ms=duration_ms)
            
            return {
                "transaction_id": transaction_id,
                "status": "committed",
                "votes": vote_results,
                "duration_ms": duration_ms
            }
        
        elif any_vote_no:
            # ABORT
            self.logger.info(f"Transaction {transaction_id}: Some votes NO - ABORT")
            self.transactions[transaction_id].state = CoordinatorState.ABORT
            
            # PRESUMED ABORT: KHÔNG ghi ABORT log!
            # Lý do: Khi recovery, không có COMMIT log = coi như ABORT
            self.transactions[transaction_id].abort_log_written = False
            
            self._send_abort(transaction_id, participants)
            self.transactions[transaction_id].state = CoordinatorState.ABORTED
            
            duration_ms = (time.time() - start_time) * 1000
            self.metrics.end_transaction(transaction_id, "aborted",
                                         protocol_type="presumed_abort",
                                         duration_ms=duration_ms)
            
            return {
                "transaction_id": transaction_id,
                "status": "aborted",
                "votes": vote_results,
                "reason": "Participant voted ABORT",
                "duration_ms": duration_ms
            }
        
        return {
            "transaction_id": transaction_id,
            "status": "timeout",
            "votes": vote_results
        }
    
    def _send_prepare(self, transaction_id: str, participants: List[int],
                      operations: List[Dict]) -> Dict[int, bool]:
        """Send PREPARE message to all participants in parallel"""
        vote_results: Dict[int, bool] = {}

        def send_prepare_to_site(site_id: int) -> Tuple[int, bool]:
            """Helper to send PREPARE to a single site"""
            site = self._get_site_url(site_id)
            try:
                response = requests.post(
                    f"{site}/prepare",
                    json={
                        "transaction_id": transaction_id,
                        "operations": operations
                    },
                    timeout=10
                )
                if response.status_code == 200:
                    data = response.json()
                    vote = data.get("vote", False)
                    return site_id, vote
            except Exception as e:
                self.logger.error(f"Error sending PREPARE to site {site_id}: {e}")
            return site_id, False

        # Gửi PREPARE song song
        with ThreadPoolExecutor(max_workers=len(participants)) as executor:
            futures = {executor.submit(send_prepare_to_site, site_id): site_id
                       for site_id in participants}
            for future in as_completed(futures):
                site_id, vote = future.result()
                vote_results[site_id] = vote

                if vote:
                    self.logger.info(f"Site {site_id} voted COMMIT for {transaction_id}")
                else:
                    self.logger.warning(f"Site {site_id} voted ABORT for {transaction_id}")

        return vote_results
    
    def _send_commit(self, transaction_id: str, participants: List[int]):
        """Send COMMIT message to all participants in parallel"""
        def send_commit_to_site(site_id: int):
            site = self._get_site_url(site_id)
            try:
                requests.post(
                    f"{site}/commit",
                    json={"transaction_id": transaction_id},
                    timeout=10
                )
                self.logger.info(f"Sent COMMIT to site {site_id}")
            except Exception as e:
                self.logger.error(f"Error sending COMMIT to site {site_id}: {e}")

        with ThreadPoolExecutor(max_workers=len(participants)) as executor:
            futures = [executor.submit(send_commit_to_site, sid) for sid in participants]
            for f in as_completed(futures):
                f.result()

    def _send_abort(self, transaction_id: str, participants: List[int]):
        """Send ABORT message to all participants in parallel"""
        def send_abort_to_site(site_id: int):
            site = self._get_site_url(site_id)
            try:
                requests.post(
                    f"{site}/abort",
                    json={"transaction_id": transaction_id},
                    timeout=10
                )
                self.logger.info(f"Sent ABORT to site {site_id}")
            except Exception as e:
                self.logger.error(f"Error sending ABORT to site {site_id}: {e}")

        with ThreadPoolExecutor(max_workers=len(participants)) as executor:
            futures = [executor.submit(send_abort_to_site, sid) for sid in participants]
            for f in as_completed(futures):
                f.result()
    
    def receive_vote(self, transaction_id: str, site_id: int, vote: bool) -> Dict:
        """Receive vote from a participant (async interface)"""
        if transaction_id in self.transactions:
            self.transactions[transaction_id].votes[site_id] = vote
            return {"status": "vote_recorded"}
        return {"error": "Transaction not found"}
    
    def _get_site_url(self, site_id: int) -> str:
        """Get URL for a site by ID"""
        site_mapping = {
            1: CONFIG["coordinator"]["sites"]["order"],
            2: CONFIG["coordinator"]["sites"]["inventory"],
            3: CONFIG["coordinator"]["sites"]["payment"],
        }
        site_config = site_mapping.get(site_id, {})
        return f"http://{site_config.get('host', 'localhost')}:{site_config.get('port', 8000)}"
    
    def run(self):
        """Run the coordinator server"""
        self.logger.info(f"Starting 2PC Coordinator on {self.host}:{self.port}")
        self.app.run(host=self.host, port=self.port, debug=False, threaded=False)


def create_coordinator(host: str = "localhost", port: int = 9000) -> TwoPhaseCommitCoordinator:
    """Factory function to create coordinator"""
    return TwoPhaseCommitCoordinator(host=host, port=port)


if __name__ == "__main__":
    coordinator = create_coordinator()
    coordinator.run()
