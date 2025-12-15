"""Planning and intelligence tools for Notion MCP server."""
from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from ..models.inputs import DailyPlanInput, DetectIssuesInput, WeeklyReviewInput
from ..services.notion_client import NotionService


def register_planning_tools(mcp: FastMCP, notion: NotionService) -> None:
    """Register planning-related tools."""

    @mcp.tool()
    async def notion_generate_daily_plan(
        target_date: str | None = None,
        format: str = "markdown",
    ) -> str:
        """Generate daily plan with top 3 priorities and energy scheduling.

        Args:
            target_date: Date to plan (YYYY-MM-DD, default: today)
            format: Output format (markdown or json)
        """
        inp = DailyPlanInput(
            target_date=date.fromisoformat(target_date) if target_date else None,
            format=format,
        )
        plan_date = inp.target_date or date.today()

        if not notion.tasks_db:
            raise ToolError("NOTION_TASKS_DB_ID not configured")

        filter_obj = {
            "and": [
                {"property": "Due", "date": {"on_or_before": plan_date.isoformat()}},
                {"property": "Status", "select": {"does_not_equal": "Done"}},
                {"property": "Status", "select": {"does_not_equal": "Cancelled"}},
            ]
        }

        response = await notion.query_database(
            notion.tasks_db,
            filter_obj=filter_obj,
            sorts=[
                {"property": "Priority", "direction": "descending"},
                {"property": "Due", "direction": "ascending"},
            ],
            page_size=50,
        )

        tasks = [_parse_task_light(p) for p in response.get("results", [])]

        if inp.format == "json":
            return _format_daily_plan_json(plan_date, tasks)
        return _format_daily_plan_md(plan_date, tasks)

    @mcp.tool()
    async def notion_weekly_review(
        week_start: str | None = None,
        format: str = "markdown",
    ) -> str:
        """Generate weekly review: completed vs planned, bottlenecks.

        Args:
            week_start: Start of week (YYYY-MM-DD, default: last Monday)
            format: Output format (markdown or json)
        """
        inp = WeeklyReviewInput(
            week_start=date.fromisoformat(week_start) if week_start else None,
            format=format,
        )

        today = date.today()
        if inp.week_start:
            start = inp.week_start
        else:
            start = today - timedelta(days=today.weekday())
            if start == today:
                start -= timedelta(days=7)

        end = start + timedelta(days=6)

        if not notion.tasks_db:
            raise ToolError("NOTION_TASKS_DB_ID not configured")

        completed_filter = {
            "and": [
                {"property": "Status", "select": {"equals": "Done"}},
                {
                    "timestamp": "last_edited_time",
                    "last_edited_time": {"on_or_after": start.isoformat()},
                },
                {
                    "timestamp": "last_edited_time",
                    "last_edited_time": {"on_or_before": end.isoformat()},
                },
            ]
        }
        completed_resp = await notion.query_database(
            notion.tasks_db, filter_obj=completed_filter, page_size=100
        )
        completed = [_parse_task_light(p) for p in completed_resp.get("results", [])]

        missed_filter = {
            "and": [
                {"property": "Due", "date": {"on_or_after": start.isoformat()}},
                {"property": "Due", "date": {"on_or_before": end.isoformat()}},
                {"property": "Status", "select": {"does_not_equal": "Done"}},
                {"property": "Status", "select": {"does_not_equal": "Cancelled"}},
            ]
        }
        missed_resp = await notion.query_database(
            notion.tasks_db, filter_obj=missed_filter, page_size=100
        )
        missed = [_parse_task_light(p) for p in missed_resp.get("results", [])]

        blocked_filter = {"property": "Status", "select": {"equals": "Blocked"}}
        blocked_resp = await notion.query_database(
            notion.tasks_db, filter_obj=blocked_filter, page_size=20
        )
        blocked = [_parse_task_light(p) for p in blocked_resp.get("results", [])]

        if inp.format == "json":
            return _format_weekly_review_json(start, end, completed, missed, blocked)
        return _format_weekly_review_md(start, end, completed, missed, blocked)

    @mcp.tool()
    async def notion_detect_issues(format: str = "markdown") -> str:
        """Detect productivity issues: stale projects, overload, neglected goals.

        Args:
            format: Output format (markdown or json)
        """
        inp = DetectIssuesInput(format=format)
        issues: list[dict[str, Any]] = []
        today = date.today()

        if notion.projects_db:
            stale_filter = {
                "and": [
                    {"property": "Status", "select": {"equals": "Active"}},
                    {
                        "timestamp": "last_edited_time",
                        "last_edited_time": {"before": (today - timedelta(days=14)).isoformat()},
                    },
                ]
            }
            stale_resp = await notion.query_database(
                notion.projects_db, filter_obj=stale_filter, page_size=10
            )
            for p in stale_resp.get("results", []):
                name = _extract_title(p)
                issues.append(
                    {
                        "type": "stale_project",
                        "name": name,
                        "id": p["id"],
                        "message": f"Project '{name}' inactive for 14+ days",
                    }
                )

        if notion.tasks_db:
            active_filter = {
                "and": [
                    {"property": "Status", "select": {"does_not_equal": "Done"}},
                    {"property": "Status", "select": {"does_not_equal": "Cancelled"}},
                ]
            }
            all_active = await notion.query_database(
                notion.tasks_db, filter_obj=active_filter, page_size=100
            )
            active_count = len(all_active.get("results", []))
            if active_count > 15:
                issues.append(
                    {
                        "type": "task_overload",
                        "count": active_count,
                        "message": f"You have {active_count} active tasks. Consider prioritizing.",
                    }
                )

        if notion.goals_db:
            goals_resp = await notion.query_database(notion.goals_db, page_size=50)
            for g in goals_resp.get("results", []):
                projects_rel = (
                    g.get("properties", {}).get("Projects", {}).get("relation", [])
                )
                if not projects_rel:
                    name = _extract_title(g)
                    issues.append(
                        {
                            "type": "orphan_goal",
                            "name": name,
                            "id": g["id"],
                            "message": f"Goal '{name}' has no supporting projects",
                        }
                    )

        if inp.format == "json":
            return _format_issues_json(issues)
        return _format_issues_md(issues)


