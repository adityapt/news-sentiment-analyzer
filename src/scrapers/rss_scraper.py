"""RSS feed scraper using Feedparser for financial news sources."""
from datetime import datetime
from typing import Iterator
import feedparser

from src.scrapers.base import NewsArticle, BaseNewsScraper


# Common financial news RSS feeds
DEFAULT_FEEDS = [
    "https://feeds.bloomberg.com/markets/news.rss",
    "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "https://feeds.content.dowjones.io/public/rss/mw_topstories",
    "https://www.reutersagency.com/feed/?taxonomy=best-topics&post_type=best",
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

    def __init__(self, feed_urls: list[str] | None = None):
        self.feed_urls = feed_urls or DEFAULT_FEEDS

    def fetch_articles(
        self,
        query: str | None = None,
        tickers: list[str] | None = None,
        limit: int = 50,
    ) -> Iterator[NewsArticle]:
        seen_urls: set[str] = set()
        count = 0
        for url in self.feed_urls:
            if count >= limit:
                break
            try:
                feed = feedparser.parse(url)
            except Exception as e:
                raise RuntimeError(f"RSS fetch failed for {url}: {e}") from e
            for entry in feed.get("entries", []):
                if count >= limit:
                    break
                link = entry.get("link") or ""
                if not link or link in seen_urls:
                    continue
                seen_urls.add(link)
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
