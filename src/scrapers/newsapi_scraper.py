"""NewsAPI.org scraper for financial news."""
from datetime import datetime
from typing import Iterator

from newsapi import NewsAPIClient

from src.scrapers.base import NewsArticle, BaseNewsScraper


class NewsAPIScraper(BaseNewsScraper):
    source_id = "newsapi"

    def __init__(self, api_key: str):
        self._client = NewsAPIClient(api_key=api_key)

    def fetch_articles(
        self,
        query: str | None = None,
        tickers: list[str] | None = None,
        limit: int = 50,
    ) -> Iterator[NewsArticle]:
        q = query or "stock market OR earnings OR economy"
        if tickers:
            q = f"({q}) AND ({' OR '.join(tickers)})"
        try:
            data = self._client.get_top_headlines(
                q=q,
                language="en",
                page_size=min(limit, 100),
            )
        except Exception as e:
            raise RuntimeError(f"NewsAPI request failed: {e}") from e

        for item in (data.get("articles") or [])[:limit]:
            if not item.get("title"):
                continue
            pub = item.get("publishedAt")
            try:
                published_at = datetime.fromisoformat(pub.replace("Z", "+00:00")) if pub else None
            except (TypeError, ValueError):
                published_at = None
            yield NewsArticle(
                title=item.get("title") or "",
                description=item.get("description"),
                url=item.get("url") or "",
                source_id=self.source_id,
                published_at=published_at,
                raw_content=item.get("content"),
                tickers=tickers,
            )
