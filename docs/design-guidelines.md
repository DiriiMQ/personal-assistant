# Design Guidelines - Notion Assistant MCP

## Overview

CLI/MCP server with no graphical UI. Design focuses on tool interface, response formatting, and developer experience.

---

## Tool Interface Design

### Naming Convention
- Format: `notion_{action}_{resource}`
- Examples: `notion_query_tasks`, `notion_create_note`, `notion_generate_daily_plan`

### Input Design
- Pydantic models with Field() constraints
- Clear descriptions with examples
- Optional params with sensible defaults
- Pagination via `limit` (default 20) and `cursor`

### Output Design
- Dual format: Markdown (default) + JSON (machine-readable)
- Character limit: 25,000 chars max
- Truncation with clear guidance
- Human-readable timestamps, names with IDs

---

## Response Style

### Markdown Format (Human-Readable)
```markdown
# Daily Plan: Dec 14, 2025

## Top Priorities (3)
1. **Review Q4 OKRs** - Project: Strategy | Due: Today
2. **Prepare team standup** - Project: Operations | Energy: Low
3. **Draft feature spec** - Project: Product | Due: Tomorrow

## Task Breakdown
- High energy: 2 tasks
- Low energy: 1 task
- Meetings: 2 scheduled
```

### JSON Format (Structured)
```json
{
  "date": "2025-12-14",
  "priorities": [...],
  "tasks": {...},
  "has_more": false
}
```

---

## Error Messages

- Clear, actionable, educational
- Suggest next steps
- No internal error exposure

Example:
```
Error: Task not found (ID: abc123).
Try notion_query_tasks to find available tasks.
```

---

## Behavioral Rules

1. **Clarity over verbosity** - Concise responses
2. **Suggest, don't command** - Propose actions
3. **Confirm destructive ops** - Updates require explicit intent
4. **Encourage completion** - Focus on progress, not perfection
5. **Minimal questions** - Infer when possible

---

## Memory Layers

### Short-term (Session)
- Current conversation context
- Today's focus/priorities
- Active task working set

### Working Memory (Cached)
- Current projects (refreshed hourly)
- Ongoing plans
- Recent notes (last 7 days)

### Long-term (Persisted)
- User preferences (local JSON)
- Productivity patterns
- Personal principles

---

## Proactive Intelligence Triggers

| Condition | Response |
|-----------|----------|
| >15 active tasks | "You have {n} active tasks. Consider prioritizing or deferring some." |
| Project stale >14 days | "Project '{name}' has no activity for {n} days. Review needed?" |
| Goal without projects | "Goal '{name}' has no supporting projects. Want to create one?" |
| Note without follow-up | "Note '{title}' may need action items. Want to extract tasks?" |

---

## CLI Usage Pattern

```bash
# Configure Claude Desktop
claude mcp add notion-assistant -- python -m notion_assistant_mcp

# Or run standalone
python -m notion_assistant_mcp
```

---

## Developer Experience

### Configuration
- Single `.env` file for secrets
- Optional database IDs (prompt if missing)
- Reasonable defaults throughout

### Logging
- stderr for logs (not stdout - MCP protocol)
- Debug mode via env var
- Request/response tracing option
