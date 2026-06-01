"""
Logger module with I/O metrics tracking for 2PC analysis
Counts log force-writes (fsync calls) for performance comparison
"""

import os
import json
import time
import logging
from datetime import datetime
from typing import Dict, List, Any
from threading import Lock
from dataclasses import dataclass, field, asdict
from pathlib import Path

from .config import CONFIG


@dataclass
class IOLogEntry:
    """Single I/O operation log entry"""
    timestamp: float
    operation: str  # write, force_sync, read
    transaction_id: str
    site_id: int
    log_type: str  # begin, prepare, commit, abort, ack
    size_bytes: int = 0


@dataclass
class TransactionMetrics:
    """Metrics for a single transaction"""
    transaction_id: str
    num_log_writes: int = 0
    num_force_syncs: int = 0
    total_bytes_written: int = 0
    coordinator_writes: int = 0
    participant_writes: int = 0
    commit_time_ms: float = 0
    status: str = ""
    protocol_type: str = "presumed_abort"


class MetricsCollector:
    """
    Centralized metrics collector for tracking I/O operations.
    Simulates log force-write counting as in real distributed databases.
    """
    
    def __init__(self):
        self.lock = Lock()
        self.io_log: List[IOLogEntry] = []
        self.transaction_metrics: Dict[str, TransactionMetrics] = {}
        self.site_metrics: Dict[int, Dict[str, int]] = {}
        self.coordinator_metrics: Dict[str, int] = {}
        
        # Statistics
        self.total_log_writes = 0
        self.total_force_syncs = 0
        self.total_transactions = 0
        self.committed_transactions = 0
        self.aborted_transactions = 0
        
        self._setup_file_logging()
    
    def _setup_file_logging(self):
        """Setup file-based logging for audit trail - only once"""
        if hasattr(self, '_logging_setup') and self._logging_setup:
            return
            
        log_path = Path(CONFIG["logging"]["path"])
        log_path.mkdir(parents=True, exist_ok=True)
        
        app_log = log_path / "application.log"
        
        file_handler = logging.FileHandler(app_log, mode='a')
        file_handler.setLevel(logging.ERROR)
        file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        
        logging.basicConfig(
            level=logging.ERROR,
            handlers=[file_handler]
        )
        self.logger = logging.getLogger("2PC-System")
        self.logger.setLevel(logging.ERROR)
        
        self._logging_setup = True
    
    def log_io_operation(self, operation: str, transaction_id: str, 
                         site_id: int, log_type: str, size_bytes: int = 0,
                         force_sync: bool = True):
        """
        Log an I/O operation.
        
        In real systems, force_sync=True means calling fsync() after write,
        which guarantees durability but is expensive.
        
        Presumed Abort optimization: We skip force_sync for ABORT decisions.
        """
        entry = IOLogEntry(
            timestamp=time.time(),
            operation=operation,
            transaction_id=transaction_id,
            site_id=site_id,
            log_type=log_type,
            size_bytes=size_bytes
        )
        
        with self.lock:
            self.io_log.append(entry)
            
            # Tạo metrics cho transaction nếu chưa có
            if transaction_id not in self.transaction_metrics:
                self.transaction_metrics[transaction_id] = TransactionMetrics(
                    transaction_id=transaction_id
                )
            
            metrics = self.transaction_metrics[transaction_id]
            
            # Đếm log writes
            if operation == "write":
                metrics.num_log_writes += 1
                metrics.total_bytes_written += size_bytes
                self.total_log_writes += 1
                
                # Phân biệt ghi từ Coordinator (site_id=0) hay Sites
                if site_id == 0:
                    metrics.coordinator_writes += 1
                else:
                    metrics.participant_writes += 1
            
            # Đếm force-syncs (fsync = ghi xuống đĩa)
            if force_sync:
                metrics.num_force_syncs += 1
                self.total_force_syncs += 1
            
            # Cập nhật metrics riêng cho từng site
            if site_id not in self.site_metrics:
                self.site_metrics[site_id] = {"writes": 0, "force_syncs": 0}
            if operation == "write":
                self.site_metrics[site_id]["writes"] += 1
            if force_sync:
                self.site_metrics[site_id]["force_syncs"] += 1
    
    def start_transaction(self, transaction_id: str):
        """Record transaction start"""
        with self.lock:
            self.transaction_metrics[transaction_id] = TransactionMetrics(
                transaction_id=transaction_id
            )
            self.total_transactions += 1
            self.logger.info(f"Transaction {transaction_id} started")
    
    def end_transaction(self, transaction_id: str, status: str, 
                        protocol_type: str = "presumed_abort", duration_ms: float = 0):
        """Record transaction completion"""
        with self.lock:
            if transaction_id in self.transaction_metrics:
                metrics = self.transaction_metrics[transaction_id]
                metrics.status = status
                metrics.protocol_type = protocol_type
                metrics.commit_time_ms = duration_ms
                
                if status == "committed":
                    self.committed_transactions += 1
                elif status == "aborted":
                    self.aborted_transactions += 1
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics"""
        with self.lock:
            return {
                "total_transactions": self.total_transactions,
                "committed": self.committed_transactions,
                "aborted": self.aborted_transactions,
                "total_log_writes": self.total_log_writes,
                "total_force_syncs": self.total_force_syncs,
                "avg_log_writes_per_tx": (
                    self.total_log_writes / self.total_transactions 
                    if self.total_transactions > 0 else 0
                ),
                "avg_force_syncs_per_tx": (
                    self.total_force_syncs / self.total_transactions 
                    if self.total_transactions > 0 else 0
                ),
                "site_metrics": self.site_metrics,
            }
    
    def get_transaction_details(self, transaction_id: str) -> Dict[str, Any]:
        """Get detailed metrics for a specific transaction"""
        with self.lock:
            if transaction_id in self.transaction_metrics:
                return asdict(self.transaction_metrics[transaction_id])
            return {}
    
    def save_results(self, filename: str = "benchmark_results.json"):
        """Save results to file"""
        results_path = Path(CONFIG["results"]["path"])
        results_path.mkdir(parents=True, exist_ok=True)
        
        filepath = results_path / filename
        
        with self.lock:
            results = {
                "timestamp": datetime.now().isoformat(),
                "summary": self.get_summary(),
                "transaction_details": {
                    tid: asdict(m) 
                    for tid, m in self.transaction_metrics.items()
                }
            }
        
        with open(filepath, 'w') as f:
            json.dump(results, f, indent=2)
        
        self.logger.info(f"Results saved to {filepath}")
        return str(filepath)


# Global metrics collector instance
_global_metrics = None

def get_metrics_collector() -> MetricsCollector:
    """Get global metrics collector instance"""
    global _global_metrics
    if _global_metrics is None:
        _global_metrics = MetricsCollector()
    return _global_metrics


def reset_metrics():
    """Reset all metrics IN-PLACE (preserves all existing MetricsCollector references)"""
    global _global_metrics
    if _global_metrics is not None:
        with _global_metrics.lock:
            _global_metrics.io_log.clear()
            _global_metrics.transaction_metrics.clear()
            _global_metrics.site_metrics.clear()
            _global_metrics.coordinator_metrics.clear()
            _global_metrics.total_log_writes = 0
            _global_metrics.total_force_syncs = 0
            _global_metrics.total_transactions = 0
            _global_metrics.committed_transactions = 0
            _global_metrics.aborted_transactions = 0
    return _global_metrics
