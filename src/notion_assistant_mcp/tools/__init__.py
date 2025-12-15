"""Tool registration exports."""
from mcp.server.fastmcp import FastMCP

from ..services.notion_client import NotionService
from .goals import register_goal_tools
from .notes import register_note_tools
from .planning import register_planning_tools
from .projects import register_project_tools
from .tasks import register_task_tools


def register_all_tools(mcp: FastMCP, notion: NotionService) -> None:
    """Register all MCP tools."""
    register_task_tools(mcp, notion)
    register_project_tools(mcp, notion)
    register_goal_tools(mcp, notion)
    register_note_tools(mcp, notion)
    register_planning_tools(mcp, notion)


__all__ = ["register_all_tools"]
