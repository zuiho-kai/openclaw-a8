import time
from collections import defaultdict
from fastapi import HTTPException, Request


class RateLimiter:
    """Simple in-memory rate limiter using sliding window."""

    def __init__(self, max_calls: int, window_seconds: int):
        self.max_calls = max_calls
        self.window = window_seconds
        self._hits: dict[str, list[float]] = defaultdict(list)

    def _clean(self, key: str, now: float):
        cutoff = now - self.window
        self._hits[key] = [t for t in self._hits[key] if t > cutoff]

    def check(self, key: str):
        now = time.monotonic()
        self._clean(key, now)
        if len(self._hits[key]) >= self.max_calls:
            raise HTTPException(status_code=429, detail="Too many requests")
        self._hits[key].append(now)


register_limiter = RateLimiter(max_calls=5, window_seconds=60)
login_limiter = RateLimiter(max_calls=10, window_seconds=60)


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
