"""Fetch full article HTML and extract main content with trafilatura; rate-limited and retried."""
import logging
from typing import Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.scrapers.base import NewsArticle
from src.scrapers.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)

try:
    import trafilatura
    TRAFILATURA_AVAILABLE = True
except ImportError:
    TRAFILATURA_AVAILABLE = False


def _default_headers() -> dict:
    return {
        "User-Agent": "Mozilla/5.0 (compatible; NewsSentimentAnalyzer/1.0; +https://github.com/adityapt/news-sentiment-analyzer)",
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-US,en;q=0.9",
    }


def _session_with_retries(
    retries: int = 3,
    backoff: float = 0.5,
    timeout: int = 15,
) -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=retries,
        backoff_factor=backoff,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=["GET", "HEAD"],
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.mount("http://", HTTPAdapter(max_retries=retry))
    session.headers.update(_default_headers())
    return session


def fetch_full_content(
    article: NewsArticle,
    session: Optional[requests.Session] = None,
    rate_limiter: Optional[RateLimiter] = None,
    timeout: int = 15,
) -> Optional[str]:
    """
    Fetch URL and return main article text (trafilatura) or None on failure.
    Uses rate limiter and optional custom session.
    """
    url = article.url
    if not url or not url.startswith(("http://", "https://")):
        return None

    limiter = rate_limiter or RateLimiter(requests_per_second=0.5)
    limiter.wait_before(url)

    sess = session or _session_with_retries(timeout=timeout)
    try:
        resp = sess.get(url, timeout=timeout)
        resp.raise_for_status()
        html = resp.text
    except Exception as e:
        logger.warning("fetch failed %s: %s", url[:80], e)
        if rate_limiter:
            rate_limiter.record_error(url)
        return None

    if not TRAFILATURA_AVAILABLE:
        return None
    try:
        text = trafilatura.extract(html, include_comments=False, include_tables=False)
        return (text or "").strip() or None
    except Exception as e:
        logger.warning("trafilatura extract failed %s: %s", url[:80], e)
        return None


def enrich_article_with_body(
    article: NewsArticle,
    session: Optional[requests.Session] = None,
    rate_limiter: Optional[RateLimiter] = None,
) -> NewsArticle:
    """
    Fetch full page and set raw_content to extracted body if we have trafilatura.
    Returns a new NewsArticle with raw_content set (or same if fetch failed).
    """
    if article.raw_content and len(article.raw_content) > 200:
        return article
    body = fetch_full_content(article, session=session, rate_limiter=rate_limiter)
    if body:
        return NewsArticle(
            title=article.title,
            description=article.description,
            url=article.url,
            source_id=article.source_id,
            published_at=article.published_at,
            raw_content=body,
            tickers=article.tickers,
        )
    return article
