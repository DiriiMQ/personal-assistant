"""FastMCP server entry point for Notion Assistant."""
from __future__ import annotations

import contextlib
import logging
import os
import sys
from collections.abc import AsyncIterator

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from .services.notion_client import NotionService
from .tools import register_all_tools

load_dotenv()

logging.basicConfig(
    level=logging.DEBUG if os.getenv("DEBUG", "").lower() == "true" else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger(__name__)

_notion: NotionService | None = None


@contextlib.asynccontextmanager
async def lifespan(app: FastMCP) -> AsyncIterator[None]:
    """Manage Notion client lifecycle."""
    global _notion
    logger.info("Starting Notion Assistant MCP server...")

    _notion = NotionService()

    try:
        await _notion.connect()
        logger.info("Connected to Notion API")

        register_all_tools(app, _notion)
        logger.info("Registered tools")

        yield

    except ValueError as e:
        logger.error("Configuration error: %s", e)
        raise
    finally:
        if _notion:
            await _notion.close()
            logger.info("Disconnected from Notion API")


mcp = FastMCP(
    name="notion-assistant",
    lifespan=lifespan,
)


def main() -> None:
    """Entry point for CLI."""
    logger.info("Notion Assistant MCP starting...")

    if not os.getenv("NOTION_API_KEY"):
        logger.error("NOTION_API_KEY environment variable required")
        sys.exit(1)

    mcp.run()


if __name__ == "__main__":
    main()
