"""Note tools for Notion MCP server."""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from ..models.inputs import CreateNoteInput, QueryNotesInput
from ..models.notion_types import Note
from ..services.notion_client import NotionService
from ..utils.formatters import format_notes


def register_note_tools(mcp: FastMCP, notion: NotionService) -> None:
    """Register note-related tools."""

    @mcp.tool()
    async def notion_create_note(
        title: str,
        content: str = "",
        note_type: str = "Reference",
        tags: list[str] | None = None,
        project_id: str | None = None,
    ) -> str:
        """Create a new note linked to a project.

        Args:
            title: Note title (required, max 200 chars)
            content: Note body in markdown
            note_type: Type (Meeting, Idea, Reference, Journal)
            tags: List of tags (max 10)
            project_id: Link to project ID
        """
        inp = CreateNoteInput(
            title=title,
            content=content,
            note_type=note_type,
            tags=tags or [],
            project_id=project_id,
        )

        if not notion.notes_db:
            raise ToolError("NOTION_NOTES_DB_ID not configured")

        properties = _build_note_properties(inp)
        children = _build_note_content(inp.content) if inp.content else None

        result = await notion.create_page(notion.notes_db, properties, children)
        note = _parse_note(result)
        return f"Created note: **{note.title}** (ID: `{note.id}`)"

    @mcp.tool()
    async def notion_query_notes(
        note_type: str | None = None,
        tags: list[str] | None = None,
        project_id: str | None = None,
        limit: int = 20,
        cursor: str | None = None,
        format: str = "markdown",
    ) -> str:
        """Search notes by type, tags, or project.

        Args:
            note_type: Filter by type (Meeting, Idea, Reference, Journal)
            tags: Filter by tags (any match)
            project_id: Filter by linked project
            limit: Max results (1-100, default 20)
            cursor: Pagination cursor
            format: Output format (markdown or json)
        """
        inp = QueryNotesInput(
            note_type=note_type,
            tags=tags,
            project_id=project_id,
            limit=limit,
            cursor=cursor,
            format=format,
        )

        if not notion.notes_db:
            raise ToolError("NOTION_NOTES_DB_ID not configured")

        filter_obj = _build_note_filter(inp)
        response = await notion.query_database(
            notion.notes_db,
            filter_obj=filter_obj,
            sorts=[{"timestamp": "created_time", "direction": "descending"}],
            page_size=inp.limit,
            cursor=inp.cursor,
        )

        notes = [_parse_note(page) for page in response.get("results", [])]
        output = format_notes(notes, inp.format)

        if response.get("has_more"):
            output += f"\n\n_cursor: `{response.get('next_cursor')}`_"

        return output

    @mcp.tool()
    async def notion_delete_note(note_id: str) -> str:
        """Delete a note by ID.

        Args:
            note_id: Note ID to delete (required)
        """
        await notion.delete_page(note_id)
        return f"Deleted note: `{note_id}`"


def _build_note_properties(inp: CreateNoteInput) -> dict[str, Any]:
    """Build Notion properties for note creation."""
    props: dict[str, Any] = {
        "Name": {"title": [{"text": {"content": inp.title}}]},
        "Type": {"select": {"name": inp.note_type}},
    }
    if inp.tags:
        props["Tags"] = {"multi_select": [{"name": t} for t in inp.tags]}
    if inp.project_id:
        props["Project"] = {"relation": [{"id": inp.project_id}]}
    return props


def _build_note_content(content: str) -> list[dict[str, Any]]:
    """Convert markdown content to Notion blocks (simplified)."""
    paragraphs = content.split("\n\n")
    return [
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {"rich_text": [{"text": {"content": p}}]},
        }
        for p in paragraphs
        if p.strip()
    ]


def _build_note_filter(inp: QueryNotesInput) -> dict[str, Any] | None:
    """Build filter for notes query."""
    conditions: list[dict[str, Any]] = []

    if inp.note_type:
        conditions.append({"property": "Type", "select": {"equals": inp.note_type}})
    if inp.project_id:
        conditions.append(
            {"property": "Project", "relation": {"contains": inp.project_id}}
        )
    if inp.tags:
        tag_conditions = [
            {"property": "Tags", "multi_select": {"contains": t}} for t in inp.tags
        ]
        if len(tag_conditions) == 1:
            conditions.append(tag_conditions[0])
        else:
            conditions.append({"or": tag_conditions})

    if not conditions:
        return None
    if len(conditions) == 1:
        return conditions[0]
    return {"and": conditions}


def _parse_note(page: dict[str, Any]) -> Note:
    """Parse Notion page to Note model."""
    props = page.get("properties", {})

    title_prop = props.get("Name", {}).get("title", [])
    title = title_prop[0].get("plain_text", "") if title_prop else "Untitled"

    note_type = props.get("Type", {}).get("select", {}).get("name", "Reference")
    tags_prop = props.get("Tags", {}).get("multi_select", [])
    tags = [t.get("name", "") for t in tags_prop if t.get("name")]

    project_rel = props.get("Project", {}).get("relation", [])
    project_id = project_rel[0].get("id") if project_rel else None

    return Note(
        id=page["id"],
        title=title,
        note_type=note_type,
        tags=tags,
        project_id=project_id,
        url=page.get("url", ""),
    )
