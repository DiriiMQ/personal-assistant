"""Rate limiting for Notion API (3 req/s, 1-2s write delay)."""
from __future__ import annotations

import asyncio
from collections import deque
from time import monotonic
from typing import Any, Literal

RequestType = Literal["read", "write"]


class RateLimiter:
    """Token bucket rate limiter with write throttling."""

    def __init__(
        self,
        requests_per_second: float = 3.0,
        write_delay: float = 1.5,
    ) -> None:
        self._rate = requests_per_second
        self._write_delay = write_delay
        self._tokens = requests_per_second
        self._last_refill = monotonic()
        self._last_write = 0.0
        self._lock = asyncio.Lock()
        self._request_times: deque[float] = deque(maxlen=100)

    async def acquire(self, request_type: RequestType = "read") -> None:
        """Wait until request is allowed."""
        async with self._lock:
            await self._refill_tokens()

            # Extra delay for writes
            if request_type == "write":
                elapsed = monotonic() - self._last_write
                if elapsed < self._write_delay:
                    await asyncio.sleep(self._write_delay - elapsed)

            # Wait for token
            while self._tokens < 1:
                await asyncio.sleep(0.1)
                await self._refill_tokens()

            self._tokens -= 1
            if request_type == "write":
                self._last_write = monotonic()
            self._request_times.append(monotonic())

    async def _refill_tokens(self) -> None:
        """Refill tokens based on elapsed time."""
        now = monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(self._rate, self._tokens + elapsed * self._rate)
        self._last_refill = now

    async def handle_rate_limit(self, retry_after: float = 1.0) -> None:
        """Handle 429 response with exponential backoff."""
        await asyncio.sleep(retry_after)

    @property
    def stats(self) -> dict[str, Any]:
        """Current limiter statistics."""
        return {
            "tokens_available": self._tokens,
            "requests_last_minute": len([
                t for t in self._request_times
                if monotonic() - t < 60
            ]),
        }
