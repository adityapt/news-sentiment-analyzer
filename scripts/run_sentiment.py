#!/usr/bin/env python3
"""Run sentiment on articles in DB, update rows, print summary."""
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0].rsplit("/", 1)[0] if "/" in __file__ else "..")
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from src.db import init_db, get_db
from src.db.models import Article
from src.nlp.sentiment import score_sentiment

def main():
    init_db()
    with get_db() as session:
        articles = session.query(Article).order_by(Article.id.desc()).all()
        if not articles:
            print("No articles in DB. Run pull_data.py first.", flush=True)
            return 0

        print(f"Running sentiment on {len(articles)} articles...", flush=True)
        positive = negative = neutral = 0
        scores = []

        for a in articles:
            text = (a.raw_content or "") or f"{a.title or ''} {a.description or ''}"
            res = score_sentiment(text)
            if res is None:
                res = type("R", (), {"label": "neutral", "score": 0.0})()
            if res.label == "positive":
                positive += 1
            elif res.label == "negative":
                negative += 1
            else:
                neutral += 1
            scores.append(res.score)
            a.sentiment_label = res.label
            a.sentiment_score = round(res.score, 4)

        avg = sum(scores) / len(scores) if scores else 0
        print("", flush=True)
        print("=" * 50, flush=True)
        print("Sentiment summary", flush=True)
        print("=" * 50, flush=True)
        print(f"  Positive: {positive}", flush=True)
        print(f"  Negative: {negative}", flush=True)
        print(f"  Neutral:  {neutral}", flush=True)
        print(f"  Average compound score: {avg:.3f} (range -1 to 1)", flush=True)
        print("", flush=True)
        print("Sample headlines by sentiment:", flush=True)
        for label in ("negative", "neutral", "positive"):
            subset = [a for a in articles if a.sentiment_label == label][:2]
            print(f"  [{label}]", flush=True)
            for a in subset:
                t = (a.title or "")[:60]
                print(f"    {t}...", flush=True)
        print("", flush=True)
    return 0

if __name__ == "__main__":
    sys.exit(main())
