"""
Basic 2PC Coordinator (without Presumed Abort optimization)
This is used to compare with Presumed Abort implementation.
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

from ..common.config import CONFIG
from ..common.logger import get_metrics_collector


class BasicCoordinatorState(Enum):
    """Coordinator states in Basic 2PC"""
    INIT = "init"
    VOTING = "voting"
    COMMIT = "commit"
    ABORT = "abort"
    COMMITTED = "committed"
    ABORTED = "aborted"


@dataclass
class BasicCoordinatorTransaction:
    """Transaction state maintained by coordinator"""
    transaction_id: str
    participants: List[int]
    state: BasicCoordinatorState
    votes: Dict[int, bool] = field(default_factory=dict)
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    abort_log_written: bool = False
    commit_log_written: bool = False


class BasicTwoPhaseCommitCoordinator:
    """
    Basic 2PC Coordinator WITHOUT Presumed Abort optimization.
    
    Key Difference from Presumed Abort:
    - ALWAYS writes ABORT log when decision is ABORT
    """

    def __init__(self, host: str = "0.0.0.0", port: int = 9001):
        self.host = host
        self.port = port
        self.url = f"http://{host}:{port}"
        self.metrics = get_metrics_collector()
        
        self.transactions: Dict[str, BasicCoordinatorTransaction] = {}
        self.app = Flask(__name__)
        self.coordinator_log: List[Dict] = []
        
        self._setup_routes()
        self.logger = logging.getLogger("Basic-2PC-Coordinator")
    
    def _setup_routes(self):
        """Setup Flask routes for coordinator"""
        
        @self.app.route('/', methods=['GET'])
        def index():
            return jsonify({
                "service": "Basic 2PC Coordinator (NO Presumed Abort)",
                "version": "1.0",
                "port": self.port,
                "note": "This version ALWAYS writes ABORT log"
            })
        
        @self.app.route('/status', methods=['GET'])
        def status():
            return jsonify({
                "service": "Basic 2PC Coordinator",
                "status": "running",
                "port": self.port,
                "active_transactions": len(self.transactions)
            })
        
        @self.app.route('/transaction/submit', methods=['POST'])
        def submit_transaction():
            data = request.json
            transaction_id = data.get('transaction_id')
            participants = data.get('participants', [1, 2, 3])
            operations = data.get('operations', [])
            
            if not transaction_id:
                return jsonify({"error": "transaction_id required"}), 400
            
            result = self.submit_transaction(transaction_id, participants, operations)
            return jsonify(result)
        
        @self.app.route('/metrics', methods=['GET'])
        def get_metrics():
            return jsonify(self.metrics.get_summary())

        @self.app.route('/reset', methods=['POST'])
        def reset_metrics():
            from ..common.logger import reset_metrics
            self.metrics = reset_metrics()
            self.transactions = {}
            self.coordinator_log = []
            return jsonify({"status": "reset", "message": "Metrics reset"})
    
    def _log_coordinator(self, transaction_id: str, action: str, details: str = "",
                         force_sync: bool = True):
        """Log coordinator action - BASIC 2PC always writes both COMMIT and ABORT logs"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "transaction_id": transaction_id,
            "action": action,
            "details": details
        }
        self.coordinator_log.append(entry)
        
        self.metrics.log_io_operation(
            operation="write",
            transaction_id=transaction_id,
            site_id=0,
            log_type=action,
            size_bytes=len(json.dumps(entry)),
            force_sync=force_sync
        )
    
    def submit_transaction(self, transaction_id: str, participants: List[int],
                          operations: List[Dict]) -> Dict:
        """
        Submit a new transaction for Basic 2PC processing.
        
        DIFFERENCE from Presumed Abort:
        - Step 4 always writes decision log (COMMIT or ABORT).
        """
        self.logger.info(f"[BASIC 2PC] Submitting transaction {transaction_id}")
        self.metrics.start_transaction(transaction_id)
        
        self.transactions[transaction_id] = BasicCoordinatorTransaction(
            transaction_id=transaction_id,
            participants=participants,
            state=BasicCoordinatorState.VOTING
        )
        
        # PHASE 1: PREPARE
        vote_results = self._send_prepare(transaction_id, participants, operations)
        
        all_vote_yes = all(v for v in vote_results.values())
        any_vote_no = any(not v for v in vote_results.values())
        
        start_time = time.time()
        
        if all_vote_yes:
            # PHASE 2a: COMMIT
            self.logger.info(f"[BASIC 2PC] Transaction {transaction_id}: ALL YES - COMMIT")
            self.transactions[transaction_id].state = BasicCoordinatorState.COMMIT
            
            self._log_coordinator(transaction_id, "COMMIT", "Decision: COMMIT", force_sync=True)
            self.transactions[transaction_id].commit_log_written = True
            
            self._send_commit(transaction_id, participants)
            self.transactions[transaction_id].state = BasicCoordinatorState.COMMITTED
            
            duration_ms = (time.time() - start_time) * 1000
            self.metrics.end_transaction(transaction_id, "committed", 
                                         protocol_type="basic_2pc",
                                         duration_ms=duration_ms)
            
            return {
                "transaction_id": transaction_id,
                "status": "committed",
                "votes": vote_results,
                "duration_ms": duration_ms,
                "protocol": "basic_2pc"
            }
        
        elif any_vote_no:
            # PHASE 2b: ABORT
            self.logger.info(f"[BASIC 2PC] Transaction {transaction_id}: SOME NO - ABORT")
            self.transactions[transaction_id].state = BasicCoordinatorState.ABORT
            
            # BASIC 2PC: Always writes ABORT log (ĐÂY LÀ ĐIỂM KHÁC!)
            self._log_coordinator(transaction_id, "ABORT", "Decision: ABORT", force_sync=True)
            self.transactions[transaction_id].abort_log_written = True
            
            self._send_abort(transaction_id, participants)
            self.transactions[transaction_id].state = BasicCoordinatorState.ABORTED
            
            duration_ms = (time.time() - start_time) * 1000
            self.metrics.end_transaction(transaction_id, "aborted",
                                         protocol_type="basic_2pc",
                                         duration_ms=duration_ms)
            
            return {
                "transaction_id": transaction_id,
                "status": "aborted",
                "votes": vote_results,
                "reason": "Participant voted ABORT",
                "duration_ms": duration_ms,
                "protocol": "basic_2pc"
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

        with ThreadPoolExecutor(max_workers=len(participants)) as executor:
            futures = {executor.submit(send_prepare_to_site, site_id): site_id
                       for site_id in participants}
            for future in as_completed(futures):
                site_id, vote = future.result()
                vote_results[site_id] = vote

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
            except Exception as e:
                self.logger.error(f"Error sending ABORT to site {site_id}: {e}")

        with ThreadPoolExecutor(max_workers=len(participants)) as executor:
            futures = [executor.submit(send_abort_to_site, sid) for sid in participants]
            for f in as_completed(futures):
                f.result()
    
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
        self.logger.info(f"Starting Basic 2PC Coordinator on {self.host}:{self.port}")
        self.app.run(host=self.host, port=self.port, debug=False, threaded=False)


def create_basic_coordinator(host: str = "localhost", port: int = 9001) -> BasicTwoPhaseCommitCoordinator:
    """Factory function to create basic coordinator"""
    return BasicTwoPhaseCommitCoordinator(host=host, port=port)


if __name__ == "__main__":
    coordinator = create_basic_coordinator()
    coordinator.run()
