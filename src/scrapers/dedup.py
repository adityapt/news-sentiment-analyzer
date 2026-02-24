"""URL normalization and duplicate detection for scraped articles."""
import re
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse


def normalize_url(url: str) -> str:
    """Canonicalize URL for deduplication: strip tracking params, lowercase host, sort query."""
    if not url or not url.strip():
        return ""
    try:
        parsed = urlparse(url.strip())
        scheme = parsed.scheme.lower() or "https"
        netloc = parsed.netloc.lower()
        path = parsed.path.rstrip("/") or "/"
        # Drop common tracking and redundant query params
        drop_params = {
            "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
            "fbclid", "gclid", "ref", "source", "mc_cid", "mc_eid", "_ga",
        }
        if parsed.query:
            q = parse_qs(parsed.query, keep_blank_values=False)
            q = {k: v[0] if len(v) == 1 else v for k, v in q.items() if k.lower() not in drop_params}
            query = urlencode(sorted(q.items()))
        else:
            query = ""
        return urlunparse((scheme, netloc, path, parsed.params, query, ""))
    except Exception:
        return url.strip()


def canonical_url_set(urls: list[str]) -> set[str]:
    """Return a set of canonical URLs from a list."""
    return {normalize_url(u) for u in urls if u}


def is_duplicate_url(url: str, seen: set[str]) -> bool:
    """Return True if url (after normalization) is in the seen set."""
    return normalize_url(url) in seen
