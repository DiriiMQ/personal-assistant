"""Tests for planning tools."""
from datetime import date
from unittest.mock import AsyncMock

import pytest
from mcp.server.fastmcp import FastMCP

from notion_assistant_mcp.services.notion_client import NotionService
from notion_assistant_mcp.tools.planning import register_planning_tools


@pytest.fixture
def planning_server():
    """Server with planning tools."""
    server = FastMCP("test")
    notion = AsyncMock(spec=NotionService)
    notion.tasks_db = "test_tasks_db"
    notion.projects_db = "test_projects_db"
    notion.goals_db = "test_goals_db"
    register_planning_tools(server, notion)
    return server, notion


@pytest.mark.asyncio
async def test_daily_plan_top_3(planning_server):
    """Daily plan should show top 3 priorities."""
    server, notion = planning_server

    notion.query_database.return_value = {
        "results": [
            {
                "id": f"task-{i}",
                "properties": {
                    "Name": {"title": [{"plain_text": f"Task {i}"}]},
                    "Status": {"select": {"name": "In Progress"}},
                    "Priority": {"select": {"name": "High" if i < 2 else "Medium"}},
                    "Due": {"date": {"start": date.today().isoformat()}},
                },
            }
            for i in range(5)
        ],
        "has_more": False,
    }

    result = await server.call_tool("notion_generate_daily_plan", {})

    assert "Top Priorities" in str(result)
    assert "Task 0" in str(result)
    assert "Task 1" in str(result)
    assert "Task 2" in str(result)


@pytest.mark.asyncio
async def test_detect_issues_task_overload(planning_server):
    """Should detect task overload >15."""
    server, notion = planning_server

    notion.query_database.return_value = {
        "results": [
            {
                "id": f"task-{i}",
                "properties": {
                    "Name": {"title": [{"plain_text": f"Task {i}"}]},
                },
            }
            for i in range(20)
        ],
        "has_more": False,
    }

    result = await server.call_tool("notion_detect_issues", {})

    assert "overload" in str(result).lower()
    assert "20" in str(result)


@pytest.mark.asyncio
async def test_weekly_review_completion_rate(planning_server):
    """Weekly review should calculate completion rate."""
    server, notion = planning_server

    notion.query_database.side_effect = [
        {
            "results": [
                {
                    "id": f"c-{i}",
                    "properties": {"Name": {"title": [{"plain_text": f"Completed {i}"}]}},
                }
                for i in range(7)
            ],
            "has_more": False,
        },
        {
            "results": [
                {
                    "id": f"m-{i}",
                    "properties": {
                        "Name": {"title": [{"plain_text": f"Missed {i}"}]},
                        "Status": {"select": {"name": "In Progress"}},
                    },
                }
                for i in range(3)
            ],
            "has_more": False,
        },
        {"results": [], "has_more": False},
    ]

    result = await server.call_tool("notion_weekly_review", {})

    assert "70%" in str(result)
    assert "Completed (7)" in str(result)
    assert "Missed/Incomplete (3)" in str(result)
