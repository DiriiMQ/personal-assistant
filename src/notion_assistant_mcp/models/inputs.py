"""Pydantic input models for MCP tools."""
from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from .notion_types import TaskStatus, TaskPriority, ProjectStatus, NoteType


OutputFormat = Literal["markdown", "json"]


class QueryTasksInput(BaseModel):
    """Input for notion_query_tasks tool."""
    status: TaskStatus | None = Field(None, description="Filter by status")
    priority: TaskPriority | None = Field(None, description="Filter by priority")
    due_before: date | None = Field(None, description="Due on or before date")
    due_after: date | None = Field(None, description="Due on or after date")
    project_id: str | None = Field(None, description="Filter by project ID")
    limit: int = Field(20, ge=1, le=100, description="Max results")
    cursor: str | None = Field(None, description="Pagination cursor")
    format: OutputFormat = Field("markdown", description="Output format")


class CreateTaskInput(BaseModel):
    """Input for notion_create_task tool."""
    name: str = Field(..., min_length=1, max_length=200, description="Task name")
    status: TaskStatus = Field("Not Started", description="Initial status")
    priority: TaskPriority = Field("Medium", description="Task priority")
    due_date: date | None = Field(None, description="Due date")
    project_id: str | None = Field(None, description="Link to project")


class UpdateTaskInput(BaseModel):
    """Input for notion_update_task tool."""
    task_id: str = Field(..., description="Task ID to update")
    name: str | None = Field(None, min_length=1, max_length=200)
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    due_date: date | None = None
    project_id: str | None = None


class QueryProjectsInput(BaseModel):
    """Input for notion_query_projects tool."""
    status: ProjectStatus | None = Field(None, description="Filter by status")
    limit: int = Field(20, ge=1, le=100)
    cursor: str | None = None
    format: OutputFormat = "markdown"


class QueryGoalsInput(BaseModel):
    """Input for notion_query_goals tool."""
    limit: int = Field(20, ge=1, le=100)
    cursor: str | None = None
    format: OutputFormat = "markdown"


class CreateNoteInput(BaseModel):
    """Input for notion_create_note tool."""
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field("", description="Note body (markdown)")
    note_type: NoteType = "Reference"
    tags: list[str] = Field(default_factory=list, max_length=10)
    project_id: str | None = Field(None, description="Link to project")


class QueryNotesInput(BaseModel):
    """Input for notion_query_notes tool."""
    note_type: NoteType | None = None
    tags: list[str] | None = Field(None, description="Filter by tags (any match)")
    project_id: str | None = None
    limit: int = Field(20, ge=1, le=100)
    cursor: str | None = None
    format: OutputFormat = "markdown"


class DailyPlanInput(BaseModel):
    """Input for notion_generate_daily_plan tool."""
    target_date: date | None = Field(None, description="Date to plan (default: today)")
    format: OutputFormat = "markdown"


class WeeklyReviewInput(BaseModel):
    """Input for notion_weekly_review tool."""
    week_start: date | None = Field(None, description="Week start (default: last Monday)")
    format: OutputFormat = "markdown"


class DetectIssuesInput(BaseModel):
    """Input for notion_detect_issues tool."""
    format: OutputFormat = "markdown"
