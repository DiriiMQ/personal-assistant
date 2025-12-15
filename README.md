# Notion Assistant MCP

A Model Context Protocol (MCP) server for personal productivity management via Notion.

## Features

- **Task Management**: Create, query, update tasks with status/priority/due date filtering
- **Project Tracking**: Query projects with status filtering, task counts
- **Goal Monitoring**: View goals with progress visualization
- **Note Taking**: Create and search notes with tags and project linking
- **Daily Planning**: Generate daily plans with top 3 priorities
- **Weekly Reviews**: Completion rate analysis and bottleneck detection
- **Issue Detection**: Stale projects, task overload, orphan goals

## Requirements

- Python 3.11+
- Notion API key (integration token)
- Notion databases for Tasks, Projects, Goals, Notes
- Supports Notion API v2025-09-03 (data source API)

## Installation

```bash
# Clone and install
cd personal_ai_assistant
pip install -e ".[dev]"
```

## Configuration

Create a `.env` file:

```env
NOTION_API_KEY=secret_xxx

# Database IDs
NOTION_TASKS_DB_ID=xxx
NOTION_PROJECTS_DB_ID=xxx
NOTION_GOALS_DB_ID=xxx
NOTION_NOTES_DB_ID=xxx

# Optional
DEBUG=false
CHARACTER_LIMIT=25000
```

### Notion API v2025-09-03

This server implements Notion API v2025-09-03 with multi-source database support:

- **Auto-discovery**: Fetches `data_source_id` for each database on startup
- **Query**: Uses `/v1/data_sources` endpoint when SDK supports it
- **Create/Update**: Uses `data_source_id` in parent and relation properties
- **Fallback**: Gracefully falls back to `database_id` if discovery fails

## Usage

### Run the server

```bash
notion-assistant
# or
python -m notion_assistant_mcp
```

### Claude Desktop Integration

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "notion-assistant": {
      "command": "notion-assistant",
      "env": {
        "NOTION_API_KEY": "secret_xxx",
        "NOTION_TASKS_DB_ID": "xxx",
        "NOTION_PROJECTS_DB_ID": "xxx",
        "NOTION_GOALS_DB_ID": "xxx",
        "NOTION_NOTES_DB_ID": "xxx"
      }
    }
  }
}
```

## Available Tools

| Tool | Description |
|------|-------------|
| `notion_query_tasks` | Query tasks with filters |
| `notion_create_task` | Create a new task |
| `notion_update_task` | Update task properties |
| `notion_query_projects` | Query projects by status |
| `notion_query_goals` | View goals with progress |
| `notion_create_note` | Create notes with tags |
| `notion_query_notes` | Search notes |
| `notion_generate_daily_plan` | Generate daily focus |
| `notion_weekly_review` | Weekly completion analysis |
| `notion_detect_issues` | Find productivity issues |

## Notion Database Schema

### Tasks Database
- Name (title)
- Status (select): Not Started, In Progress, Blocked, Done, Cancelled
- Priority (select): Low, Medium, High, Urgent
- Due (date)
- Project (relation)

### Projects Database
- Name (title)
- Status (select): Planning, Active, On Hold, Completed, Archived
- Description (rich text)
- Task Count (rollup)
- Goal (relation)

### Goals Database
- Name (title)
- Description (rich text)
- Progress (number/rollup)
- Projects (relation)

### Notes Database
- Name (title)
- Type (select): Meeting, Idea, Reference, Journal
- Tags (multi-select)
- Project (relation)

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Type checking
mypy src/

# Linting
ruff check .
```

## License

MIT
