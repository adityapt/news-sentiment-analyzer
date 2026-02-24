"""Extract stock ticker symbols from text using regex and optional blocklist."""
import re
from typing import Optional

# Common false positives: words that match ticker pattern but are not tickers
STOPWORDS = frozenset({
    "a", "i", "it", "we", "us", "so", "as", "at", "be", "by", "do", "go", "he",
    "if", "in", "is", "me", "my", "no", "of", "on", "or", "to", "up", "an", "am",
    "id", "ceo", "cfo", "ipo", "etf", "sec", "fed", "usa", "uk", "eu", "ai", "it",
    "tv", "pc", "hr", "pm", "ad", "dd", "ed", "ie", "ii", "iii", "iv", "vi",
    "re", "er", "mr", "ms", "vs", "rs", "ts", "os", "io", "ga", "ma", "pa",
    "ny", "la", "dc", "dj", "nyc", "nasdaq", "nyse", "rss", "api", "url",
})


def _build_ticker_pattern() -> re.Pattern:
    # 1–5 uppercase letters, optionally with a dot (e.g. BRK.B), word boundaries
    return re.compile(
        r"\b([A-Z]{1,5}(?:\.[A-Z])?)\b",
        re.IGNORECASE,
    )


_TICKER_PATTERN = _build_ticker_pattern()


def extract_tickers(
    text: str,
    *,
    blocklist: Optional[set[str]] = None,
    max_length: int = 5,
    require_uppercase: bool = False,
) -> list[str]:
    """
    Extract candidate stock tickers from text using regex.
    Filters by blocklist (stopwords), length, and optional case.
    """
    if not text or not text.strip():
        return []
    blocklist = blocklist or STOPWORDS
    seen: set[str] = set()
    result: list[str] = []

    for m in _TICKER_PATTERN.finditer(text):
        raw = m.group(1)
        # Normalize: uppercase for comparison
        key = raw.upper()
        if key in seen:
            continue
        if len(key) > max_length:
            continue
        if key in blocklist:
            continue
        if require_uppercase and raw != raw.upper():
            continue
        seen.add(key)
        result.append(raw)

    return result
