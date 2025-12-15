"""Output formatting utilities (markdown/JSON, truncation)."""
from __future__ import annotations

import json
import os
from datetime import date, datetime
from typing import Any

from ..models.notion_types import Task, Project, Goal, Note

CHARACTER_LIMIT = int(os.getenv("CHARACTER_LIMIT", "25000"))


def format_tasks(tasks: list[Task], fmt: str = "markdown") -> str:
    """Format task list."""
    if fmt == "json":
        return _to_json({"tasks": [t.model_dump() for t in tasks], "count": len(tasks)})

    if not tasks:
        return "_No tasks found._"

    lines = [f"## Tasks ({len(tasks)})\n"]
    for t in tasks:
        due = f" | Due: {t.due_date}" if t.due_date else ""
        proj = f" | Project: {t.project_name}" if t.project_name else ""
        lines.append(f"- **{t.name}** [{t.status}] {t.priority}{due}{proj}")

    return _truncate("\n".join(lines))


def format_projects(projects: list[Project], fmt: str = "markdown") -> str:
    """Format project list."""
    if fmt == "json":
        return _to_json({"projects": [p.model_dump() for p in projects]})

    if not projects:
        return "_No projects found._"

    lines = [f"## Projects ({len(projects)})\n"]
    for p in projects:
        tasks = f" ({p.task_count} tasks)" if p.task_count else ""
        lines.append(f"- **{p.name}** [{p.status}]{tasks}")

    return _truncate("\n".join(lines))


def format_goals(goals: list[Goal], fmt: str = "markdown") -> str:
    """Format goal list."""
    if fmt == "json":
        return _to_json({"goals": [g.model_dump() for g in goals]})

    if not goals:
        return "_No goals found._"

    lines = [f"## Goals ({len(goals)})\n"]
    for g in goals:
        bar = _progress_bar(g.progress)
        lines.append(f"- **{g.name}** {bar} {g.progress:.0f}%")

    return _truncate("\n".join(lines))


def format_notes(notes: list[Note], fmt: str = "markdown") -> str:
    """Format note list."""
    if fmt == "json":
        return _to_json({"notes": [n.model_dump() for n in notes]})

    if not notes:
        return "_No notes found._"

    lines = [f"## Notes ({len(notes)})\n"]
    for n in notes:
        tags = f" #{' #'.join(n.tags)}" if n.tags else ""
        lines.append(f"- **{n.title}** [{n.note_type}]{tags}")

    return _truncate("\n".join(lines))


def _progress_bar(pct: float, width: int = 10) -> str:
    """Simple ASCII progress bar."""
    filled = int(width * pct / 100)
    return f"[{'=' * filled}{'-' * (width - filled)}]"


def _to_json(data: Any) -> str:
    """Serialize to JSON with date handling."""
    def default(o: Any) -> str:
        if isinstance(o, (date, datetime)):
            return o.isoformat()
        raise TypeError(f"Not serializable: {type(o)}")

    return json.dumps(data, indent=2, default=default)


def _truncate(text: str) -> str:
    """Truncate to CHARACTER_LIMIT with notice."""
    if len(text) <= CHARACTER_LIMIT:
        return text
    return text[:CHARACTER_LIMIT - 50] + "\n\n_[Output truncated. Use pagination.]_"
