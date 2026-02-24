"""Rate limiting and backoff for polite, robust scraping."""
import random
import time
from collections import defaultdict
from threading import Lock
from urllib.parse import urlparse


class RateLimiter:
    """Per-domain rate limiter with optional exponential backoff on errors."""

    def __init__(
        self,
        requests_per_second: float = 1.0,
        min_delay: float = 0.5,
        max_delay: float = 60.0,
        backoff_base: float = 2.0,
    ):
        self.requests_per_second = requests_per_second
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.backoff_base = backoff_base
        self._last_request: dict[str, float] = defaultdict(float)
        self._backoff_until: dict[str, float] = defaultdict(float)
        self._lock = Lock()

    def _domain(self, url: str) -> str:
        try:
            return urlparse(url).netloc or "default"
        except Exception:
            return "default"

    def wait_before(self, url: str) -> None:
        """Call before issuing a request to this URL."""
        domain = self._domain(url)
        with self._lock:
            now = time.monotonic()
            backoff = self._backoff_until.get(domain, 0)
            if backoff > now:
                time.sleep(backoff - now)
                now = time.monotonic()
            last = self._last_request[domain]
            delay = 1.0 / self.requests_per_second - (now - last)
            if delay > 0:
                time.sleep(delay)
            self._last_request[domain] = time.monotonic()

    def record_error(self, url: str) -> None:
        """Call after a failed request to apply exponential backoff for this domain."""
        domain = self._domain(url)
        with self._lock:
            current = self._backoff_until.get(domain, 0)
            now = time.monotonic()
            if current <= now:
                next_delay = self.min_delay
            else:
                next_delay = min(
                    (current - now) * self.backoff_base,
                    self.max_delay,
                )
            next_delay = min(max(next_delay, self.min_delay), self.max_delay)
            self._backoff_until[domain] = now + next_delay + random.uniform(0, 1)
