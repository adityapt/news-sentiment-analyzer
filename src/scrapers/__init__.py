"""News scrapers: NewsAPI, RSS, Event Registry (newsapi.ai), fetcher, rate limit, dedup."""
from src.scrapers.base import NewsArticle, BaseNewsScraper
from src.scrapers.newsapi_scraper import NewsAPIScraper
from src.scrapers.event_registry_scraper import EventRegistryScraper
from src.scrapers.rss_scraper import RSSScraper
from src.scrapers.rate_limiter import RateLimiter
from src.scrapers.dedup import normalize_url, canonical_url_set, is_duplicate_url
from src.scrapers.fetcher import fetch_full_content, enrich_article_with_body

__all__ = [
    "NewsArticle",
    "BaseNewsScraper",
    "NewsAPIScraper",
    "EventRegistryScraper",
    "RSSScraper",
    "RateLimiter",
    "normalize_url",
    "canonical_url_set",
    "is_duplicate_url",
    "fetch_full_content",
    "enrich_article_with_body",
]
