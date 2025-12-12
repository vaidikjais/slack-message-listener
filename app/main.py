"""
FastAPI application with Slack Socket Mode integration.
Receives real-time Slack messages and exposes REST API endpoints.
"""
import logging
import asyncio
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from app.config import settings
from app.storage import MessageStorage
from app.slack import EventHandler, SlackSocketModeClient
from app.routes import configure_routes

# Configure logging
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan context manager for startup and shutdown.
    Handles Slack Socket Mode client initialization and cleanup.
    """
    try:
        storage = MessageStorage(max_size=settings.MAX_MESSAGES_STORED)
        event_handler = EventHandler(storage=storage)
        slack_client = SlackSocketModeClient(
            app_token=settings.SLACK_APP_TOKEN,
            bot_token=settings.SLACK_BOT_TOKEN,
            event_handler=event_handler,
        )
        loop = asyncio.get_event_loop()
        socket_mode_task = loop.create_task(slack_client.connect())
        
        # Store in app.state for access by routes
        app.state.storage = storage
        app.state.slack_client = slack_client
        app.state.socket_mode_task = socket_mode_task
        
        # Configure routes after dependencies are ready
        router = configure_routes(storage, slack_client)
        app.include_router(router)
        
        yield
        
    except Exception as e:
        logger.error(f"Startup error: {e}")
        raise
    
    finally:
        try:
            if hasattr(app.state, 'slack_client') and app.state.slack_client:
                app.state.slack_client.disconnect()
            if hasattr(app.state, 'socket_mode_task') and app.state.socket_mode_task:
                app.state.socket_mode_task.cancel()
        except Exception as e:
            logger.error(f"Shutdown error: {e}")


# Create FastAPI application
app = FastAPI(
    title="Slack Message Receiver",
    description="Real-time Slack message receiver using Socket Mode",
    version="1.0.0",
    lifespan=lifespan,
)

