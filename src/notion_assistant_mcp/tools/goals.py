"""Goal query tools for Notion MCP server."""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from ..models.inputs import QueryGoalsInput
from ..models.notion_types import Goal
from ..services.notion_client import NotionService
from ..utils.formatters import format_goals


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

        if response.get("has_more"):
            output += f"\n\n_cursor: `{response.get('next_cursor')}`_"

        return output


def _parse_goal(page: dict[str, Any]) -> Goal:
    """Parse Notion page to Goal model."""
    props = page.get("properties", {})

    title_prop = props.get("Name", {}).get("title", [])
    name = title_prop[0].get("plain_text", "") if title_prop else "Untitled"

    desc_prop = props.get("Description", {}).get("rich_text", [])
    description = desc_prop[0].get("plain_text", "") if desc_prop else ""

    progress_prop = props.get("Progress", {})
    if "rollup" in progress_prop:
        progress = progress_prop["rollup"].get("number", 0) or 0
    elif "number" in progress_prop:
        progress = progress_prop["number"] or 0
    else:
        progress = 0

    project_rel = props.get("Projects", {}).get("relation", [])
    project_ids = [r.get("id") for r in project_rel if r.get("id")]

    return Goal(
        id=page["id"],
        name=name,
        description=description,
        progress=float(progress) * 100 if progress <= 1 else float(progress),
        project_ids=project_ids,
        url=page.get("url", ""),
    )
