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
- Scheduled scraping via Celery (optional)

## License

MIT
