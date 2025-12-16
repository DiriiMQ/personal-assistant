"""Project query tools for Notion MCP server."""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from ..models.inputs import QueryProjectsInput
from ..models.notion_types import Project
from ..services.notion_client import NotionService
from ..utils.formatters import format_projects
from ..utils.notion_property_helpers import (
    get_title, get_select, get_rich_text, get_relation_id, get_number,
    format_pagination_footer,
)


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
        output += format_pagination_footer(response)
        return output


def _parse_project(page: dict[str, Any]) -> Project:
    """Parse Notion page to Project model."""
    props = page.get("properties", {})
    return Project(
        id=page["id"],
        name=get_title(props),
        status=get_select(props, "Status", "Planning"),
        description=get_rich_text(props, "Description"),
        goal_id=get_relation_id(props, "Goal"),
        task_count=int(get_number(props, "Task Count")),
        url=page.get("url", ""),
    )
