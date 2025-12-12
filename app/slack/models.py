"""
Data models for Slack events and messages.
"""
from dataclasses import dataclass
from typing import Optional, Any, Dict
from datetime import datetime


@dataclass
class SlackMessage:
    """Represents a Slack message received from events API"""
    user: str
    text: str
    channel: str
    ts: str
    thread_ts: Optional[str] = None
    received_at: Optional[datetime] = None
    raw_event: Optional[Dict[str, Any]] = None

    def to_dict(self) -> dict:
        """Convert message to dictionary for JSON response"""
        return {
            "user": self.user,
            "text": self.text,
            "channel": self.channel,
            "ts": self.ts,
            "thread_ts": self.thread_ts,
            "received_at": self.received_at.isoformat() if self.received_at else None,
        }


@dataclass
class SlackEvent:
    """Represents a Slack event envelope"""
    type: str
    event: Dict[str, Any]
    envelope_id: Optional[str] = None
    ack_deadline_ms: Optional[int] = None
