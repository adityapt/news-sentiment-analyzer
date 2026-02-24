#!/usr/bin/env python3
"""
Run news aggregation + ticker extraction for Zillow (ZG).
Uses RSS (and NewsAPI if NEWS_API_KEY is set); filters for Zillow-related articles.
"""
import os
import sys
from datetime import datetime

# Project root
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.scrapers import RSSScraper, normalize_url
from src.scrapers.dedup import is_duplicate_url
from src.algorithms import extract_tickers

from src.scrapers import NewsAPIScraper
HAS_NEWSAPI = NewsAPIScraper is not None

QUERY = "Zillow"
TICKERS = ["ZG", "Z"]  # Zillow Group tickers
KEYWORDS = ["zillow", "zg "]


def main():
    seen = set()
    articles = []

    # 1) RSS: fetch financial + real estate feeds, keep articles that mention Zillow
    real_estate_feeds = [
        "https://www.housingwire.com/feed/",
        "https://www.inman.com/feed/",
    ]
    print("Fetching from RSS feeds (financial + real estate)...")
    rss = RSSScraper()
    for a in rss.fetch_articles(limit=80):
        if is_duplicate_url(a.url, seen):
            continue
        seen.add(normalize_url(a.url))
        text = (a.title + " " + (a.description or "")).lower()
        if any(k in text for k in KEYWORDS) or "zillow" in text:
            articles.append(a)
    # Also try real-estate-only feeds for Zillow
    rss_re = RSSScraper(feed_urls=real_estate_feeds)
    for a in rss_re.fetch_articles(limit=40):
        if is_duplicate_url(a.url, seen):
            continue
        seen.add(normalize_url(a.url))
        text = (a.title + " " + (a.description or "")).lower()
        if any(k in text for k in KEYWORDS) or "zillow" in text:
            articles.append(a)

    # 2) NewsAPI (if key set and package available): search "Zillow"
    api_key = os.environ.get("NEWS_API_KEY", "").strip()
    if api_key and HAS_NEWSAPI:
        print("Fetching from NewsAPI (Zillow)...")
        try:
            newsapi = NewsAPIScraper(api_key)
            for a in newsapi.fetch_articles(query="Zillow", limit=20):
                if is_duplicate_url(a.url, seen):
                    continue
                seen.add(normalize_url(a.url))
                articles.append(a)
        except Exception as e:
            print("NewsAPI skip:", e)
    else:
        if not api_key:
            print("(Set NEWS_API_KEY in .env for NewsAPI results.)")

    # 3) Dedup by URL and sort by date
    by_url = {normalize_url(a.url): a for a in articles}
    articles = list(by_url.values())
    articles.sort(key=lambda a: a.published_at or datetime.min.replace(tzinfo=None), reverse=True)

    print()
    print("=" * 60)
    print(f"Zillow (ZG) – News analysis run at {datetime.utcnow().isoformat()}Z")
    print("=" * 60)
    print(f"Articles found: {len(articles)}")
    print()

    for i, a in enumerate(articles[:25], 1):
        pub = (a.published_at.strftime("%Y-%m-%d %H:%M") if a.published_at else "no date")
        tickers = extract_tickers(a.title + " " + (a.description or ""))
        print(f"{i}. [{pub}] {a.title[:70]}{'...' if len(a.title) > 70 else ''}")
        print(f"   Source: {a.source_id} | URL: {a.url[:60]}...")
        print(f"   Extracted tickers: {tickers or '—'}")
        print()

    if not articles:
        print("No Zillow-related articles in this run. Try again later or add NEWS_API_KEY for more coverage.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
