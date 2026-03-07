#!/usr/bin/env python3
"""
Overlay stock price and news sentiment for a ticker on one chart (dual y-axis).
Requires: existing articles in DB for that ticker with sentiment run; matplotlib, pandas.

Usage:
  python scripts/overlay_sentiment_price.py TICKER [period] [--out path.png]
  e.g.  python scripts/overlay_sentiment_price.py AAPL 3mo
        python scripts/overlay_sentiment_price.py PYPL 1mo --out chart.png
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from src.db import init_db
from src.data.stock_prices import get_historical_prices
from src.data.sentiment_data import get_daily_sentiment


def main():
    if len(sys.argv) < 2:
        print("Usage: python overlay_sentiment_price.py TICKER [period] [--out path.png]   e.g.  overlay_sentiment_price.py AAPL 3mo")
        return 1
    ticker = sys.argv[1].strip().upper()
    period = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else "3mo"
    out_path = None
    if "--out" in sys.argv:
        i = sys.argv.index("--out")
        if i + 1 < len(sys.argv):
            out_path = sys.argv[i + 1]

    init_db()

    prices = get_historical_prices(ticker, period=period)
    daily_sentiment = get_daily_sentiment(ticker)

    if not prices and not daily_sentiment:
        print(f"No price or sentiment data for {ticker}. Pull news and run sentiment first, e.g.:")
        print(f"  python scripts/pull_ticker_and_analyze.py <Company> {ticker}")
        print(f"  python scripts/fetch_prices.py {ticker} {period}")
        return 1

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.dates as mdates
        import matplotlib.pyplot as plt
    except ImportError:
        print("Install matplotlib and pandas: pip install matplotlib pandas")
        return 1

    # Normalize price timestamps to date for alignment
    from datetime import date as date_type
    price_dates = []
    price_values = []
    for dt, close in prices:
        d = dt.date() if hasattr(dt, "date") else date_type(dt.year, dt.month, dt.day)
        price_dates.append(d)
        price_values.append(close)

    sent_dates = [s[0] for s in daily_sentiment]
    sent_means = [s[1] for s in daily_sentiment]

    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax1.set_xlabel("Date")

    color1 = "tab:blue"
    ax1.set_ylabel("Close price", color=color1)
    ax1.plot(price_dates, price_values, color=color1, label="Close", linewidth=2)
    ax1.tick_params(axis="y", labelcolor=color1)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    ax1.xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45, ha="right")

    ax2 = ax1.twinx()
    color2 = "tab:orange"
    ax2.set_ylabel("Avg. sentiment (daily)", color=color2)
    if sent_dates and sent_means:
        ax2.plot(sent_dates, sent_means, color=color2, marker="o", markersize=4, linewidth=1.5, label="Sentiment")
        ax2.axhline(0, color="gray", linestyle="--", linewidth=0.8)
        ax2.tick_params(axis="y", labelcolor=color2)
        ax2.set_ylim(-1.05, 1.05)
    ax2.legend(loc="upper right")

    ax1.legend(loc="upper left")
    ax1.set_title(f"{ticker}: Price vs news sentiment ({period})")
    fig.tight_layout()

    if out_path:
        plt.savefig(out_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {out_path}")
    else:
        plt.show()
    plt.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
