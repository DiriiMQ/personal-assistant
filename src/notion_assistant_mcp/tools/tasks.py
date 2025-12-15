"""Task CRUD tools for Notion MCP server."""
from __future__ import annotations

from datetime import date
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from ..models.inputs import CreateTaskInput, QueryTasksInput, UpdateTaskInput
from ..models.notion_types import Task
from ..services.notion_client import NotionService
from ..utils.formatters import format_tasks


def register_task_tools(mcp: FastMCP, notion: NotionService) -> None:
    """Register all task-related tools."""

    @mcp.tool()
    async def notion_query_tasks(
        status: str | None = None,
        priority: str | None = None,
        due_before: str | None = None,
        due_after: str | None = None,
        project_id: str | None = None,
        limit: int = 20,
        cursor: str | None = None,
        format: str = "markdown",
    ) -> str:
        """Query tasks with filters for status, priority, due date, and project.

        Args:
            status: Filter by status (Not Started, In Progress, Blocked, Done, Cancelled)
            priority: Filter by priority (Low, Medium, High, Urgent)
            due_before: Due on or before this date (YYYY-MM-DD)
            due_after: Due on or after this date (YYYY-MM-DD)
            project_id: Filter by linked project ID
            limit: Max results (1-100, default 20)
            cursor: Pagination cursor for next page
            format: Output format (markdown or json)
        """
        inp = QueryTasksInput(
            status=status,
            priority=priority,
            due_before=date.fromisoformat(due_before) if due_before else None,
            due_after=date.fromisoformat(due_after) if due_after else None,
            project_id=project_id,
            limit=limit,
            cursor=cursor,
            format=format,
        )

        if not notion.tasks_db:
            raise ToolError("NOTION_TASKS_DB_ID not configured")

        filter_obj = _build_task_filter(inp)
        response = await notion.query_database(
            notion.tasks_db,
            filter_obj=filter_obj,
            sorts=[{"property": "Due", "direction": "ascending"}],
            page_size=inp.limit,
            cursor=inp.cursor,
        )

        tasks = [_parse_task(page) for page in response.get("results", [])]
        output = format_tasks(tasks, inp.format)

        if response.get("has_more"):
            next_cursor = response.get("next_cursor", "")
            output += f"\n\n_More results available. cursor: `{next_cursor}`_"

        return output

    @mcp.tool()
    async def notion_create_task(
        name: str,
        status: str = "Not Started",
        priority: str = "Medium",
        due_date: str | None = None,
        project_id: str | None = None,
    ) -> str:
        """Create a new task in Notion.

        Args:
            name: Task name (required, max 200 chars)
            status: Initial status (default: Not Started)
            priority: Priority level (default: Medium)
            due_date: Due date (YYYY-MM-DD)
            project_id: Link to project ID
        """
        inp = CreateTaskInput(
            name=name,
            status=status,
            priority=priority,
            due_date=date.fromisoformat(due_date) if due_date else None,
            project_id=project_id,
        )

        if not notion.tasks_db:
            raise ToolError("NOTION_TASKS_DB_ID not configured")

        properties = _build_task_properties(inp)
        result = await notion.create_page(notion.tasks_db, properties)

        task = _parse_task(result)
        return f"Created task: **{task.name}** (ID: `{task.id}`)"

    @mcp.tool()
    async def notion_update_task(
        task_id: str,
        name: str | None = None,
        status: str | None = None,
        priority: str | None = None,
        due_date: str | None = None,
        project_id: str | None = None,
    ) -> str:
        """Update an existing task.

        Args:
            task_id: Task ID to update (required)
            name: New task name
            status: New status
            priority: New priority
            due_date: New due date (YYYY-MM-DD)
            project_id: New project link
        """
        inp = UpdateTaskInput(
            task_id=task_id,
            name=name,
            status=status,
            priority=priority,
            due_date=date.fromisoformat(due_date) if due_date else None,
            project_id=project_id,
        )

        properties = _build_update_properties(inp)
        if not properties:
            raise ToolError("No fields to update provided")

        result = await notion.update_page(inp.task_id, properties)
        task = _parse_task(result)
        return f"Updated task: **{task.name}** [{task.status}]"

    @mcp.tool()
    async def notion_delete_task(task_id: str) -> str:
        """Delete a task by ID.

        Args:
            task_id: Task ID to delete (required)
        """
        await notion.delete_page(task_id)
        return f"Deleted task: `{task_id}`"


def _build_task_filter(inp: QueryTasksInput) -> dict[str, Any] | None:
    """Build Notion filter object from input."""
    conditions: list[dict[str, Any]] = []

    if inp.status:
        conditions.append({"property": "Status", "select": {"equals": inp.status}})
    if inp.priority:
        conditions.append({"property": "Priority", "select": {"equals": inp.priority}})
    if inp.due_before:
        conditions.append(
            {"property": "Due", "date": {"on_or_before": inp.due_before.isoformat()}}
        )
    if inp.due_after:
        conditions.append(
            {"property": "Due", "date": {"on_or_after": inp.due_after.isoformat()}}
        )
    if inp.project_id:
        conditions.append(
            {"property": "Project", "relation": {"contains": inp.project_id}}
        )

    if not conditions:
        return None
    if len(conditions) == 1:
        return conditions[0]
    return {"and": conditions}


def _build_task_properties(inp: CreateTaskInput) -> dict[str, Any]:
    """Build Notion properties for task creation."""
    props: dict[str, Any] = {
        "Name": {"title": [{"text": {"content": inp.name}}]},
        "Status": {"select": {"name": inp.status}},
        "Priority": {"select": {"name": inp.priority}},
    }
    if inp.due_date:
        props["Due"] = {"date": {"start": inp.due_date.isoformat()}}
    if inp.project_id:
        props["Project"] = {"relation": [{"id": inp.project_id}]}
    return props


def _build_update_properties(inp: UpdateTaskInput) -> dict[str, Any]:
    """Build Notion properties for task update."""
    props: dict[str, Any] = {}
    if inp.name:
        props["Name"] = {"title": [{"text": {"content": inp.name}}]}
    if inp.status:
        props["Status"] = {"select": {"name": inp.status}}
    if inp.priority:
        props["Priority"] = {"select": {"name": inp.priority}}
    if inp.due_date:
        props["Due"] = {"date": {"start": inp.due_date.isoformat()}}
    if inp.project_id:
        props["Project"] = {"relation": [{"id": inp.project_id}]}
    return props


def _parse_task(page: dict[str, Any]) -> Task:
    """Parse Notion page to Task model."""
    props = page.get("properties", {})

    title_prop = props.get("Name", {}).get("title", [])
    name = title_prop[0].get("plain_text", "") if title_prop else "Untitled"

    status = props.get("Status", {}).get("select", {}).get("name", "Not Started")
    priority = props.get("Priority", {}).get("select", {}).get("name", "Medium")

    due_obj = props.get("Due", {}).get("date")
    due_date = (
        date.fromisoformat(due_obj["start"]) if due_obj and due_obj.get("start") else None
    )

    project_rel = props.get("Project", {}).get("relation", [])
    project_id = project_rel[0].get("id") if project_rel else None

    return Task(
        id=page["id"],
        name=name,
        status=status,
        priority=priority,
        due_date=due_date,
        project_id=project_id,
        url=page.get("url", ""),
    )
