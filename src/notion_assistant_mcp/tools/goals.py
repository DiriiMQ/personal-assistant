"""Goal query tools for Notion MCP server."""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from ..models.inputs import QueryGoalsInput
from ..models.notion_types import Goal
from ..services.notion_client import NotionService
from ..utils.formatters import format_goals
from ..utils.notion_property_helpers import (
    get_title, get_rich_text, get_relation_ids, get_number,
    format_pagination_footer,
)


def register_goal_tools(mcp: FastMCP, notion: NotionService) -> None:
    """Register goal-related tools."""

    @mcp.tool()
    async def notion_query_goals(
        limit: int = 20,
        cursor: str | None = None,
        format: str = "markdown",
    ) -> str:
        """Query goals with progress information.

        Args:
            limit: Max results (1-100, default 20)
            cursor: Pagination cursor
            format: Output format (markdown or json)
        """
        inp = QueryGoalsInput(limit=limit, cursor=cursor, format=format)

        if not notion.goals_db:
            raise ToolError("NOTION_GOALS_DB_ID not configured")

        response = await notion.query_database(
            notion.goals_db,
            sorts=[{"property": "Progress", "direction": "descending"}],
            page_size=inp.limit,
            cursor=inp.cursor,
        )

        goals = [_parse_goal(page) for page in response.get("results", [])]
        output = format_goals(goals, inp.format)
        output += format_pagination_footer(response)
        return output


def _parse_goal(page: dict[str, Any]) -> Goal:
    """Parse Notion page to Goal model."""
    props = page.get("properties", {})
    progress = get_number(props, "Progress")
    return Goal(
        id=page["id"],
        name=get_title(props),
        description=get_rich_text(props, "Description"),
        progress=float(progress) * 100 if progress <= 1 else float(progress),
        project_ids=get_relation_ids(props, "Projects"),
        url=page.get("url", ""),
    )
