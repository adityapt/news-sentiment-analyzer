"""Base types and interface for news scrapers."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Iterator


@dataclass
class NewsArticle:
    """Normalized article representation from any source."""

    title: str
    description: str | None
    url: str
    source_id: str
    published_at: datetime | None
    raw_content: str | None = None
    tickers: list[str] | None = None  # Optional: extracted stock symbols

    def content_for_sentiment(self) -> str:
        """Text to use for sentiment analysis. Prefers full body (raw_content), else title + description."""
        if self.raw_content and self.raw_content.strip():
            return self.raw_content.strip()
        parts = [self.title]
        if self.description:
            parts.append(self.description)
        return " ".join(parts).strip()


class BaseNewsScraper(ABC):
    """Abstract base for all news scrapers."""

    source_id: str = "base"

    @abstractmethod
    def fetch_articles(
        self,
        query: str | None = None,
        tickers: list[str] | None = None,
        limit: int = 50,
    ) -> Iterator[NewsArticle]:
        """Fetch articles; yield normalized NewsArticle objects."""
        ...
