"""Tests for Notion client wrapper."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from notion_client.errors import APIErrorCode, APIResponseError

from notion_assistant_mcp.services.notion_client import NotionService


@pytest.fixture
def notion_service():
    """Create NotionService with test config."""
    with patch.dict(
        "os.environ",
        {
            "NOTION_API_KEY": "test_key",
            "NOTION_TASKS_DB_ID": "test_tasks_db",
        },
    ):
        return NotionService()


@pytest.mark.asyncio
async def test_connect_success(notion_service):
    """Connect should initialize client."""
    await notion_service.connect()
    assert notion_service._client is not None
    await notion_service.close()


@pytest.mark.asyncio
async def test_connect_no_key():
    """Connect without key should raise."""
    service = NotionService(api_key="")
    with pytest.raises(ValueError, match="NOTION_API_KEY required"):
        await service.connect()


@pytest.mark.asyncio
async def test_query_database(notion_service, mock_notion_client):
    """Query should call client with correct params."""
    notion_service._client = mock_notion_client
    mock_notion_client.databases.query.return_value = {"results": [], "has_more": False}

    result = await notion_service.query_database(
        database_id="test_db",
        filter_obj={"property": "Status", "select": {"equals": "Done"}},
        page_size=10,
    )

    mock_notion_client.databases.query.assert_called_once()
    assert result["results"] == []


@pytest.mark.asyncio
async def test_retry_on_rate_limit(notion_service, mock_notion_client):
    """Should retry on 429 with backoff."""
    notion_service._client = mock_notion_client

    rate_limit_error = APIResponseError(
        MagicMock(status_code=429, headers={"Retry-After": "1"}),
        message="Rate limited",
        code=APIErrorCode.RateLimited,
    )
    mock_notion_client.databases.query.side_effect = [
        rate_limit_error,
        {"results": [{"id": "123"}], "has_more": False},
    ]

    result = await notion_service.query_database("test_db")

    assert len(result["results"]) == 1
    assert mock_notion_client.databases.query.call_count == 2
