# Tech Stack - Personal AI Assistant with Notion MCP

## Overview

MCP (Model Context Protocol) server enabling AI assistants to manage personal productivity via Notion integration.

---

## Core Technology Decisions

### Language: Python 3.11+

**Rationale:**
- FastMCP SDK: decorator-based, minimal boilerplate, automatic schema generation
- notion-sdk-py: mature community SDK mirroring official JS SDK
- Type hints → auto JSON Schema for tool inputs
- Pydantic v2 validation (built-in)
- Async/await native support (httpx)

### MCP Framework: FastMCP

**Package:** `mcp[cli]`
**Features:**
- `@mcp.tool()` decorator for tool registration
- Automatic inputSchema from type hints
- Context injection (progress, logging, sampling)
- Stdio/HTTP/SSE transport support

### Notion Integration: notion-sdk-py

**Package:** `notion-client`
**Features:**
- Sync and async clients
- Full Pydantic typing
- httpx-based HTTP
- Python 3.8-3.13 support

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    MCP Host (Claude)                     │
└─────────────────────────┬───────────────────────────────┘
                          │ JSON-RPC 2.0
                          ▼
┌─────────────────────────────────────────────────────────┐
│              notion_assistant_mcp (FastMCP)              │
├─────────────────────────────────────────────────────────┤
│  Tools:                                                  │
│  - notion_query_tasks      - notion_create_note         │
│  - notion_create_task      - notion_generate_daily_plan │
│  - notion_update_task      - notion_weekly_review       │
│  - notion_query_projects   - notion_detect_issues       │
│  - notion_query_goals                                   │
├─────────────────────────────────────────────────────────┤
│  Resources:                                              │
│  - notion://databases/{id}  - notion://config           │
│  - notion://pages/{id}      - notion://status           │
├─────────────────────────────────────────────────────────┤
│  Context/Memory:                                         │
│  - Short-term: Current session state                    │
│  - Working: Active projects cache                       │
│  - Long-term: User preferences (local JSON)             │
└─────────────────────────┬───────────────────────────────┘
                          │ HTTPS
                          ▼
┌─────────────────────────────────────────────────────────┐
│              Notion API v1 / v2025-09-03                 │
│  (3 req/s rate limit, cursor pagination)                │
│  Supports data_source_id for multi-source databases     │
└─────────────────────────────────────────────────────────┘
```

---

## Dependencies

### Production

```toml
[project]
dependencies = [
    "mcp[cli]>=1.0.0",
    "notion-client>=2.0.0",
    "pydantic>=2.0.0",
    "httpx>=0.25.0",
    "python-dotenv>=1.0.0",
]
```

### Development

```toml
[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "ruff>=0.1.0",
    "mypy>=1.8.0",
]
```

---

## Project Structure

```
personal_ai_assistant/
├── src/
│   └── notion_assistant_mcp/
│       ├── __init__.py
│       ├── server.py              # FastMCP server entry
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── tasks.py           # Task CRUD operations
│       │   ├── projects.py        # Project management
│       │   ├── notes.py           # Note operations
│       │   ├── goals.py           # Goal tracking
│       │   └── planning.py        # Daily/weekly planning
│       ├── resources/
│       │   ├── __init__.py
│       │   └── notion_resources.py
│       ├── services/
│       │   ├── __init__.py
│       │   ├── notion_client.py   # Notion API wrapper
│       │   └── rate_limiter.py    # Request throttling
│       ├── models/
│       │   ├── __init__.py
│       │   ├── inputs.py          # Pydantic input models
│       │   └── notion_types.py    # Notion data models
│       └── utils/
│           ├── __init__.py
│           ├── formatters.py      # Markdown/JSON formatting
│           └── validators.py      # Custom validators
├── tests/
│   ├── conftest.py
│   ├── test_tools/
│   └── test_services/
├── docs/
├── pyproject.toml
├── .env.example
└── README.md
```

---

## Transport Configuration

### Default: Stdio (Local)
```python
if __name__ == "__main__":
    mcp.run()  # stdio transport
```

### Optional: HTTP (Remote)
```python
if __name__ == "__main__":
    mcp.run(transport="streamable_http", port=8080)
```

---

## Environment Variables

```env
# Required
NOTION_API_KEY=secret_xxx

# Optional
NOTION_TASKS_DB_ID=xxx
NOTION_PROJECTS_DB_ID=xxx
NOTION_GOALS_DB_ID=xxx
NOTION_NOTES_DB_ID=xxx
NOTION_PLANS_DB_ID=xxx
```

---

## Rate Limiting Strategy

- **Queue-based:** Async request queue with 1-2s delay between writes
- **Exponential backoff:** On 429 response, retry with increasing delays
- **Cursor pagination:** Handle >100 results via next_cursor

---

## Testing Strategy

- **Unit tests:** Tool logic with mocked Notion client
- **Integration tests:** Real Notion sandbox workspace
- **Contract tests:** Validate MCP protocol compliance

---

## Alternatives Considered

| Option | Pros | Cons | Decision |
|--------|------|------|----------|
| TypeScript + Zod | Official SDK, type safety | Additional setup, less decorator-friendly | Not selected |
| Python + httpx raw | Full control | Boilerplate, schema manual | Not selected |
| Python + FastMCP | Decorator-based, auto-schema, minimal code | Community SDK for Notion | **Selected** |

---

## Security Considerations

- API keys via environment variables only
- Input validation via Pydantic (injection prevention)
- No user data stored locally except preferences
- Rate limiting prevents API abuse

---

## Notion API v2025-09-03 Support

### Breaking Changes in v2025-09-03

| Before | After |
|--------|-------|
| `database_id` | `data_source_id` |
| `/v1/databases/{id}/query` | `/v1/data_sources/{id}/query` |
| Relation: `{"relation": [...]}` | Relation: `{"relation": [...], "data_source_id": "..."}` |

### Implementation Strategy

1. **Auto-Discovery**: On connect, fetches `data_source_id` for each database
2. **Caching**: Maps `database_id → data_source_id` for efficient lookups
3. **Fallback**: Uses `database_id` if `data_source_id` not available

### Key Methods

```python
# Get data_source_id (with fallback)
notion.get_data_source_id(database_id)

# Query database (uses data_source internally)
await notion.query_database(database_id, filter_obj, sorts)

# Build relation with data_source_id
notion.build_relation_property(page_ids, target_db_id)
```

### SDK Requirements

- Current: `notion-client>=2.0.0`
- Full support: `notion-client>=5.0.0` (when `data_sources` namespace available)
