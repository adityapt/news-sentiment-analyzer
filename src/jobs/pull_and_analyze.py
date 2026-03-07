"""
Shared pull + sentiment logic for CLI and API.
Returns a result dict; optional log callback for CLI progress.
"""
from __future__ import annotations

import json
from typing import Callable

from collections import defaultdict
from datetime import date as date_type

from config.settings import get_settings
from src.data.sentiment_data import _ticker_in_json
from src.data.stock_prices import get_company_name
from src.db import init_db, get_db
from src.db.models import Article, DailySentiment
from src.nlp.sentiment import score_sentiment
from src.scrapers import RSSScraper, NewsAPIScraper, normalize_url
from src.scrapers.dedup import is_duplicate_url


def _keywords_for_company(company: str, ticker: str) -> tuple:
    c = company.lower()
    t = ticker.upper()
    return (c, f" {t.lower()} ", f"{c}'s", f"{t} ")


def _is_article_about(text: str, keywords: tuple) -> bool:
    if not text:
        return False
    t = text.lower()
    return any(k in t for k in keywords)


def _merge_tickers(existing_tickers_json: str | None, ticker: str) -> str:
    """Return JSON array of tickers: existing list plus this ticker if not already in it."""
    ticker = ticker.strip().upper()
    try:
        existing = json.loads(existing_tickers_json or "[]")
        if not isinstance(existing, list):
            existing = []
        tickers = [str(t).upper() for t in existing if t]
        if ticker not in tickers:
            tickers.append(ticker)
        return json.dumps(sorted(set(tickers)))
    except (TypeError, ValueError):
        return json.dumps([ticker])


def run_pull_and_analyze(
    company: str,
    ticker: str,
    log: Callable[[str], None] | None = None,
) -> dict:
    """
    Fetch news for company/ticker, save to DB, run sentiment.
    Returns dict with: inserted, total, positive, negative, neutral, avg_score, error (if any).
    """
    if log is None:
        log = lambda _: None

    ticker = ticker.strip().upper()
    company = (company or "").strip() or get_company_name(ticker) or ticker
    if not ticker:
        return {"error": "Ticker required", "inserted": 0, "total": 0}

    tickers_json = json.dumps([ticker])
    keywords = _keywords_for_company(company, ticker)
    init_db()
    seen = set()
    articles = []

    settings = get_settings()
    company_limit = settings.company_news_limit

    # Event Registry
    er_key = (settings.event_registry_api_key or "").strip()
    if er_key:
        log(f"Fetching from Event Registry (keyword={company})...")
        try:
            from src.scrapers import EventRegistryScraper
            api = EventRegistryScraper(api_key=er_key)
            for a in api.fetch_articles(query=company, limit=company_limit):
                if is_duplicate_url(a.url, seen):
                    continue
                seen.add(normalize_url(a.url))
                a.tickers = [ticker]
                articles.append(a)
            log(f"  Event Registry: {len(articles)} articles.")
        except Exception as e:
            log(f"  Event Registry failed: {e}")

    # NewsAPI
    api_key = (settings.news_api_key or "").strip()
    if api_key:
        log("Fetching from NewsAPI...")
        try:
            api = NewsAPIScraper(api_key=api_key)
            for a in api.fetch_articles(query=company, limit=company_limit):
                if is_duplicate_url(a.url, seen):
                    continue
                seen.add(normalize_url(a.url))
                a.tickers = [ticker]
                articles.append(a)
            log(f"  NewsAPI: {len(articles)} articles.")
        except Exception as e:
            log(f"  NewsAPI failed: {e}")

    if not er_key and not api_key:
        log("Set EVENT_REGISTRY_API_KEY or NEWS_API_KEY in .env for news.")

    # RSS
    log("Fetching from RSS...")
    rss = RSSScraper(max_per_feed=8)
    for a in rss.fetch_articles(limit=250):
        if is_duplicate_url(a.url, seen):
            continue
        if not _is_article_about((a.title or "") + " " + (a.description or ""), keywords):
            continue
        seen.add(normalize_url(a.url))
        a.tickers = [ticker]
        articles.append(a)
    log(f"  RSS: {len(articles)} total articles.")

    if not articles:
        log("Checking DB for existing articles...")
        with get_db() as session:
            all_rows = session.query(Article).all()
            for row in all_rows:
                if _is_article_about((row.title or "") + " " + (row.description or ""), keywords):
                    row.tickers = _merge_tickers(row.tickers, ticker)
                    articles.append(row)
        if not articles:
            return {
                "error": "No articles found. Set EVENT_REGISTRY_API_KEY or NEWS_API_KEY in .env.",
                "inserted": 0,
                "total": 0,
                "positive": 0,
                "negative": 0,
                "neutral": 0,
                "avg_score": 0.0,
            }
        log(f"  Found {len(articles)} in DB.")

    # Save to DB
    with get_db() as session:
        inserted = 0
        for a in articles:
            if hasattr(a, "url"):
                existing = session.query(Article).filter_by(url=a.url).first()
                if existing:
                    existing.tickers = _merge_tickers(existing.tickers, ticker)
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
        log(f"Saved {inserted} new articles.")

    # Sentiment (only rows that have this ticker in their tickers list); track daily rollup over time
    log("Running sentiment...")
    pos = neg = neu = 0
    scores = []
    by_date: dict[date_type, list[tuple[float, str]]] = defaultdict(list)
    pattern = f'%"{ticker}"%'
    with get_db() as session:
        rows = session.query(Article).filter(Article.tickers.isnot(None), Article.tickers.like(pattern)).all()
        rows = [r for r in rows if _ticker_in_json(r.tickers, ticker)]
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
            d = row.published_at.date() if row.published_at and hasattr(row.published_at, "date") else None
            if d is not None:
                by_date[d].append((float(res.score), res.label))
        # Persist daily sentiment over time (one row per date per ticker)
        for d in by_date:
            day_scores = by_date[d]
            mean_s = sum(s[0] for s in day_scores) / len(day_scores)
            pc = sum(1 for s in day_scores if s[1] == "positive")
            nc = sum(1 for s in day_scores if s[1] == "negative")
            uc = len(day_scores) - pc - nc
            existing = session.query(DailySentiment).filter_by(date=d, ticker=ticker).first()
            if existing:
                existing.article_count = len(day_scores)
                existing.mean_score = round(mean_s, 4)
                existing.positive_count = pc
                existing.negative_count = nc
                existing.neutral_count = uc
            else:
                session.add(DailySentiment(
                    date=d,
                    ticker=ticker,
                    article_count=len(day_scores),
                    mean_score=round(mean_s, 4),
                    positive_count=pc,
                    negative_count=nc,
                    neutral_count=uc,
                ))

    total = pos + neg + neu
    avg_score = sum(scores) / len(scores) if scores else 0.0
    log(f"Done: {total} articles, avg score {avg_score:.3f}")

    return {
        "error": None,
        "inserted": inserted,
        "total": total,
        "positive": pos,
        "negative": neg,
        "neutral": neu,
        "avg_score": round(avg_score, 4),
    }
