"""Pytest configuration and shared fixtures."""
import asyncio
from collections.abc import Generator
from unittest.mock import AsyncMock

import pytest


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_notion_client() -> AsyncMock:
    """Mock Notion async client."""
    client = AsyncMock()
    client.databases = AsyncMock()
    client.pages = AsyncMock()
    client.blocks = AsyncMock()
    return client


@pytest.fixture
def sample_task() -> dict:
    """Sample task data for testing."""
    return {
        "id": "task-123",
        "properties": {
            "Name": {"title": [{"plain_text": "Test Task"}]},
            "Status": {"select": {"name": "In Progress"}},
            "Priority": {"select": {"name": "High"}},
            "Due": {"date": {"start": "2025-12-15"}},
        },
    }


@pytest.fixture
def sample_project() -> dict:
    """Sample project data for testing."""
    return {
        "id": "proj-456",
        "properties": {
            "Name": {"title": [{"plain_text": "Test Project"}]},
            "Status": {"select": {"name": "Active"}},
            "Timeline": {"date": {"start": "2025-01-01", "end": "2025-03-31"}},
        },
    }
