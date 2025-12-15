"""Tests for Pydantic models."""
from datetime import date

import pytest

from notion_assistant_mcp.models.inputs import (
    CreateTaskInput,
    QueryTasksInput,
    UpdateTaskInput,
)
from notion_assistant_mcp.models.notion_types import Project, Task


def test_query_tasks_defaults():
    """QueryTasksInput should have sensible defaults."""
    inp = QueryTasksInput()
    assert inp.limit == 20
    assert inp.format == "markdown"
    assert inp.status is None


def test_query_tasks_limit_bounds():
    """Limit should be bounded 1-100."""
    with pytest.raises(ValueError):
        QueryTasksInput(limit=0)
    with pytest.raises(ValueError):
        QueryTasksInput(limit=101)


def test_create_task_required_name():
    """CreateTaskInput requires name."""
    with pytest.raises(ValueError):
        CreateTaskInput(name="")


def test_task_model():
    """Task model should parse correctly."""
    task = Task(
        id="123",
        name="Test",
        status="In Progress",
        priority="High",
        due_date=date(2025, 12, 15),
    )
    assert task.id == "123"
    assert task.status == "In Progress"


def test_project_defaults():
    """Project should have defaults."""
    project = Project(id="p1", name="Test Project")
    assert project.status == "Planning"
    assert project.task_count == 0