def _parse_task_light(page: dict[str, Any]) -> dict[str, Any]:
    """Lightweight task parse for planning."""
    props = page.get("properties", {})
    due_date = props.get("Due", {}).get("date")
    return {
        "id": page["id"],
        "name": _extract_title(page),
        "status": props.get("Status", {}).get("select", {}).get("name", ""),
        "priority": props.get("Priority", {}).get("select", {}).get("name", "Medium"),
        "due": due_date.get("start") if due_date else None,
    }


def _extract_title(page: dict[str, Any]) -> str:
    """Extract title from page."""
    title_prop = page.get("properties", {}).get("Name", {}).get("title", [])
    return title_prop[0].get("plain_text", "Untitled") if title_prop else "Untitled"


def _format_daily_plan_md(plan_date: date, tasks: list[dict[str, Any]]) -> str:
    """Format daily plan as markdown."""
    lines = [f"# Daily Plan: {plan_date.strftime('%b %d, %Y')}\n"]

    top3 = tasks[:3]
    if top3:
        lines.append("## Top Priorities\n")
        for i, t in enumerate(top3, 1):
            due = f" | Due: {t['due']}" if t["due"] else ""
            lines.append(f"{i}. **{t['name']}** [{t['priority']}]{due}")
    else:
        lines.append("_No urgent tasks for today._")

    remaining = tasks[3:]
    if remaining:
        lines.append(f"\n## Other Tasks ({len(remaining)})\n")
        for t in remaining[:10]:
            lines.append(f"- {t['name']} [{t['status']}]")
        if len(remaining) > 10:
            lines.append(f"_...and {len(remaining) - 10} more_")

    return "\n".join(lines)


def _format_daily_plan_json(plan_date: date, tasks: list[dict[str, Any]]) -> str:
    """Format daily plan as JSON."""
    return json.dumps(
        {
            "date": plan_date.isoformat(),
            "priorities": tasks[:3],
            "other_tasks": tasks[3:],
            "total_count": len(tasks),
        },
        indent=2,
    )


def _format_weekly_review_md(
    start: date,
    end: date,
    completed: list[dict[str, Any]],
    missed: list[dict[str, Any]],
    blocked: list[dict[str, Any]],
) -> str:
    """Format weekly review as markdown."""
    lines = [f"# Weekly Review: {start.strftime('%b %d')} - {end.strftime('%b %d, %Y')}\n"]

    lines.append(f"## Completed ({len(completed)})")
    for t in completed[:10]:
        lines.append(f"- {t['name']}")

    lines.append(f"\n## Missed/Incomplete ({len(missed)})")
    for t in missed[:10]:
        lines.append(f"- {t['name']} [{t['status']}]")

    if blocked:
        lines.append(f"\n## Blocked ({len(blocked)})")
        for t in blocked:
            lines.append(f"- {t['name']}")

    total_planned = len(completed) + len(missed)
    completion_rate = (len(completed) / total_planned * 100) if total_planned else 0
    lines.append(f"\n---\n**Completion Rate:** {completion_rate:.0f}%")

    return "\n".join(lines)


def _format_weekly_review_json(
    start: date,
    end: date,
    completed: list[dict[str, Any]],
    missed: list[dict[str, Any]],
    blocked: list[dict[str, Any]],
) -> str:
    """Format weekly review as JSON."""
    total = len(completed) + len(missed)
    return json.dumps(
        {
            "period": {"start": start.isoformat(), "end": end.isoformat()},
            "completed": completed,
            "missed": missed,
            "blocked": blocked,
            "completion_rate": (len(completed) / total * 100) if total else 0,
        },
        indent=2,
    )


def _format_issues_md(issues: list[dict[str, Any]]) -> str:
    """Format issues as markdown."""
    if not issues:
        return "No productivity issues detected."

    lines = [f"# Productivity Issues ({len(issues)})\n"]
    for issue in issues:
        lines.append(
            f"- **{issue['type'].replace('_', ' ').title()}**: {issue['message']}"
        )
    return "\n".join(lines)


def _format_issues_json(issues: list[dict[str, Any]]) -> str:
    """Format issues as JSON."""
    return json.dumps({"issues": issues, "count": len(issues)}, indent=2)
