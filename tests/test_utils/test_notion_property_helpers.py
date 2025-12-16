"""Tests for notion property helpers."""
from datetime import date

import pytest

from src.notion_assistant_mcp.utils.notion_property_helpers import (
    get_title, get_select, get_relation_id, get_relation_ids,
    get_rich_text, get_date, get_date_str, get_multi_select, get_number,
    build_title, build_select, build_relation, build_date, build_multi_select,
    combine_filters, format_pagination_footer,
)


# ============== Extractor Tests ==============


def test_get_title_normal():
    props = {"Name": {"title": [{"plain_text": "Test Task"}]}}
    assert get_title(props) == "Test Task"


def test_get_title_empty():
    props = {"Name": {"title": []}}
    assert get_title(props) == "Untitled"


def test_get_title_missing():
    props = {}
    assert get_title(props) == "Untitled"


def test_get_title_custom_key():
    props = {"Title": {"title": [{"plain_text": "Custom"}]}}
    assert get_title(props, key="Title") == "Custom"


def test_get_select_normal():
    props = {"Status": {"select": {"name": "In Progress"}}}
    assert get_select(props, "Status") == "In Progress"


def test_get_select_default():
    props = {}
    assert get_select(props, "Status", "Default") == "Default"


def test_get_relation_id_single():
    props = {"Project": {"relation": [{"id": "proj-123"}]}}
    assert get_relation_id(props, "Project") == "proj-123"


def test_get_relation_id_empty():
    props = {"Project": {"relation": []}}
    assert get_relation_id(props, "Project") is None


def test_get_relation_ids():
    props = {"Projects": {"relation": [{"id": "p1"}, {"id": "p2"}]}}
    assert get_relation_ids(props, "Projects") == ["p1", "p2"]


def test_get_rich_text():
    props = {"Description": {"rich_text": [{"plain_text": "Some description"}]}}
    assert get_rich_text(props, "Description") == "Some description"


def test_get_rich_text_empty():
    props = {}
    assert get_rich_text(props, "Description", "default") == "default"


def test_get_date():
    props = {"Due": {"date": {"start": "2024-12-16"}}}
    assert get_date(props, "Due") == date(2024, 12, 16)


def test_get_date_none():
    props = {}
    assert get_date(props, "Due") is None


def test_get_date_str():
    props = {"Due": {"date": {"start": "2024-12-16"}}}
    assert get_date_str(props, "Due") == "2024-12-16"


def test_get_multi_select():
    props = {"Tags": {"multi_select": [{"name": "tag1"}, {"name": "tag2"}]}}
    assert get_multi_select(props, "Tags") == ["tag1", "tag2"]


def test_get_number_direct():
    props = {"Count": {"number": 5}}
    assert get_number(props, "Count") == 5


def test_get_number_rollup():
    props = {"Count": {"rollup": {"number": 10}}}
    assert get_number(props, "Count") == 10


def test_get_number_default():
    props = {}
    assert get_number(props, "Count", 0.0) == 0.0


# ============== Builder Tests ==============


def test_build_title():
    assert build_title("Test") == {"title": [{"text": {"content": "Test"}}]}


def test_build_select():
    assert build_select("Active") == {"select": {"name": "Active"}}


def test_build_relation_single():
    assert build_relation("id-123") == {"relation": [{"id": "id-123"}]}


def test_build_relation_multiple():
    assert build_relation(["id-1", "id-2"]) == {"relation": [{"id": "id-1"}, {"id": "id-2"}]}


def test_build_date():
    assert build_date(date(2024, 12, 16)) == {"date": {"start": "2024-12-16"}}


def test_build_multi_select():
    assert build_multi_select(["a", "b"]) == {"multi_select": [{"name": "a"}, {"name": "b"}]}


# ============== Filter Tests ==============


def test_combine_filters_empty():
    assert combine_filters([]) is None


def test_combine_filters_single():
    cond = {"property": "Status", "select": {"equals": "Done"}}
    assert combine_filters([cond]) == cond


def test_combine_filters_multiple():
    conds = [
        {"property": "Status", "select": {"equals": "Done"}},
        {"property": "Priority", "select": {"equals": "High"}},
    ]
    assert combine_filters(conds) == {"and": conds}


# ============== Pagination Tests ==============


def test_format_pagination_footer_no_more():
    response = {"has_more": False}
    assert format_pagination_footer(response) == ""


def test_format_pagination_footer_has_more():
    response = {"has_more": True, "next_cursor": "abc123"}
    assert format_pagination_footer(response) == "\n\n_cursor: `abc123`_"


def test_format_pagination_footer_verbose():
    response = {"has_more": True, "next_cursor": "xyz"}
    assert format_pagination_footer(response, verbose=True) == "\n\n_More results available. cursor: `xyz`_"
