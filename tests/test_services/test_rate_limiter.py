"""Tests for rate limiter."""
import asyncio
from time import monotonic

import pytest

from notion_assistant_mcp.services.rate_limiter import RateLimiter


@pytest.mark.asyncio
async def test_acquire_single_request():
    """Single request should pass immediately."""
    limiter = RateLimiter(requests_per_second=3.0)
    start = monotonic()
    await limiter.acquire("read")
    elapsed = monotonic() - start
    assert elapsed < 0.1


@pytest.mark.asyncio
async def test_write_delay():
    """Write requests should have delay between them."""
    limiter = RateLimiter(requests_per_second=10.0, write_delay=0.5)

    await limiter.acquire("write")
    start = monotonic()
    await limiter.acquire("write")
    elapsed = monotonic() - start

    assert elapsed >= 0.4


@pytest.mark.asyncio
async def test_stats_tracking():
    """Stats should track recent requests."""
    limiter = RateLimiter(requests_per_second=10.0)

    await limiter.acquire("read")
    await limiter.acquire("read")

    stats = limiter.stats
    assert stats["requests_last_minute"] == 2
    assert stats["tokens_available"] <= 10.0
