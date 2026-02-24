"""Sentiment scoring (VADER). Returns label + compound score in [-1, 1]."""
from __future__ import annotations

from typing import NamedTuple

try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    _analyzer = SentimentIntensityAnalyzer()
except ImportError:
    _analyzer = None


class SentimentResult(NamedTuple):
    label: str   # "positive" | "negative" | "neutral"
    score: float  # compound in [-1, 1]


def score_sentiment(text: str) -> SentimentResult | None:
    """Run VADER on text. Returns (label, compound_score) or None if VADER not installed."""
    if not text or not text.strip():
        return SentimentResult("neutral", 0.0)
    if _analyzer is None:
        return None
    scores = _analyzer.polarity_scores(text.strip())
    compound = scores["compound"]
    if compound >= 0.05:
        label = "positive"
    elif compound <= -0.05:
        label = "negative"
    else:
        label = "neutral"
    return SentimentResult(label=label, score=compound)


def run_sentiment_on_articles(articles: list) -> list[tuple[SentimentResult, int]]:
    """Run sentiment on each article (expects .title, .description or .raw_content). Returns [(result, article_id), ...]."""
    out = []
    for a in articles:
        text = (getattr(a, "raw_content", None) or "") or (
            (getattr(a, "title", "") or "") + " " + (getattr(a, "description", None) or "")
        )
        res = score_sentiment(text)
        if res is None:
            res = SentimentResult("neutral", 0.0)
        out.append((res, getattr(a, "id", 0)))
    return out
