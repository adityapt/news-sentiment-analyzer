#!/usr/bin/env python3
"""
Pull Zillow (ZG) news only, save to DB, run sentiment, and print analysis.
"""
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

def _log(msg):
    print(msg, flush=True)

from config.settings import get_settings
from src.scrapers import RSSScraper, NewsAPIScraper, EventRegistryScraper, normalize_url
from src.scrapers.dedup import is_duplicate_url
from src.db import init_db, get_db
from src.db.models import Article
from src.nlp.sentiment import score_sentiment

ZILLOW_TICKERS_JSON = '["ZG"]'
KEYWORDS = ("zillow", " zg ", "zillow's", "zillow group")


def _is_zillow_article(title, description):
    text = ((title or "") + " " + (description or "")).lower()
    return any(k in text for k in KEYWORDS)


def _run_zillow_sentiment(session, zillow_rows):
    pos = neg = neu = 0
    scores = []
    for row in zillow_rows:
        text = (row.raw_content or "") or f"{row.title or ''} {row.description or ''}"
        res = score_sentiment(text)
        if res is None:
            res = type("R", (), {"label": "neutral", "score": 0.0})()
        if res.label == "positive":
            pos += 1
        elif res.label == "negative":
            neg += 1
        else:
            neu += 1
        scores.append(res.score)
        row.sentiment_label = res.label
        row.sentiment_score = round(res.score, 4)
    n = len(zillow_rows)
    avg = sum(scores) / n if n else 0
    _log("")
    _log("=" * 55)
    _log("ZILLOW (ZG) SENTIMENT ANALYSIS")
    _log("=" * 55)
    _log(f"  Articles analyzed: {n}")
    _log(f"  Positive: {pos}")
    _log(f"  Negative: {neg}")
    _log(f"  Neutral:  {neu}")
    _log(f"  Average compound score: {avg:.3f} (-1 to 1)")
    _log("")
    _log("Sample Zillow headlines by sentiment:")
    for label in ("negative", "neutral", "positive"):
        subset = [r for r in zillow_rows if r.sentiment_label == label][:3]
        _log(f"  [{label.upper()}]")
        for r in subset:
            _log(f"    {(r.title or '')[:65]}...")
        _log("")


def main():
    _log("=== Zillow (ZG) pull and sentiment analysis ===\n")
    init_db()
    seen = set()
    zillow_articles = []

    settings = get_settings()
    company_limit = settings.company_news_limit
    # 1a) Event Registry (newsapi.ai) - https://newsapi.ai/documentation
    er_key = (settings.event_registry_api_key or "").strip()
    if er_key:
        _log(f"Fetching from Event Registry / newsapi.ai (keyword=Zillow, limit={company_limit})...")
        try:
            api = EventRegistryScraper(api_key=er_key)
            for a in api.fetch_articles(query="Zillow", limit=company_limit):
                if is_duplicate_url(a.url, seen):
                    continue
                seen.add(normalize_url(a.url))
                a.tickers = ["ZG"]
                zillow_articles.append(a)
            _log(f"  Event Registry: {len(zillow_articles)} Zillow articles.")
        except Exception as e:
            _log(f"  Event Registry failed: {e}")
    # 1b) NewsAPI (newsapi.org)
    api_key = (settings.news_api_key or "").strip()
    if api_key:
        _log(f"Fetching from NewsAPI / newsapi.org (q=Zillow, limit={company_limit})...")
        try:
            api = NewsAPIScraper(api_key=api_key)
            for a in api.fetch_articles(query="Zillow", limit=company_limit):
                if is_duplicate_url(a.url, seen):
                    continue
                seen.add(normalize_url(a.url))
                a.tickers = ["ZG"]
                zillow_articles.append(a)
            _log(f"  NewsAPI: {len(zillow_articles)} Zillow articles.")
        except Exception as e:
            _log(f"  NewsAPI failed: {e}")
    if not er_key and not api_key:
        _log("(Set EVENT_REGISTRY_API_KEY (newsapi.ai) or NEWS_API_KEY (newsapi.org) in .env.)")

    # 2) RSS: pull broad set, keep only Zillow-related
    _log("Fetching from RSS (filtering for Zillow/ZG)...")
    rss = RSSScraper(max_per_feed=8)
    rss_count = 0
    for a in rss.fetch_articles(limit=250):
        if is_duplicate_url(a.url, seen):
            continue
        if not _is_zillow_article(a.title, a.description):
            continue
        seen.add(normalize_url(a.url))
        a.tickers = ["ZG"]
        zillow_articles.append(a)
        rss_count += 1
    _log(f"  RSS: {rss_count} Zillow-related articles.")

    if not zillow_articles:
        _log("\nNo Zillow articles from pull. Checking DB for any existing articles mentioning Zillow...")
        with get_db() as session:
            all_rows = session.query(Article).all()
            for row in all_rows:
                if _is_zillow_article(row.title, row.description or ""):
                    if row.tickers is None or "ZG" not in row.tickers:
                        row.tickers = ZILLOW_TICKERS_JSON
                    zillow_articles.append(row)  # in-memory for count; DB already has them
        if not zillow_articles:
            _log("None found. For Zillow-specific results set NEWS_API_KEY in .env and re-run.")
            return 1
        _log(f"  Found {len(zillow_articles)} articles in DB mentioning Zillow. Running sentiment.")
        # Skip the "save to DB" step; go straight to sentiment on those rows
        with get_db() as session:
            zillow_rows = session.query(Article).filter(
                Article.tickers.isnot(None),
                Article.tickers.like("%ZG%"),
            ).all()
            if not zillow_rows:
                zillow_rows = session.query(Article).filter(Article.tickers == ZILLOW_TICKERS_JSON).all()
            _run_zillow_sentiment(session, zillow_rows)
        return 0

    # 3) Save to DB (skip if URL already exists)
    with get_db() as session:
        inserted = 0
        for a in zillow_articles:
            existing = session.query(Article).filter_by(url=a.url).first()
            if existing:
                if not existing.tickers or "ZG" not in (existing.tickers or ""):
                    existing.tickers = ZILLOW_TICKERS_JSON
                continue
            session.add(Article(
                title=(a.title or "")[:1024],
                description=(a.description or "")[:2000] if a.description else None,
                url=a.url,
                source_id=a.source_id,
                published_at=a.published_at,
                raw_content=a.raw_content,
                tickers=ZILLOW_TICKERS_JSON,
            ))
            inserted += 1
        _log(f"\nSaved to DB: {inserted} new Zillow articles.")

    # 4) Run sentiment on all Zillow articles in DB
    _log("\nRunning sentiment on Zillow articles...")
    with get_db() as session:
        zillow_rows = session.query(Article).filter(
            Article.tickers.isnot(None),
            Article.tickers.like("%ZG%"),
        ).all()
        if not zillow_rows:
            zillow_rows = session.query(Article).filter(Article.tickers == ZILLOW_TICKERS_JSON).all()
        _run_zillow_sentiment(session, zillow_rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
