"""Notion API wrapper with rate limiting and error handling."""
from __future__ import annotations

import os
from typing import Any, Optional

from notion_client import AsyncClient
from notion_client.errors import APIResponseError, APIErrorCode

from .rate_limiter import RateLimiter, RequestType


class NotionService:
    """Async Notion client with rate limiting."""

    def __init__(self, api_key: Optional[str] = None) -> None:
        self._api_key = api_key or os.getenv("NOTION_API_KEY", "")
        self._client: Optional[AsyncClient] = None
        self._limiter = RateLimiter()

        # Database IDs from env
        self.tasks_db = os.getenv("NOTION_TASKS_DB_ID", "")
        self.projects_db = os.getenv("NOTION_PROJECTS_DB_ID", "")
        self.goals_db = os.getenv("NOTION_GOALS_DB_ID", "")
        self.notes_db = os.getenv("NOTION_NOTES_DB_ID", "")

    async def connect(self) -> None:
        """Initialize async client."""
        if not self._api_key:
            raise ValueError("NOTION_API_KEY required")
        self._client = AsyncClient(auth=self._api_key)

    async def close(self) -> None:
        """Close client connection."""
        if self._client:
            await self._client.aclose()
            self._client = None

    @property
    def client(self) -> AsyncClient:
        """Get active client or raise."""
        if not self._client:
            raise RuntimeError("NotionService not connected. Call connect() first.")
        return self._client

    async def query_database(
        self,
        database_id: str,
        filter_obj: Optional[dict[str, Any]] = None,
        sorts: Optional[list[dict[str, Any]]] = None,
        page_size: int = 20,
        cursor: Optional[str] = None,
    ) -> dict[str, Any]:
        """Query database with rate limiting."""
        await self._limiter.acquire("read")

        params: dict[str, Any] = {"database_id": database_id, "page_size": page_size}
        if filter_obj:
            params["filter"] = filter_obj
        if sorts:
            params["sorts"] = sorts
        if cursor:
            params["start_cursor"] = cursor

        return await self._execute_with_retry(
            self.client.databases.query, **params
        )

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

        return await self._execute_with_retry(self.client.pages.create, **params)

    async def update_page(
        self,
        page_id: str,
        properties: dict[str, Any],
    ) -> dict[str, Any]:
        """Update page properties."""
        await self._limiter.acquire("write")
        return await self._execute_with_retry(
            self.client.pages.update, page_id=page_id, properties=properties
        )

    async def _execute_with_retry(
        self,
        func: Any,
        max_retries: int = 3,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Execute with exponential backoff on rate limit."""
        result: Optional[dict[str, Any]] = None
        for attempt in range(max_retries):
            try:
                result = await func(**kwargs)
                return result
            except APIResponseError as e:
                if e.code == APIErrorCode.RateLimited and attempt < max_retries - 1:
                    await self._limiter.handle_rate_limit(2 ** attempt)
                else:
                    raise
        raise RuntimeError("Max retries exceeded")
