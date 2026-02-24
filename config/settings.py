"""Application settings loaded from environment."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # News API
    news_api_key: str = ""

    # Database
    database_url: str = "sqlite:///./news_sentiment.db"

    # Optional
    redis_url: str = "redis://localhost:6379/0"
    debug: bool = False
    log_level: str = "INFO"


def get_settings() -> Settings:
    return Settings()
