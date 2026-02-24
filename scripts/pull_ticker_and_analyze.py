#!/usr/bin/env python3
"""
Pull company/ticker-specific news, save to DB, run sentiment, print analysis.
Usage: python scripts/pull_ticker_and_analyze.py [COMPANY] [TICKER]
  e.g. python scripts/pull_ticker_and_analyze.py PayPal PYPL
  Or set env: COMPANY=PayPal TICKER=PYPL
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

from src.scrapers import RSSScraper, NewsAPIScraper, normalize_url
from src.scrapers.dedup import is_duplicate_url
from src.db import init_db, get_db
from src.db.models import Article
from src.nlp.sentiment import score_sentiment


def _keywords_for_company(company: str, ticker: str):
    """Generate search keywords for title/description filter."""
    c = company.lower()
    t = ticker.upper()
    return (c, f" {t.lower()} ", f"{c}'s", f"{t} ")


def _is_article_about(text: str, keywords: tuple) -> bool:
    if not text:
        return False
    t = text.lower()
    return any(k in t for k in keywords)


def _run_sentiment(session, rows, company: str, ticker: str):
    pos = neg = neu = 0
    scores = []
    for row in rows:
        body = (row.raw_content or "") or f"{row.title or ''} {row.description or ''}"
        res = score_sentiment(body)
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
    n = len(rows)
    avg = sum(scores) / n if n else 0
    _log("")
    _log("=" * 55)
    _log(f"  {company.upper()} ({ticker}) SENTIMENT ANALYSIS")
    _log("=" * 55)
    _log(f"  Articles analyzed: {n}")
    _log(f"  Positive: {pos}")
    _log(f"  Negative: {neg}")
    _log(f"  Neutral:  {neu}")
    _log(f"  Average compound score: {avg:.3f} (-1 to 1)")
    _log("")
    _log("Sample headlines by sentiment:")
    for label in ("negative", "neutral", "positive"):
        subset = [r for r in rows if r.sentiment_label == label][:3]
        _log(f"  [{label.upper()}]")
        for r in subset:
            _log(f"    {(r.title or '')[:65]}...")
        _log("")


def main():
    company = os.environ.get("COMPANY", "").strip() or (sys.argv[1] if len(sys.argv) > 1 else None)
    ticker = os.environ.get("TICKER", "").strip() or (sys.argv[2] if len(sys.argv) > 2 else None)
    if not company or not ticker:
        _log("Usage: python pull_ticker_and_analyze.py COMPANY TICKER   e.g.  PayPal PYPL")
        return 1

    tickers_json = json.dumps([ticker])
    keywords = _keywords_for_company(company, ticker)

    _log(f"=== {company} ({ticker}) pull and sentiment analysis ===\n")
    init_db()
    seen = set()
    articles = []

    # 1) NewsAPI
    api_key = os.environ.get("NEWS_API_KEY", "").strip()
    if api_key:
        _log(f"Fetching from NewsAPI (q={company})...")
        try:
            api = NewsAPIScraper(api_key=api_key)
            for a in api.fetch_articles(query=company, limit=50):
                if is_duplicate_url(a.url, seen):
                    continue
                seen.add(normalize_url(a.url))
                a.tickers = [ticker]
                articles.append(a)
            _log(f"  NewsAPI: {len(articles)} articles.")
        except Exception as e:
            _log(f"  NewsAPI failed: {e}")
    else:
        _log("(Set NEWS_API_KEY in .env for company-specific results.)")

    # 2) RSS filter
    _log(f"Fetching from RSS (filtering for {company}/{ticker})...")
    rss = RSSScraper(max_per_feed=8)
    rss_count = 0
    for a in rss.fetch_articles(limit=250):
        if is_duplicate_url(a.url, seen):
            continue
        if not _is_article_about((a.title or "") + " " + (a.description or ""), keywords):
            continue
        seen.add(normalize_url(a.url))
        a.tickers = [ticker]
        articles.append(a)
        rss_count += 1
    _log(f"  RSS: {rss_count} articles.")

    if not articles:
        _log("\nChecking DB for existing articles mentioning this company...")
        with get_db() as session:
            all_rows = session.query(Article).all()
            for row in all_rows:
                if _is_article_about((row.title or "") + " " + (row.description or ""), keywords):
                    if not row.tickers or ticker not in (row.tickers or ""):
                        row.tickers = tickers_json
                    articles.append(row)
        if not articles:
            _log("None found. Set NEWS_API_KEY in .env and re-run for best coverage.")
            return 1
        _log(f"  Found {len(articles)} in DB. Running sentiment.")
        with get_db() as session:
            rows = session.query(Article).filter(Article.tickers.like(f"%{ticker}%")).all()
            _run_sentiment(session, rows, company, ticker)
        return 0

    # 3) Save to DB
    with get_db() as session:
        inserted = 0
        for a in articles:
            if hasattr(a, "url"):  # from scraper
                existing = session.query(Article).filter_by(url=a.url).first()
                if existing:
                    if not existing.tickers or ticker not in (existing.tickers or ""):
                        existing.tickers = tickers_json
                    continue
                session.add(Article(
                    title=(a.title or "")[:1024],
                    description=(a.description or "")[:2000] if a.description else None,
                    url=a.url,
                    source_id=a.source_id,
                    published_at=a.published_at,
                    raw_content=a.raw_content,
                    tickers=tickers_json,
                ))
                inserted += 1
        _log(f"\nSaved to DB: {inserted} new articles.")

    # 4) Sentiment
    _log("\nRunning sentiment...")
    with get_db() as session:
        rows = session.query(Article).filter(Article.tickers.like(f"%{ticker}%")).all()
        _run_sentiment(session, rows, company, ticker)
    return 0


if __name__ == "__main__":
    sys.exit(main())
