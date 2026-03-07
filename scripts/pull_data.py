#!/usr/bin/env python3
"""
Pull news from all RSS feeds (balanced per-feed cap) and save to the database.
"""
import json
import os
import sys
from datetime import datetime

# Unbuffered output so you see prints immediately
sys.stdout.reconfigure(line_buffering=True) if hasattr(sys.stdout, "reconfigure") else None

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

def _log(msg: str) -> None:
    print(msg, flush=True)

_log("Starting pull_data...")

# Load .env if present
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from config.settings import get_settings
from src.scrapers import RSSScraper, normalize_url
from src.db import init_db, get_db
from src.db.models import Article


def main():
    _log("Initializing DB...")
    init_db()
    settings = get_settings()
    limit = settings.pull_limit
    max_per_feed = settings.max_per_feed

    _log(f"Pulling up to {limit} articles (max {max_per_feed} per feed)...")
    rss = RSSScraper(max_per_feed=max_per_feed)
    articles = []
    for i, a in enumerate(rss.fetch_articles(limit=limit)):
        articles.append(a)
        if (i + 1) % 25 == 0:
            _log(f"  fetched {len(articles)} so far...")
    _log(f"Fetched {len(articles)} articles from RSS.")

    inserted = 0
    skipped = 0
    errors = 0

    with get_db() as session:
        for a in articles:
            try:
                existing = session.query(Article).filter_by(url=a.url).first()
                if existing:
                    skipped += 1
                    continue
                row = Article(
                    title=a.title[:1024],
                    description=(a.description[:2000] if a.description else None),
                    url=a.url,
                    source_id=a.source_id,
                    published_at=a.published_at,
                    raw_content=a.raw_content,
                    tickers=json.dumps(a.tickers) if a.tickers else None,
                )
                session.add(row)
                inserted += 1
            except Exception as e:
                errors += 1
                if errors <= 3:
                    _log(f"  Error: {e}")

    _log("")
    _log("=" * 50)
    _log("Pull complete")
    _log("=" * 50)
    _log(f"  New inserted: {inserted}")
    _log(f"  Skipped (duplicate URL): {skipped}")
    _log(f"  Errors: {errors}")
    _log(f"  Total in run: {len(articles)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
