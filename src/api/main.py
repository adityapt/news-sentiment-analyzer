"""
FastAPI app: API for ticker analysis and static UI (ticker input + price/sentiment chart).
Run from repo root: uvicorn src.api.main:app --reload
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.db import init_db
from src.data.stock_prices import get_historical_prices
from src.data.sentiment_data import get_daily_sentiment, get_sentiment_summary
from src.jobs.pull_and_analyze import run_pull_and_analyze

app = FastAPI(title="News Sentiment Analyzer", version="0.1.0")


class PullBody(BaseModel):
    ticker: str
    company: str = ""

# Mount static (repo root / static)
_STATIC_DIR = Path(__file__).resolve().parent.parent.parent / "static"
if _STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")


@app.on_event("startup")
def startup():
    init_db()


@app.post("/api/pull")
def pull_news(body: PullBody):
    """Fetch news for company/ticker, save to DB, run sentiment. Can take 1–2 min."""
    ticker = (body.ticker or "").strip().upper()
    if not ticker:
        raise HTTPException(400, "ticker required")
    company = (body.company or "").strip() or ticker
    result = run_pull_and_analyze(company, ticker, log=lambda _: None)
    if result.get("error") and result.get("total", 0) == 0:
        raise HTTPException(422, result["error"])
    return result


@app.get("/api/analyze")
def analyze_ticker(
    ticker: str = Query(..., min_length=1, max_length=10),
    period: str = Query("3mo", pattern=r"^(1d|5d|1mo|3mo|6mo|1y|2y)$"),
):
    """Return price series, daily sentiment, and sentiment summary for a ticker."""
    ticker = ticker.strip().upper()
    if not ticker:
        raise HTTPException(400, "ticker required")

    prices = get_historical_prices(ticker, period=period)
    daily_sentiment = get_daily_sentiment(ticker)
    summary = get_sentiment_summary(ticker)

    def date_str(d) -> str:
        s = d.isoformat() if hasattr(d, "isoformat") else str(d)
        return s[:10]  # YYYY-MM-DD so chart keys match

    prices_json = [{"date": date_str(dt.date() if hasattr(dt, "date") else dt), "close": round(c, 2)} for dt, c in prices]
    sentiment_json = [
        {"date": date_str(d), "mean_score": round(s, 4), "article_count": n}
        for d, s, n in daily_sentiment
    ]

    return {
        "ticker": ticker,
        "period": period,
        "summary": summary,
        "prices": prices_json,
        "sentiment_daily": sentiment_json,
    }


@app.get("/")
def index():
    """Serve the UI."""
    index_path = _STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(404, "UI not found (missing static/index.html)")
    return FileResponse(index_path)
