"""
Configuration module for Slack FastAPI application.
Loads environment variables using Pydantic.
"""
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from .env file"""
    SLACK_APP_TOKEN: Optional[str] = None
    SLACK_BOT_TOKEN: Optional[str] = None
    MAX_MESSAGES_STORED: int = 200
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
