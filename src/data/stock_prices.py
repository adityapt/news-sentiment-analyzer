"""
Stock price data via yfinance (Yahoo Finance).
Google Finance has no public API; yfinance is the standard free option for price data
to correlate with sentiment.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

try:
    import yfinance as yf
    _YF = True
except ImportError:
    _YF = False


def get_historical_prices(
    ticker: str,
    period: str = "3mo",
    interval: str = "1d",
) -> list[tuple[datetime, float]]:
    """
    Fetch historical close prices for a ticker (e.g. AAPL, MSFT).
    period: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max
    Returns list of (date, close_price).
    """
    if not _YF:
        return []
    ticker = ticker.strip().upper()
    if not ticker:
        return []
    try:
        obj = yf.Ticker(ticker)
        data = obj.history(period=period, interval=interval)
        if data is None or data.empty:
            return []
        close_col = data.get("Close")
        if close_col is None:
            close_col = data.get("Adj Close")
        if close_col is None or (hasattr(close_col, "empty") and close_col.empty):
            return []
        out = []
        for ts, val in close_col.items():
            dt = ts.to_pydatetime() if hasattr(ts, "to_pydatetime") else ts
            try:
                out.append((dt, float(val)))
            except (TypeError, ValueError):
                continue
        return out
    except Exception:
        return []


def get_company_name(ticker: str) -> str:
    """
    Resolve company name from ticker via yfinance (e.g. AAPL -> "Apple Inc.").
    Used for news search when user only enters a ticker. Falls back to ticker if unavailable.
    """
    if not _YF:
        return ticker.strip().upper()
    ticker = ticker.strip().upper()
    if not ticker:
        return ""
    try:
        obj = yf.Ticker(ticker)
        info = getattr(obj, "info", None) or {}
        name = (info.get("longName") or info.get("shortName") or "").strip()
        if name:
            return name
        # Use symbol as last resort (e.g. "AAPL" for search)
        return info.get("symbol", ticker) or ticker
    except Exception:
        return ticker
