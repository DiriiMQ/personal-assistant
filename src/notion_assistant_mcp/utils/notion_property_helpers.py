"""Notion property extraction and building helpers."""
from __future__ import annotations

from datetime import date
from typing import Any


# ============== Property Extractors ==============


def get_title(props: dict[str, Any], key: str = "Name", default: str = "Untitled") -> str:
    """Extract title property value."""
    title_list = props.get(key, {}).get("title", [])
    return title_list[0].get("plain_text", default) if title_list else default


def get_select(props: dict[str, Any], key: str, default: str = "") -> str:
    """Extract select property value."""
    name = props.get(key, {}).get("select", {}).get("name")
    return str(name) if name is not None else default


def get_relation_id(props: dict[str, Any], key: str) -> str | None:
    """Extract single relation ID."""
    rel = props.get(key, {}).get("relation", [])
    return rel[0].get("id") if rel else None


def get_relation_ids(props: dict[str, Any], key: str) -> list[str]:
    """Extract multiple relation IDs."""
    rel = props.get(key, {}).get("relation", [])
    return [r.get("id") for r in rel if r.get("id")]


def get_rich_text(props: dict[str, Any], key: str, default: str = "") -> str:
    """Extract rich text property value."""
    rt_list = props.get(key, {}).get("rich_text", [])
    return rt_list[0].get("plain_text", default) if rt_list else default


def get_date(props: dict[str, Any], key: str) -> date | None:
    """Extract date property start value."""
    date_obj = props.get(key, {}).get("date")
    if date_obj and date_obj.get("start"):
        return date.fromisoformat(date_obj["start"])
    return None


def get_date_str(props: dict[str, Any], key: str) -> str | None:
    """Extract date property start value as string."""
    date_obj = props.get(key, {}).get("date")
    return date_obj.get("start") if date_obj else None


def get_multi_select(props: dict[str, Any], key: str) -> list[str]:
    """Extract multi-select property values."""
    ms_list = props.get(key, {}).get("multi_select", [])
    return [t.get("name", "") for t in ms_list if t.get("name")]


def get_number(props: dict[str, Any], key: str, default: float = 0.0) -> float:
    """Extract number property, handling rollup."""
    prop = props.get(key, {})
    if "rollup" in prop:
        num = prop["rollup"].get("number")
        return float(num) if num is not None else default
    if "number" in prop:
        num = prop["number"]
        return float(num) if num is not None else default
    return default


# ============== Property Builders ==============


def build_title(value: str) -> dict[str, Any]:
    """Build title property."""
    return {"title": [{"text": {"content": value}}]}


def build_select(value: str) -> dict[str, Any]:
    """Build select property."""
    return {"select": {"name": value}}


def build_relation(id_or_ids: str | list[str]) -> dict[str, Any]:
    """Build relation property."""
    if isinstance(id_or_ids, str):
        return {"relation": [{"id": id_or_ids}]}
    return {"relation": [{"id": i} for i in id_or_ids]}


def build_date(value: date) -> dict[str, Any]:
    """Build date property."""
    return {"date": {"start": value.isoformat()}}


def build_multi_select(values: list[str]) -> dict[str, Any]:
    """Build multi-select property."""
    return {"multi_select": [{"name": v} for v in values]}


# ============== Filter Utilities ==============


def combine_filters(conditions: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Combine filter conditions with 'and' logic."""
    if not conditions:
        return None
    if len(conditions) == 1:
        return conditions[0]
    return {"and": conditions}


# ============== Pagination Utilities ==============


def format_pagination_footer(response: dict[str, Any], verbose: bool = False) -> str:
    """Format pagination footer if more results available."""
    if not response.get("has_more"):
        return ""
    cursor = response.get("next_cursor", "")
    if verbose:
        return f"\n\n_More results available. cursor: `{cursor}`_"
    return f"\n\n_cursor: `{cursor}`_"
