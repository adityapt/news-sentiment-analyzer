"""News scrapers: NewsAPI, RSS (Feedparser), and base interface."""
from src.scrapers.base import NewsArticle, BaseNewsScraper
from src.scrapers.newsapi_scraper import NewsAPIScraper
from src.scrapers.rss_scraper import RSSScraper

__all__ = [
    "NewsArticle",
    "BaseNewsScraper",
    "NewsAPIScraper",
    "RSSScraper",
]
