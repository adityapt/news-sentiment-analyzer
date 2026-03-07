#!/usr/bin/env python3
"""Fetch historical stock prices (e.g. for correlation with sentiment). Usage: python fetch_prices.py TICKER [period]"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.data.stock_prices import get_historical_prices

def main():
    if len(sys.argv) < 2:
        print("Usage: python fetch_prices.py TICKER [period]   e.g.  python fetch_prices.py AAPL 3mo", flush=True)
        return 1
    ticker = sys.argv[1].strip().upper()
    period = sys.argv[2] if len(sys.argv) > 2 else "3mo"
    prices = get_historical_prices(ticker, period=period)
    if not prices:
        print(f"No price data for {ticker}. Check ticker and install: pip install yfinance", flush=True)
        return 1
    print(f"{ticker} ({period}) – {len(prices)} days", flush=True)
    print("-" * 40, flush=True)
    for dt, close in prices[-10:]:
        print(f"  {dt.strftime('%Y-%m-%d')}  Close: {close:.2f}", flush=True)
    return 0

if __name__ == "__main__":
    sys.exit(main())
