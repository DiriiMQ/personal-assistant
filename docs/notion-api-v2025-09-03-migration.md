# Notion API v2025-09-03 Migration Guide

## Overview

This project implements Notion API v2025-09-03 with multi-source database support by default.

## API Changes Summary

### From Database IDs to Data Source IDs

| Operation | Before (v1) | After (v2025-09-03) |
|-----------|-------------|---------------------|
| Query | `databases.query(database_id)` | `data_sources.query(data_source_id)` |
| Create Page | `parent: {database_id}` | `parent: {data_source_id}` |
| Relations | `{relation: [{id}]}` | `{relation: [{id}], data_source_id}` |

### Endpoint Migration

```
/v1/databases/{id}/query  →  /v1/data_sources/{id}/query
/v1/databases/{id}        →  Returns list of child data_sources
```

## Implementation

### Automatic Behavior

On startup, the server:

1. **Discovers** data_source_ids via `databases.retrieve()`
2. **Caches** the mapping: `database_id → data_source_id`
3. **Uses** data_source_id for all queries and page creation
4. **Falls back** to database_id if discovery fails

### Key Methods

**NotionService** (`services/notion_client.py`):

```python
notion.get_data_source_id(database_id)    # Get cached data_source_id
await notion.query_database(...)          # Uses data_source internally
await notion.create_page(...)             # Uses data_source_id in parent
notion.build_relation_property(...)       # Includes data_source_id
```

**Tool files** require no changes - the service handles abstraction.

## SDK Compatibility

- **Current SDK** (`notion-client>=2.0.0`): Falls back to `databases.query`
- **Future SDK** (`notion-client>=5.0.0`): Full `data_sources` namespace support

## Webhook Events

New events in v2025-09-03:

- `data_source.created`
- `data_source.moved`
- `data_source.deleted`
- `data_source.undeleted`

Renamed:
- `database.content_updated` → `data_source.content_updated`
- `database.schema_updated` → `data_source.schema_updated`

## References

- [Notion API Upgrade Guide](https://developers.notion.com/docs/upgrade-guide-2025-09-03)
- [notion-client SDK](https://github.com/ramnes/notion-sdk-py)
