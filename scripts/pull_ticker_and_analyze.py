#!/usr/bin/env python3
"""
Pull company/ticker-specific news, save to DB, run sentiment, print analysis.
Usage: python scripts/pull_ticker_and_analyze.py [COMPANY] [TICKER]
  e.g. python scripts/pull_ticker_and_analyze.py PayPal PYPL
  Or set env: COMPANY=PayPal TICKER=PYPL
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _log(msg: str) -> None:
    print(msg, flush=True)


def main():
    company = os.environ.get("COMPANY", "").strip() or (sys.argv[1] if len(sys.argv) > 1 else None)
    ticker = os.environ.get("TICKER", "").strip() or (sys.argv[2] if len(sys.argv) > 2 else None)
    if not company or not ticker:
        _log("Usage: python pull_ticker_and_analyze.py COMPANY TICKER   e.g.  PayPal PYPL")
        return 1

    from src.jobs.pull_and_analyze import run_pull_and_analyze

    _log(f"=== {company} ({ticker}) pull and sentiment analysis ===\n")
    result = run_pull_and_analyze(company, ticker, log=_log)

    if result.get("error") and result.get("total", 0) == 0:
        _log(f"\n{result['error']}")
        return 1

    _log("")
    _log("=" * 55)
    _log(f"  {company.upper()} ({ticker}) SENTIMENT ANALYSIS")
    _log("=" * 55)
    _log(f"  Articles analyzed: {result.get('total', 0)}")
    _log(f"  Positive: {result.get('positive', 0)}")
    _log(f"  Negative: {result.get('negative', 0)}")
    _log(f"  Neutral:  {result.get('neutral', 0)}")
    _log(f"  Average compound score: {result.get('avg_score', 0):.3f} (-1 to 1)")
    _log("")
    return 0


if __name__ == "__main__":
    sys.exit(main())
