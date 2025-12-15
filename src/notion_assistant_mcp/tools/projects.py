"""Project query tools for Notion MCP server."""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from ..models.inputs import QueryProjectsInput
from ..models.notion_types import Project
from ..services.notion_client import NotionService
from ..utils.formatters import format_projects


def register_project_tools(mcp: FastMCP, notion: NotionService) -> None:
    """Register project-related tools."""

    @mcp.tool()
    async def notion_query_projects(
        status: str | None = None,
        limit: int = 20,
        cursor: str | None = None,
        format: str = "markdown",
    ) -> str:
        """Query projects with optional status filter.

        Args:
            status: Filter by status (Planning, Active, On Hold, Completed, Archived)
            limit: Max results (1-100, default 20)
            cursor: Pagination cursor
            format: Output format (markdown or json)
        """
        inp = QueryProjectsInput(status=status, limit=limit, cursor=cursor, format=format)

        if not notion.projects_db:
            raise ToolError("NOTION_PROJECTS_DB_ID not configured")

        filter_obj = None
        if inp.status:
            filter_obj = {"property": "Status", "select": {"equals": inp.status}}

        response = await notion.query_database(
            notion.projects_db,
            filter_obj=filter_obj,
            sorts=[{"property": "Name", "direction": "ascending"}],
            page_size=inp.limit,
            cursor=inp.cursor,
        )

        projects = [_parse_project(page) for page in response.get("results", [])]
        output = format_projects(projects, inp.format)

        if response.get("has_more"):
            output += f"\n\n_cursor: `{response.get('next_cursor')}`_"

        return output


def _parse_project(page: dict[str, Any]) -> Project:
    """Parse Notion page to Project model."""
    props = page.get("properties", {})

    title_prop = props.get("Name", {}).get("title", [])
    name = title_prop[0].get("plain_text", "") if title_prop else "Untitled"

    status = props.get("Status", {}).get("select", {}).get("name", "Planning")
    desc_prop = props.get("Description", {}).get("rich_text", [])
    description = desc_prop[0].get("plain_text", "") if desc_prop else ""

    task_rollup = props.get("Task Count", {}).get("rollup", {})
    task_count = task_rollup.get("number", 0) or 0

    goal_rel = props.get("Goal", {}).get("relation", [])
    goal_id = goal_rel[0].get("id") if goal_rel else None

    return Project(
        id=page["id"],
        name=name,
        status=status,
        description=description,
        goal_id=goal_id,
        task_count=int(task_count),
        url=page.get("url", ""),
    )
