#!/usr/bin/env python3
"""Quick test that RSS and NewsAPI calls work. Run from project root."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

def test_rss():
    print("Testing RSS (first 2 feeds, max 3 articles)...", flush=True)
    from src.scrapers import RSSScraper
    feeds = [
        "https://feeds.npr.org/1006/rss.xml",
        "https://techcrunch.com/feed/",
    ]
    rss = RSSScraper(feed_urls=feeds, max_per_feed=3)
    articles = list(rss.fetch_articles(limit=6))
    print(f"  RSS OK: got {len(articles)} articles", flush=True)
    for a in articles[:2]:
        print(f"    - {a.title[:55]}...", flush=True)
    return len(articles)

def test_newsapi():
    try:
        from config.settings import get_settings
        key = (get_settings().news_api_key or "").strip()
    except Exception:
        key = ""
    if not key:
        print("  NewsAPI: skip (set NEWS_API_KEY in .env to test)", flush=True)
        return 0
    print("Testing NewsAPI (q=Zillow, limit=3)...", flush=True)
    from src.scrapers import NewsAPIScraper
    api = NewsAPIScraper(api_key=key)
    articles = list(api.fetch_articles(query="Zillow", limit=3))
    print(f"  NewsAPI OK: got {len(articles)} articles", flush=True)
    for a in articles[:2]:
        print(f"    - {a.title[:55]}...", flush=True)
    return len(articles)

if __name__ == "__main__":
    print("", flush=True)
    r = test_rss()
    print("", flush=True)
    n = test_newsapi()
    print("", flush=True)
    print(f"Done. RSS={r} articles, NewsAPI={n} articles.", flush=True)
    sys.exit(0 if r > 0 else 1)
