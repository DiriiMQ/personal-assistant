"""Tests for task tools."""
from unittest.mock import AsyncMock

import pytest
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from notion_assistant_mcp.services.notion_client import NotionService
from notion_assistant_mcp.tools.tasks import register_task_tools


@pytest.fixture
def mcp_server():
    """Create test MCP server."""
    return FastMCP("test")


@pytest.fixture
def mock_notion():
    """Create mock NotionService."""
    service = AsyncMock(spec=NotionService)
    service.tasks_db = "test_tasks_db"
    return service


@pytest.fixture
def registered_server(mcp_server, mock_notion):
    """Server with task tools registered."""
    register_task_tools(mcp_server, mock_notion)
    return mcp_server, mock_notion


@pytest.mark.asyncio
async def test_query_tasks_returns_formatted(registered_server, sample_task):
    """Query should return formatted markdown."""
    server, notion = registered_server
    notion.query_database.return_value = {
        "results": [sample_task],
        "has_more": False,
    }

    result = await server.call_tool("notion_query_tasks", {"status": "In Progress"})

    assert "Test Task" in str(result)
    assert "In Progress" in str(result)


@pytest.mark.asyncio
async def test_query_tasks_no_db_raises(mcp_server):
    """Query without DB config should raise ToolError."""
    notion = AsyncMock(spec=NotionService)
    notion.tasks_db = ""
    register_task_tools(mcp_server, notion)

    with pytest.raises(ToolError, match="NOTION_TASKS_DB_ID not configured"):
        await mcp_server.call_tool("notion_query_tasks", {})


@pytest.mark.asyncio
async def test_create_task_success(registered_server):
    """Create task should return success message."""
    server, notion = registered_server
    notion.create_page.return_value = {
        "id": "new-task-123",
        "properties": {
            "Name": {"title": [{"plain_text": "New Task"}]},
            "Status": {"select": {"name": "Not Started"}},
            "Priority": {"select": {"name": "High"}},
        },
    }

    result = await server.call_tool(
        "notion_create_task",
        {
            "name": "New Task",
            "priority": "High",
        },
    )

    assert "Created task" in str(result)
    assert "New Task" in str(result)
    notion.create_page.assert_called_once()


@pytest.mark.asyncio
async def test_update_task_no_fields_raises(registered_server):
    """Update with no fields should raise ToolError."""
    server, notion = registered_server

    with pytest.raises(ToolError, match="No fields to update"):
        await server.call_tool("notion_update_task", {"task_id": "123"})
