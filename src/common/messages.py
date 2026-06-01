"""
Messages module - Message types for 2PC Protocol
"""

from enum import Enum
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
import json


class MessageType(Enum):
    # Coordinator → Participant
    PREPARE = "PREPARE"
    COMMIT = "COMMIT"
    ABORT = "ABORT"
    
    # Participant → Coordinator
    VOTE_COMMIT = "VOTE_COMMIT"
    VOTE_ABORT = "VOTE_ABORT"
    ACKNOWLEDGMENT = "ACK"
    
    # Status messages
    READY = "READY"
    NOT_READY = "NOT_READY"


@dataclass
class TwoPhaseCommitMessage:
    """2PC Protocol Message"""
    message_type: MessageType
    transaction_id: str
    payload: Optional[Dict[str, Any]] = None
    
    def to_json(self) -> str:
        return json.dumps({
            "message_type": self.message_type.value,
            "transaction_id": self.transaction_id,
            "payload": self.payload
        })
    
    @classmethod
    def from_json(cls, json_str: str) -> 'TwoPhaseCommitMessage':
        data = json.loads(json_str)
        return cls(
            message_type=MessageType(data["message_type"]),
            transaction_id=data["transaction_id"],
            payload=data.get("payload")
        )


@dataclass
class Transaction:
    """Transaction context"""
    transaction_id: str
    operations: List[Dict[str, Any]]
    status: str = "initialized"
    votes: Dict[str, bool] = None  # site_id -> vote
    
    def __post_init__(self):
        if self.votes is None:
            self.votes = {}
    
    def add_vote(self, site_id: int, vote: bool):
        self.votes[site_id] = vote
    
    def all_voted_yes(self) -> bool:
        return all(self.votes.values()) if self.votes else False
    
    def any_voted_no(self) -> bool:
        return not self.all_voted_yes() and len(self.votes) > 0


@dataclass
class TransactionContext:
    """Transaction context stored by coordinator"""
    transaction_id: str
    participants: List[int]
    status: str
    coordinator_log_written: bool = False
    abort_log_written: bool = False  # Basic 2PC comparison
    created_at: float = 0
    decided_at: Optional[float] = None
