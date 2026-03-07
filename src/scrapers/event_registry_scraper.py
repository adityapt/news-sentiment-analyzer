"""Event Registry (newsapi.ai) scraper. See https://newsapi.ai/documentation."""
from __future__ import annotations

from datetime import datetime
from typing import Iterator, Optional

import requests

from src.scrapers.base import NewsArticle, BaseNewsScraper

EVENT_REGISTRY_BASE = "https://eventregistry.org/api/v1"
TIMEOUT = 30


class EventRegistryScraper(BaseNewsScraper):
    """Fetch articles via Event Registry / newsapi.ai. Requires EVENT_REGISTRY_API_KEY."""

    source_id = "event_registry"

    def __init__(self, api_key: Optional[str] = None):
        if api_key is not None:
            self._api_key = api_key.strip()
        else:
            try:
                from config.settings import get_settings
                self._api_key = (get_settings().event_registry_api_key or "").strip()
            except Exception:
                self._api_key = ""
        if not self._api_key:
            raise ValueError(
                "Event Registry api_key required. Set EVENT_REGISTRY_API_KEY in .env (get key at https://newsapi.ai)"
            )

    def fetch_articles(
        self,
        query: str | None = None,
        tickers: list[str] | None = None,
        limit: int = 100,
    ) -> Iterator[NewsArticle]:
        keyword = query or "stock market"
        if tickers:
            keyword = f"{keyword} {' '.join(tickers)}"
        url = f"{EVENT_REGISTRY_BASE}/article/getArticles"
        page_size = 100
        fetched = 0
        page = 1
        while fetched < limit:
            count_this_page = min(page_size, limit - fetched)
            params = {
                "apiKey": self._api_key,
                "resultType": "articles",
                "keyword": keyword,
                "articlesCount": count_this_page,
                "articlesPage": page,
                "lang": "eng",
                "includeArticleBody": True,
            }
            try:
                resp = requests.get(url, params=params, timeout=TIMEOUT)
                resp.raise_for_status()
                data = resp.json()
            except requests.RequestException as e:
                raise RuntimeError(f"Event Registry request failed: {e}") from e

            articles_data = data.get("articles", {}).get("results") or []
            if not articles_data:
                break
            for item in articles_data:
                if fetched >= limit:
                    break
                title = item.get("title") or ""
                if not title:
                    continue
                body = item.get("body") or ""
                url_str = item.get("url") or ""
                pub = item.get("date") or item.get("dateTime")
                published_at = None
                if pub:
                    try:
                        if isinstance(pub, str) and "T" in pub:
                            published_at = datetime.fromisoformat(pub.replace("Z", "+00:00"))
                        elif isinstance(pub, str):
                            published_at = datetime.strptime(pub[:10], "%Y-%m-%d")
                    except (TypeError, ValueError):
                        pass
                yield NewsArticle(
                    title=title,
                    description=body[:2000] if body else None,
                    url=url_str,
                    source_id=self.source_id,
                    published_at=published_at,
                    raw_content=body or None,
                    tickers=tickers,
                )
                fetched += 1
            if len(articles_data) < page_size:
                break
            page += 1
