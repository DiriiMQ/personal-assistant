"""Notion data type definitions."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class NotionDate(BaseModel):
    """Notion date property."""
    start: date | None = None
    end: date | None = None


class NotionSelect(BaseModel):
    """Notion select property."""
    name: str


class NotionRelation(BaseModel):
    """Notion relation item."""
    id: str


TaskStatus = Literal["Not Started", "In Progress", "Blocked", "Done", "Cancelled"]
TaskPriority = Literal["Low", "Medium", "High", "Urgent"]
ProjectStatus = Literal["Planning", "Active", "On Hold", "Completed", "Archived"]
NoteType = Literal["Meeting", "Idea", "Reference", "Journal"]


class Task(BaseModel):
    """Task entity from Notion."""
    id: str
    name: str
    status: TaskStatus = "Not Started"
    priority: TaskPriority = "Medium"
    due_date: date | None = None
    project_id: str | None = None
    project_name: str | None = None
    url: str = ""
    created_at: datetime | None = None


class Project(BaseModel):
    """Project entity from Notion."""
    id: str
    name: str
    status: ProjectStatus = "Planning"
    description: str = ""
    goal_id: str | None = None
    task_count: int = 0
    url: str = ""


class Goal(BaseModel):
    """Goal entity from Notion."""
    id: str
    name: str
    description: str = ""
    progress: float = 0.0  # 0-100
    project_ids: list[str] = Field(default_factory=list)
    url: str = ""


class Note(BaseModel):
    """Note entity from Notion."""
    id: str
    title: str
    note_type: NoteType = "Reference"
    tags: list[str] = Field(default_factory=list)
    project_id: str | None = None
    created_at: datetime | None = None
    url: str = ""
