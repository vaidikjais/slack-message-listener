"""
FastAPI routes for message retrieval and health checks.
"""
from typing import List, Optional
from fastapi import APIRouter, Query
from pydantic import BaseModel

router = APIRouter()


class MessageResponse(BaseModel):
    """Schema for message response"""
    user: str
    text: str
    channel: str
    ts: str
    thread_ts: Optional[str] = None
    received_at: Optional[str] = None

    class Config:
        schema_extra = {
            "example": {
                "user": "U123456789",
                "text": "Hello from Slack!",
                "channel": "C123456789",
                "ts": "1701234567.001200",
                "thread_ts": None,
                "received_at": "2025-12-11T10:30:45.123456",
            }
        }


class HealthResponse(BaseModel):
    """Schema for health check response"""
    status: str
    connected: Optional[bool] = None
    storage: Optional[dict] = None


def configure_routes(storage, slack_client):
    """
    Configure API routes with dependencies
    
    Args:
        storage: MessageStorage instance
        slack_client: SlackSocketModeClient instance
    """

    @router.get("/health", response_model=HealthResponse)
    async def health_check() -> dict:
        """
        Health check endpoint
        
        Returns:
            Status and connection information
        """
        slack_status = (
            slack_client.get_status() if slack_client is not None else {"connected": False}
        )
        storage_status = storage.get_status()
        
        return {
            "status": "ok",
            "connected": slack_status.get("connected", False),
            "storage": storage_status,
        }

    @router.get("/messages", response_model=List[MessageResponse])
    async def get_messages(
        limit: int = Query(50, ge=1, le=200, description="Number of messages to return")
    ) -> List[dict]:
        """
        Retrieve recent Slack messages
        
        Args:
            limit: Number of recent messages to return (max 200)
            
        Returns:
            List of messages in reverse chronological order (newest first)
            
        Example:
            GET /messages?limit=20
        """
        messages = storage.get_messages(limit=limit)
        return messages

    @router.get("/messages/all", response_model=List[MessageResponse])
    async def get_all_messages() -> List[dict]:
        """
        Retrieve all stored Slack messages
        
        Returns:
            All messages in reverse chronological order (newest first)
        """
        messages = storage.get_all_messages()
        return messages

    @router.get("/messages/channel/{channel_id}", response_model=List[MessageResponse])
    async def get_messages_by_channel(
        channel_id: str,
        limit: int = Query(50, ge=1, le=200),
    ) -> List[dict]:
        """
        Retrieve messages from a specific channel
        
        Args:
            channel_id: Slack channel ID
            limit: Number of messages to return
            
        Returns:
            Messages from the specified channel in reverse chronological order
        """
        all_messages = storage.get_all_messages()
        filtered = [msg for msg in all_messages if msg["channel"] == channel_id]
        return filtered[:limit]

    @router.get("/storage/status")
    async def storage_status() -> dict:
        """
        Get detailed storage status
        
        Returns:
            Storage statistics and metrics
        """
        return storage.get_status()

    @router.get("/slack/status")
    async def slack_connection_status() -> dict:
        """
        Get Slack Socket Mode connection status
        
        Returns:
            Connection status details
        """
        if slack_client is None:
            return {"connected": False, "error": "Slack not configured"}
        return slack_client.get_status()

    return router
