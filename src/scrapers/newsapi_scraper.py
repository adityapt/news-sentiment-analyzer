"""NewsAPI.org scraper using direct HTTP (no newsapi-python package required)."""
from __future__ import annotations

from datetime import datetime
from typing import Iterator, Optional

import requests

from src.scrapers.base import NewsArticle, BaseNewsScraper

NEWSAPI_BASE = "https://newsapi.org/v2"
TIMEOUT = 15


class NewsAPIScraper(BaseNewsScraper):
    source_id = "newsapi"

    def __init__(self, api_key: Optional[str] = None):
        if api_key is not None:
            self._api_key = api_key.strip()
        else:
            try:
                from config.settings import get_settings
                self._api_key = (get_settings().news_api_key or "").strip()
            except Exception:
                self._api_key = ""
        if not self._api_key:
            raise ValueError("NewsAPI api_key is required. Set NEWS_API_KEY in .env or pass api_key=.")

    def fetch_articles(
        self,
        query: str | None = None,
        tickers: list[str] | None = None,
        limit: int = 50,
    ) -> Iterator[NewsArticle]:
        q = query or "stock market OR earnings OR economy"
        if tickers:
            q = f"({q}) AND ({' OR '.join(tickers)})"
        params = {
            "apiKey": self._api_key,
            "q": q,
            "language": "en",
            "pageSize": min(limit, 100),
        }
        # Use /everything for search queries (free tier supports it); /top-headlines for general
        use_everything = bool(query and query.strip())
        url = f"{NEWSAPI_BASE}/everything" if use_everything else f"{NEWSAPI_BASE}/top-headlines"
        try:
            resp = requests.get(url, params=params, timeout=TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as e:
            raise RuntimeError(f"NewsAPI request failed: {e}") from e
        except ValueError as e:
            raise RuntimeError(f"NewsAPI invalid response: {e}") from e

        if data.get("status") != "ok":
            raise RuntimeError(f"NewsAPI error: {data.get('message', 'unknown')}")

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
