from collections import defaultdict, deque
from datetime import UTC, datetime
import threading
import time

from fastapi import HTTPException, Request

from app.core.config import get_settings


class RateLimiter:
    """In-memory per-IP sliding-window and daily global request cap."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._ip_hits: dict[str, deque[float]] = defaultdict(deque)
        self._daily_date: str = ""
        self._daily_count: int = 0

    def reset(self) -> None:
        with self._lock:
            self._ip_hits.clear()
            self._daily_date = ""
            self._daily_count = 0

    def check_and_increment(self, client_ip: str) -> None:
        settings = get_settings()
        now = time.monotonic()
        today = datetime.now(UTC).date().isoformat()

        with self._lock:
            if self._daily_date != today:
                self._daily_date = today
                self._daily_count = 0

            if self._daily_count >= settings.DAILY_GLOBAL_LLM_CAP:
                raise HTTPException(
                    status_code=429,
                    detail=(
                        f"Daily global AI request cap ({settings.DAILY_GLOBAL_LLM_CAP}) "
                        "reached. Please try again tomorrow."
                    ),
                )

            window = self._ip_hits[client_ip]
            cutoff = now - 60.0
            while window and window[0] < cutoff:
                window.popleft()

            if len(window) >= settings.RATE_LIMIT_PER_IP_PER_MINUTE:
                raise HTTPException(
                    status_code=429,
                    detail=(
                        f"Rate limit exceeded: max {settings.RATE_LIMIT_PER_IP_PER_MINUTE} "
                        "AI requests per minute per IP."
                    ),
                )

            window.append(now)
            self._daily_count += 1


rate_limiter = RateLimiter()


def reset_rate_limiter() -> None:
    """Reset in-memory rate-limit counters (intended for tests)."""
    rate_limiter.reset()


def enforce_llm_rate_limit(request: Request) -> None:
    """FastAPI dependency enforcing per-IP and daily global LLM request limits."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        client_ip = forwarded.split(",")[0].strip()
    elif request.client:
        client_ip = request.client.host
    else:
        client_ip = "unknown"

    rate_limiter.check_and_increment(client_ip)
