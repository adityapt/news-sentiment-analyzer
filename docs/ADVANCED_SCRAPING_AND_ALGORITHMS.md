# Advanced Data Scraping & Algorithms

## Advanced Scraping

| Technique | Purpose |
|-----------|--------|
| **Full-text extraction** | Trafilatura / Readability to get main article body from HTML (not just title + meta). Better for sentiment and NER. |
| **Rate limiting & backoff** | Per-domain rate limits, exponential backoff, retries with jitter to avoid blocks and be polite. |
| **URL normalization** | Same article from different URLs (tracking params, redirects) → one canonical URL for dedup. |
| **Near-duplicate detection** | MinHash/LSH or SimHash so we don’t store the same story from multiple outlets. |
| **Scheduled / incremental** | Celery or APScheduler to run scrapers on a schedule and only fetch new items where possible. |
| **Optional browser** | Playwright for JS-heavy or anti-bot sites when needed. |

## Advanced Data Algorithms

| Algorithm | Purpose |
|-----------|--------|
| **Ticker NER** | Extract stock symbols from text (regex + optional NER model) so we can tag articles and aggregate by ticker. |
| **Sentiment model** | FinBERT (or other transformer) for financial sentiment (positive/negative/neutral + score). |
| **Rolling sentiment** | Daily/rolling-window sentiment by ticker or globally for trend and correlation. |
| **Anomaly detection** | Z-score, IQR, or Isolation Forest on sentiment time series to trigger “sentiment shift” alerts. |
| **Correlation with returns** | When price data exists: correlate sentiment changes with next-day or same-day returns. |
| **Embedding dedup** | Optional: embed titles, cluster or threshold similarity to merge near-duplicates. |

## Where It Lives in the Repo

- **Scraping:** `src/scrapers/` — fetcher (trafilatura + rate limit), dedup, existing NewsAPI/RSS.
- **Algorithms:** `src/algorithms/` — ticker extraction, sentiment pipeline, anomaly detection, aggregation.
- **Config:** `config/settings.py` — rate limits, feature flags (e.g. use_browser, use_minhash).
