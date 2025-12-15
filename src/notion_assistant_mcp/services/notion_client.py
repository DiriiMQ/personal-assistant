"""Notion API wrapper implementing v2025-09-03 with data_source_id."""
from __future__ import annotations

import logging
import os
from typing import Any, Optional

from notion_client import AsyncClient
from notion_client.errors import APIResponseError, APIErrorCode

from .rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


class NotionService:
    """Async Notion client using data_source_id (v2025-09-03)."""

    def __init__(self, api_key: Optional[str] = None) -> None:
        self._api_key = api_key or os.getenv("NOTION_API_KEY", "")
        self._client: Optional[AsyncClient] = None
        self._limiter = RateLimiter()

        self.tasks_db = os.getenv("NOTION_TASKS_DB_ID", "")
        self.projects_db = os.getenv("NOTION_PROJECTS_DB_ID", "")
        self.goals_db = os.getenv("NOTION_GOALS_DB_ID", "")
        self.notes_db = os.getenv("NOTION_NOTES_DB_ID", "")

        self._data_source_cache: dict[str, str] = {}

    async def connect(self) -> None:
        """Initialize client and discover data sources."""
        if not self._api_key:
            raise ValueError("NOTION_API_KEY required")
        self._client = AsyncClient(auth=self._api_key)
        await self._discover_data_sources()

    async def close(self) -> None:
        """Close client connection."""
        if self._client:
            await self._client.aclose()
            self._client = None

    @property
    def client(self) -> AsyncClient:
        if not self._client:
            raise RuntimeError("NotionService not connected")
        return self._client

    def get_data_source_id(self, database_id: str) -> str:
        """Get data_source_id or raise if not found."""
        if database_id not in self._data_source_cache:
            raise ValueError(f"data_source_id not found for database: {database_id}")
        return self._data_source_cache[database_id]

    async def query_database(
        self,
        database_id: str,
        filter_obj: Optional[dict[str, Any]] = None,
        sorts: Optional[list[dict[str, Any]]] = None,
        page_size: int = 20,
        cursor: Optional[str] = None,
    ) -> dict[str, Any]:
        """Query database using data_source_id."""
        await self._limiter.acquire("read")
        source_id = self.get_data_source_id(database_id)

        params: dict[str, Any] = {"data_source_id": source_id, "page_size": page_size}
        if filter_obj:
            params["filter"] = filter_obj
        if sorts:
            params["sorts"] = sorts
        if cursor:
            params["start_cursor"] = cursor

        return await self._retry(self.client.data_sources.query, **params)

    async def create_page(
        self,
        database_id: str,
        properties: dict[str, Any],
        children: Optional[list[dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """Create page in database."""
        await self._limiter.acquire("write")

        params: dict[str, Any] = {
            "parent": {"database_id": database_id},
            "properties": properties,
        }
        if children:
            params["children"] = children

        return await self._retry(self.client.pages.create, **params)

    async def update_page(self, page_id: str, properties: dict[str, Any]) -> dict[str, Any]:
        """Update page properties."""
        await self._limiter.acquire("write")
        return await self._retry(self.client.pages.update, page_id=page_id, properties=properties)

    async def delete_page(self, page_id: str) -> dict[str, Any]:
        """Archive/delete a page."""
        await self._limiter.acquire("write")
        return await self._retry(self.client.pages.update, page_id=page_id, archived=True)

    async def _retry(self, func: Any, max_retries: int = 3, **kwargs: Any) -> dict[str, Any]:
        """Execute with retry on rate limit."""
        for attempt in range(max_retries):
            try:
                return await func(**kwargs)
            except APIResponseError as e:
                if e.code == APIErrorCode.RateLimited and attempt < max_retries - 1:
                    await self._limiter.handle_rate_limit(2 ** attempt)
                else:
                    raise
        raise RuntimeError("Max retries exceeded")

    async def _discover_data_sources(self) -> None:
        """Discover data_source_ids for configured databases."""
        for db_id in [self.tasks_db, self.projects_db, self.goals_db, self.notes_db]:
            if db_id:
                await self._limiter.acquire("read")
                response = await self._retry(self.client.databases.retrieve, database_id=db_id)

                # v2025-09-03: Get from data_sources array or data_source_id field
                data_sources = response.get("data_sources", [])
                data_source_id = data_sources[0].get("id") if data_sources else response.get("data_source_id")

                if data_source_id:
                    self._data_source_cache[db_id] = data_source_id
                    logger.debug("Cached %s -> %s", db_id, data_source_id)
                else:
                    raise ValueError(f"No data_source_id found for database: {db_id}")
