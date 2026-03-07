"""Application settings loaded from environment and .env. All keys configurable."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # News APIs (use either or both)
    # newsapi.org - set NEWS_API_KEY
    news_api_key: str = ""
    # newsapi.ai / Event Registry - set EVENT_REGISTRY_API_KEY (https://newsapi.ai)
    event_registry_api_key: str = ""

    # Database
    database_url: str = "sqlite:///./news_sentiment.db"

    # Pull limits (env: PULL_LIMIT, MAX_PER_FEED, COMPANY_NEWS_LIMIT)
    pull_limit: int = 300
    max_per_feed: int = 10
    # Max articles per company/ticker pull (Event Registry, NewsAPI)
    company_news_limit: int = 200
    # Sentiment model: "finbert" (financial, better for stocks) or "vader"
    sentiment_model: str = "finbert"

    # Optional
    redis_url: str = "redis://localhost:6379/0"
    debug: bool = False
    log_level: str = "INFO"


def get_settings() -> Settings:
    return Settings()
