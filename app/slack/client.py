"""
Slack Socket Mode client for real-time message event processing.
"""
import logging
import asyncio
from typing import Optional
from slack_sdk.socket_mode import SocketModeClient
from slack_sdk.socket_mode.response import SocketModeResponse
from slack_sdk.web import WebClient

logger = logging.getLogger(__name__)


class SlackSocketModeClient:
    """
    Wrapper around Slack SDK's SocketModeClient for receiving events.
    Handles connection, event processing, and automatic acknowledgment.
    """

    def __init__(self, app_token: str, bot_token: str, event_handler):
        """
        Initialize Socket Mode client
        
        Args:
            app_token: Slack App-Level Token (xapp-*)
            bot_token: Slack Bot Token (xoxb-*)
            event_handler: EventHandler instance to process events
        """
        self.app_token = app_token
        self.bot_token = bot_token
        self.event_handler = event_handler
        
        # Initialize Slack clients
        self.socket_mode_client = SocketModeClient(
            app_token=app_token,
            trace_enabled=False,
        )
        self.web_client = WebClient(token=bot_token)
        
        # Connect event handlers
        self._setup_event_handlers()
        
        self.is_connected = False
        self.is_running = False

    def _setup_event_handlers(self):
        """Setup Socket Mode event handlers"""
        def handle_socket_mode_request(client: SocketModeClient, req):
            """Handle all incoming Socket Mode requests"""
            try:
                if req.type == "events_api":
                    self.event_handler.handle_event(req.payload)
                
                # Acknowledge the request to Slack
                response = SocketModeResponse(envelope_id=req.envelope_id)
                client.send_socket_mode_response(response)
                
            except Exception as e:
                logger.error(f"Error processing Socket Mode request: {e}")
                try:
                    response = SocketModeResponse(envelope_id=req.envelope_id)
                    client.send_socket_mode_response(response)
                except:
                    pass
        
        # Register the event handler for all Socket Mode requests
        self.socket_mode_client.socket_mode_request_listeners.append(handle_socket_mode_request)

    async def connect(self):
        """
        Establish connection to Slack Socket Mode.
        This is an async wrapper around the blocking socket client.
        """
        try:
            self.socket_mode_client.connect()
            self.is_connected = True
            
            # Keep the connection alive
            self.is_running = True
            while self.is_running:
                await asyncio.sleep(1)
                
        except Exception as e:
            logger.error(f"Socket Mode connection error: {e}")
            self.is_connected = False
            raise

    def disconnect(self):
        """Close the Socket Mode connection"""
        try:
            self.is_running = False
            self.socket_mode_client.close()
            self.is_connected = False
        except Exception as e:
            logger.error(f"Error disconnecting: {e}")

    def get_status(self) -> dict:
        """
        Get current connection status
        
        Returns:
            Dictionary with status information
        """
        return {
            "connected": self.is_connected,
            "running": self.is_running,
        }
