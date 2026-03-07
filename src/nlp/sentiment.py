"""Sentiment scoring: FinBERT (financial, default) or VADER. Returns label + score."""
from __future__ import annotations

from typing import NamedTuple

# VADER (lightweight, general)
try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    _vader_analyzer = SentimentIntensityAnalyzer()
except ImportError:
    _vader_analyzer = None

# FinBERT (financial-domain, better for stocks) - lazy load
_finbert_pipeline = None


def _get_finbert():
    global _finbert_pipeline
    if _finbert_pipeline is not None:
        return _finbert_pipeline
    try:
        from transformers import pipeline
        _finbert_pipeline = pipeline(
            "sentiment-analysis",
            model="ProsusAI/finbert",
            truncation=True,
            max_length=512,
        )
        return _finbert_pipeline
    except Exception:
        return None


class SentimentResult(NamedTuple):
    label: str   # "positive" | "negative" | "neutral"
    score: float  # in [-1, 1]; positive => >0, negative => <0


def _score_vader(text: str) -> SentimentResult | None:
    if _vader_analyzer is None:
        return None
    scores = _vader_analyzer.polarity_scores(text.strip())
    compound = scores["compound"]
    if compound >= 0.05:
        label = "positive"
    elif compound <= -0.05:
        label = "negative"
    else:
        label = "neutral"
    return SentimentResult(label=label, score=compound)


def _score_finbert(text: str) -> SentimentResult | None:
    pipe = _get_finbert()
    if pipe is None or not text or not text.strip():
        return None
    # Truncate to first ~500 chars to stay within token limit
    truncated = text.strip()[:2000]
    try:
        out = pipe(truncated)[0]
        label = (out.get("label") or "neutral").lower()
        if label not in ("positive", "negative", "neutral"):
            label = "neutral"
        confidence = float(out.get("score", 0.5))
        # Map to score in [-1, 1]
        if label == "positive":
            score = confidence
        elif label == "negative":
            score = -confidence
        else:
            score = 0.0
        return SentimentResult(label=label, score=score)
    except Exception:
        return None


def score_sentiment(text: str, model: str | None = None) -> SentimentResult | None:
    """Run sentiment on text. model: 'finbert' (financial) or 'vader'. Default from config."""
    if not text or not text.strip():
        return SentimentResult("neutral", 0.0)
    if model is None:
        try:
            from config.settings import get_settings
            model = (get_settings().sentiment_model or "finbert").strip().lower()
        except Exception:
            model = "finbert"
    if model == "vader":
        return _score_vader(text)
    return _score_finbert(text) or _score_vader(text)


def run_sentiment_on_articles(articles: list, model: str | None = None) -> list[tuple[SentimentResult, int]]:
    """Run sentiment on each article. Returns [(result, article_id), ...]."""
    out = []
    for a in articles:
        text = (getattr(a, "raw_content", None) or "") or (
            (getattr(a, "title", "") or "") + " " + (getattr(a, "description", None) or "")
        )
        res = score_sentiment(text, model=model)
        if res is None:
            res = SentimentResult("neutral", 0.0)
        out.append((res, getattr(a, "id", 0)))
    return out
