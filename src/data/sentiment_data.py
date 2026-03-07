"""
Shared sentiment aggregates from DB for API and overlay.
"""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime
from typing import Any

from src.db import get_db
from src.db.models import Article, DailySentiment


def _ticker_in_json(tickers_json: str | None, ticker: str) -> bool:
    """True if ticker is in the JSON array (exact match, no substring)."""
    if not tickers_json or not ticker:
        return False
    ticker = ticker.strip().upper()
    try:
        arr = json.loads(tickers_json)
        return isinstance(arr, list) and ticker in [str(t).upper() for t in arr]
    except (TypeError, ValueError):
        return False


def get_daily_sentiment(ticker: str) -> list[tuple[Any, float, int]]:
    """Return list of (date, mean_score, article_count) for articles with sentiment, by calendar day.
    Uses persisted daily_sentiment when present (sentiment tracked over time), else derives from articles."""
    ticker = ticker.strip().upper()
    with get_db() as session:
        rollups = (
            session.query(DailySentiment.date, DailySentiment.mean_score, DailySentiment.article_count)
            .filter(DailySentiment.ticker == ticker)
            .order_by(DailySentiment.date)
            .all()
        )
    if rollups:
        return [(d, float(ms), int(ac)) for d, ms, ac in rollups]
    # Fallback: derive from articles (e.g. before any rollup was written)
    pattern = f'%"{ticker}"%'
    with get_db() as session:
        rows = (
            session.query(Article.published_at, Article.sentiment_score, Article.tickers)
            .filter(Article.tickers.isnot(None), Article.tickers.like(pattern), Article.sentiment_score.isnot(None))
            .all()
        )
    rows = [(pub, score) for pub, score, tickers in rows if _ticker_in_json(tickers, ticker)]
    by_date: dict[Any, list[float]] = defaultdict(list)
    for pub, score in rows:
        if pub is None or score is None:
            continue
        dt = pub if isinstance(pub, datetime) else pub
        if hasattr(dt, "date"):
            d = dt.date()
        else:
            try:
                d = datetime.fromisoformat(str(dt)).date() if isinstance(dt, str) else None
            except Exception:
                continue
            if d is None:
                continue
        by_date[d].append(float(score))
    out = []
    for d in sorted(by_date.keys()):
        scores = by_date[d]
        out.append((d, sum(scores) / len(scores), len(scores)))
    return out


def get_sentiment_summary(ticker: str) -> dict[str, Any]:
    """Return counts and average score for ticker: positive, negative, neutral, avg_score, total."""
    ticker = ticker.strip().upper()
    pattern = f'%"{ticker}"%'
    with get_db() as session:
        rows = (
            session.query(Article.sentiment_label, Article.sentiment_score, Article.tickers)
            .filter(Article.tickers.isnot(None), Article.tickers.like(pattern), Article.sentiment_score.isnot(None))
            .all()
        )
    rows = [(label, score) for label, score, tickers in rows if _ticker_in_json(tickers, ticker)]
    positive = negative = neutral = 0
    scores = []
    for label, score in rows:
        if label == "positive":
            positive += 1
        elif label == "negative":
            negative += 1
        else:
            neutral += 1
        if score is not None:
            scores.append(float(score))
    total = positive + negative + neutral
    avg_score = sum(scores) / len(scores) if scores else 0.0
    return {
        "positive": positive,
        "negative": negative,
        "neutral": neutral,
        "total": total,
        "avg_score": round(avg_score, 4),
    }
