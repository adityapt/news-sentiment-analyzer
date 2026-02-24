# Financial News Sentiment Analyzer

A full-featured system that scrapes financial news, analyzes sentiment with NLP, correlates with stock performance, and provides visualizations and alerts.

## Architecture

```
Financial News Sentiment Analyzer
├── Data Collection (News Scraping)
├── Text Preprocessing & NLP
├── Sentiment Analysis
├── Database Storage
├── API Backend
└── Frontend Dashboard
```

## Tech Stack

| Layer        | Technology                    |
|-------------|-------------------------------|
| Scraping    | BeautifulSoup, Feedparser, NewsAPI |
| NLP/Sentiment | Hugging Face Transformers, VADER |
| Backend     | FastAPI                       |
| Database    | PostgreSQL + SQLAlchemy       |
| Frontend    | React/Vue + Plotly/Chart.js   |
| Task Queue  | Celery + Redis                |
| Deployment  | Docker                        |

## Project Structure

```
news-sentiment-analyzer/
├── src/
│   ├── scrapers/       # News scraping (NewsAPI, RSS, etc.)
│   ├── nlp/            # Text preprocessing & sentiment
│   ├── db/             # Models & database
│   ├── api/            # FastAPI backend
│   └── frontend/       # Dashboard (optional)
├── config/
├── tests/
├── docker/
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

1. Clone and enter the project:
   ```bash
   cd news-sentiment-analyzer
   ```

2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Copy environment variables and add your API keys:
   ```bash
   cp .env.example .env
   # Edit .env: NEWS_API_KEY, DATABASE_URL, etc.
   ```

4. Run the API (Phase 1):
   ```bash
   uvicorn src.api.main:app --reload
   ```

## Phase 1: Data Collection

- News scrapers: NewsAPI, RSS (Feedparser), optional BeautifulSoup
- Article storage and deduplication

## Advanced Scraping & Algorithms

- **Full-text extraction:** `trafilatura` for main article body from HTML (`src/scrapers/fetcher.py`, `enrich_article_with_body`).
- **Rate limiting:** Per-domain rate limiter with exponential backoff (`src/scrapers/rate_limiter.py`).
- **Dedup:** URL normalization and canonical URL set (`src/scrapers/dedup.py`). RSS uses it by default.
- **Ticker NER:** Regex-based ticker extraction with blocklist (`src/algorithms/tickers.py`, `extract_tickers`).
- **Anomaly detection:** Z-score on rolling sentiment for “sentiment shift” alerts (`src/algorithms/anomaly.py`, `detect_sentiment_anomalies`).

See `docs/ADVANCED_SCRAPING_AND_ALGORITHMS.md` for the full design.

## Zillow (or ticker-specific) pull and sentiment

For **Zillow (ZG)** (or any ticker) you need **NewsAPI**, because RSS feeds are general and rarely mention a single company.

1. Get a free API key: [newsapi.org](https://newsapi.org).
2. Add to `.env`: `NEWS_API_KEY=your_key_here`
3. Run:
   ```bash
   python scripts/pull_zillow_and_analyze.py
   ```
   This pulls Zillow articles from NewsAPI, saves them to the DB, runs VADER sentiment, and prints the **Zillow sentiment summary** (positive/negative/neutral counts and sample headlines).

Without `NEWS_API_KEY`, the script will only find Zillow articles if they appear in the general RSS pull (rare) or already exist in the DB.

## License

MIT
