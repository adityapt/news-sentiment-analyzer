"""RSS feed scraper using Feedparser for financial news sources."""
from __future__ import annotations

from datetime import datetime
from typing import Iterator
import feedparser

from src.scrapers.base import NewsArticle, BaseNewsScraper
from src.scrapers.dedup import is_duplicate_url, normalize_url

# Timeout per feed (seconds) so one slow feed doesn't hang the run
FEED_FETCH_TIMEOUT = 15

# Headers that look like a real browser to reduce 403s (many sites block scripts/bots)
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/rss+xml, application/xml, text/xml, application/atom+xml, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
}

# Feeds that typically allow programmatic access (avoid 403). Many publishers block bots.
DEFAULT_FEEDS = [
    # Often allow fetches
    "https://feeds.npr.org/1006/rss.xml",
    "https://feeds.npr.org/1003/rss.xml",
    "https://feeds.npr.org/1001/rss.xml",
    "https://techcrunch.com/feed/",
    "https://venturebeat.com/feed/",
    "https://www.theverge.com/rss/index.xml",
    "https://feeds.feedburner.com/arstechnica/index",
    "https://finance.yahoo.com/news/rss",
    "https://feeds.bloomberg.com/markets/news.rss",
    "https://feeds.bloomberg.com/wealth/news.rss",
    "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "https://www.cnbc.com/id/20910258/device/rss/rss.html",
    "https://www.cnbc.com/id/10001147/device/rss/rss.html",
    "https://feeds.content.dowjones.io/public/rss/mw_topstories",
    "https://www.benzinga.com/feed",
    "https://www.investing.com/rss/news.rss",
    "https://www.nasdaq.com/feed/rssoutbound?category=Stocks",
    "https://www.bbc.com/news/business/rss.xml",
    "https://www.bbc.com/news/world/rss.xml",
    "https://www.pbs.org/newshour/feeds/rss/headlines",
    "https://apnews.com/apf-topnews",
    "https://www.cbsnews.com/latest/rss/main",
    "https://www.huffpost.com/section/business/feed",
    "https://seekingalpha.com/feed.xml",
]


def _parse_date(entry: dict) -> datetime | None:
    for key in ("published_parsed", "updated_parsed"):
        parsed = entry.get(key)
        if parsed:
            try:
                from time import mktime
                return datetime.fromtimestamp(mktime(parsed))
            except (TypeError, OSError):
                pass
    return None


class RSSScraper(BaseNewsScraper):
    source_id = "rss"

    def __init__(
        self,
        feed_urls: list[str] | None = None,
        max_per_feed: int | None = 10,
    ):
        self.feed_urls = feed_urls or DEFAULT_FEEDS
        # Cap articles per feed so the mix is balanced across all sources
        self.max_per_feed = max_per_feed if max_per_feed is not None else 999_999

    def fetch_articles(
        self,
        query: str | None = None,
        tickers: list[str] | None = None,
        limit: int = 50,
    ) -> Iterator[NewsArticle]:
        seen_urls: set[str] = set()
        count = 0
        for feed_idx, url in enumerate(self.feed_urls):
            if count >= limit:
                break
            feed = None
            try:
                import requests
                resp = requests.get(
                    url,
                    timeout=FEED_FETCH_TIMEOUT,
                    headers=REQUEST_HEADERS,
                    allow_redirects=True,
                )
                resp.raise_for_status()
                feed = feedparser.parse(resp.content)
            except Exception as e:
                import logging
                logging.getLogger(__name__).warning("RSS fetch failed for %s: %s", url[:60], e)
                continue
            per_feed = 0
            for entry in feed.get("entries", []):
                if count >= limit or per_feed >= self.max_per_feed:
                    break
                link = entry.get("link") or ""
                if not link or is_duplicate_url(link, seen_urls):
                    continue
                seen_urls.add(normalize_url(link))
                title = entry.get("title") or ""
                if not title:
                    continue
                summary = entry.get("summary") or entry.get("description") or ""
                if hasattr(summary, "value"):
                    summary = summary.value
                summary = str(summary) if summary else ""
                yield NewsArticle(
                    title=title,
                    description=summary[:2000] if summary else None,
                    url=link,
                    source_id=self.source_id,
                    published_at=_parse_date(entry),
                    raw_content=None,
                    tickers=tickers,
                )
                count += 1
                per_feed += 1
