"""
Event handler for processing incoming Slack events.
"""
import logging
from typing import Optional
from datetime import datetime
from .models import SlackMessage

logger = logging.getLogger(__name__)


class EventHandler:
    """Handles incoming Slack events and parses message events"""

    def __init__(self, storage):
        """
        Initialize handler with reference to message storage
        
        Args:
            storage: Message storage instance to persist messages
        """
        self.storage = storage

    def handle_event(self, event_data: dict) -> Optional[SlackMessage]:
        """
        Process incoming Slack event payload
        
        Args:
            event_data: Raw event payload from Slack
            
        Returns:
            SlackMessage if successfully parsed, None otherwise
        """
        try:
            # Handle event_callback envelope (Socket Mode sends "event_callback", not "events_api")
            payload_type = event_data.get("type")
            if payload_type not in ("event_callback", "events_api"):
                return None

            event = event_data.get("event", {})
            
            # Only handle message events
            if event.get("type") != "message":
                return None

            # Skip bot messages and message_changed/message_deleted subtypes
            if event.get("subtype") in ("bot_message", "message_changed", "message_deleted"):
                return None

            # Extract message data
            user = event.get("user")
            text = event.get("text", "")
            channel = event.get("channel")
            ts = event.get("ts")

            # Validate required fields
            if not all([user, text, channel, ts]):
                return None

            # Create SlackMessage instance
            slack_message = SlackMessage(
                user=user,
                text=text,
                channel=channel,
                ts=ts,
                thread_ts=event.get("thread_ts"),
                received_at=datetime.utcnow(),
                raw_event=event,
            )

            # Store the message
            self.storage.add_message(slack_message)
            return slack_message

        except Exception as e:
            logger.error(f"Error handling event: {e}")
            return None
