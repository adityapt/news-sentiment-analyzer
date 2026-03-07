# Financial News Sentiment Analyzer

A full-featured system that scrapes financial news, analyzes sentiment with NLP, correlates with stock performance, and provides visualizations and alerts.

## Use cases

| Who | Use case |
|-----|----------|
| **Traders / quants** | Track news sentiment by ticker (e.g. Zillow, PayPal) and compare with price moves; spot sentiment shifts before or after earnings. |
| **Investors** | Monitor how a company is covered over time (positive vs negative headlines), or screen a watchlist by recent sentiment. |
| **Risk / compliance** | Flag spikes in negative news (lawsuits, scandals, layoffs) for a given name or sector. |
| **Researchers** | Build datasets of financial news + sentiment (and optionally returns) for backtests or academic work. |
| **IR / PR** | Gauge media tone around your company or competitors; see which stories drive negative sentiment. |
| **Alerts** | Use anomaly detection on daily sentiment to trigger when sentiment moves unusually (e.g. `detect_sentiment_anomalies` in `src/algorithms/anomaly.py`). |

**Concrete examples:** “How is Zillow (ZG) sentiment this week?”, “Pull all PayPal headlines and score them,” “Run sentiment on my RSS feed and store in a DB,” “Correlate news sentiment with stock returns (using yfinance).”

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
| Scraping    | BeautifulSoup, Feedparser, NewsAPI, Event Registry (newsapi.ai) |
| NLP/Sentiment | FinBERT, VADER               |
| Stock/price | yfinance (Yahoo Finance)     |
| Backend     | FastAPI                       |
| Database    | SQLite / PostgreSQL + SQLAlchemy |
| Task Queue  | Celery + Redis (optional)    |
| Deployment  | Docker                        |

**Note:** Google Finance has no public API. We use **Event Registry (newsapi.ai)** and **NewsAPI.org** for news, and **yfinance** for stock price data (to correlate with sentiment).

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

## Configuration

All settings are in `config/settings.py` and loaded from the environment or `.env`:

| Variable | Description | Default |
|----------|-------------|---------|
| `NEWS_API_KEY` | NewsAPI key (company/ticker-specific pull) | (empty) |
| `DATABASE_URL` | Database connection | `sqlite:///./news_sentiment.db` |
| `PULL_LIMIT` | Max articles per pull (`pull_data.py`) | `300` |
| `MAX_PER_FEED` | Max articles per RSS feed | `10` |
| `COMPANY_NEWS_LIMIT` | Max articles per company/ticker pull (Zillow, PayPal, etc.) | `200` |
| `SENTIMENT_MODEL` | `finbert` (financial, default) or `vader` | `finbert` |
| `LOG_LEVEL` | Logging level | `INFO` |

Copy `.env.example` to `.env` and set values as needed.

## How to use

All commands are run from the project root (`news-sentiment-analyzer/`).

### 1. Pull general financial news (no API key)

Fetches from RSS feeds (NPR, TechCrunch, Yahoo, CNBC, etc.) and saves to the database:

```bash
python scripts/pull_data.py
```

Uses `PULL_LIMIT` and `MAX_PER_FEED` from config (default 300 total, 10 per feed).

### 2. Run sentiment on all articles in the DB

Scores every article with FinBERT (or VADER if `SENTIMENT_MODEL=vader`) and updates the database:

```bash
python scripts/run_sentiment.py
```

Prints a summary: positive/negative/neutral counts and sample headlines.

### 3. Pull news for a specific company and run sentiment

**Best results:** set `EVENT_REGISTRY_API_KEY` in `.env` (free key at [newsapi.ai](https://newsapi.ai)).

**Zillow (ZG):**
```bash
python scripts/pull_zillow_and_analyze.py
```
Fetches Zillow articles, saves them, runs FinBERT sentiment, and prints the Zillow sentiment summary.

**Any other company/ticker (e.g. PayPal, Apple):**
```bash
python scripts/pull_ticker_and_analyze.py PayPal PYPL
python scripts/pull_ticker_and_analyze.py Apple AAPL
```
Same flow: fetch company-specific news → save → run sentiment → print summary.

### 4. Test that APIs work

```bash
python scripts/test_api_calls.py
```
Checks RSS (and Event Registry if `EVENT_REGISTRY_API_KEY` is set).

### 5. Optional: stock prices (for correlation)

Requires `pip install yfinance`. Fetch recent prices for a ticker:

```bash
python scripts/fetch_prices.py AAPL 3mo
```

In code: `from src.data.stock_prices import get_historical_prices; get_historical_prices("AAPL", period="3mo")`.

### 6. Overlay sentiment and price

Plot close price (left y-axis) and daily average news sentiment (right y-axis) on one chart. Requires `matplotlib` and `pandas`; uses articles already in the DB for that ticker.

```bash
python scripts/overlay_sentiment_price.py AAPL 3mo
python scripts/overlay_sentiment_price.py PYPL 1mo --out chart.png
```

### 7. Web UI (visualize + enter ticker)

Run the FastAPI app and open the dashboard in your browser: enter a ticker, pick a period, and see sentiment summary plus price/sentiment overlay chart.

From the project root:

```bash
uvicorn src.api.main:app --reload
```

Then open **http://127.0.0.1:8000**. The UI uses the same data as the overlay script (DB + yfinance); pull news and run sentiment for a ticker first (e.g. `pull_ticker_and_analyze.py Company TICKER`) for sentiment to appear.

---

**Typical workflow:** Set `EVENT_REGISTRY_API_KEY` in `.env` → run `pull_zillow_and_analyze.py` or `pull_ticker_and_analyze.py COMPANY TICKER` → inspect the printed sentiment summary. Data is stored in `news_sentiment.db` (SQLite by default).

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

## License

MIT
