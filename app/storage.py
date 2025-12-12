"""
In-memory message storage with size-limited queue.
"""
import logging
from typing import List
from collections import deque
from threading import Lock
from .slack.models import SlackMessage

logger = logging.getLogger(__name__)


class MessageStorage:
    """
    Thread-safe in-memory storage for Slack messages.
    Maintains a fixed-size FIFO queue of recent messages.
    """

    def __init__(self, max_size: int = 200):
        """
        Initialize storage with maximum size
        
        Args:
            max_size: Maximum number of messages to store
        """
        self.max_size = max_size
        self.messages: deque = deque(maxlen=max_size)
        self.lock = Lock()

    def add_message(self, message: SlackMessage) -> None:
        """
        Add a message to storage
        
        Args:
            message: SlackMessage instance to store
        """
        with self.lock:
            self.messages.append(message)
            logger.debug(f"Added message. Total stored: {len(self.messages)}")

    def get_messages(self, limit: int = 50) -> List[dict]:
        """
        Get recent messages from storage
        
        Args:
            limit: Maximum number of messages to return
            
        Returns:
            List of message dictionaries in reverse chronological order
        """
        with self.lock:
            # Convert to list and reverse to get newest first
            messages_list = list(self.messages)[::-1][:limit]
            return [msg.to_dict() for msg in messages_list]

    def get_all_messages(self) -> List[dict]:
        """
        Get all stored messages
        
        Returns:
            List of all message dictionaries in reverse chronological order
        """
        with self.lock:
            messages_list = list(self.messages)[::-1]
            return [msg.to_dict() for msg in messages_list]

    def clear_messages(self) -> None:
        """Clear all stored messages"""
        with self.lock:
            self.messages.clear()
            logger.info("Message storage cleared")

    def get_count(self) -> int:
        """
        Get current number of stored messages
        
        Returns:
            Number of messages in storage
        """
        with self.lock:
            return len(self.messages)

    def get_status(self) -> dict:
        """
        Get storage status information
        
        Returns:
            Dictionary with storage statistics
        """
        with self.lock:
            return {
                "current_count": len(self.messages),
                "max_size": self.max_size,
                "usage_percent": (len(self.messages) / self.max_size * 100) if self.max_size > 0 else 0,
            }
