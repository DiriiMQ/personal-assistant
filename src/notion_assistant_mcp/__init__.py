"""Notion Assistant MCP Server.

A personal productivity assistant powered by Notion and MCP.
"""
__version__ = "0.1.0"

try:
    from .server import main, mcp
    __all__ = ["mcp", "main", "__version__"]
except ImportError:
    # MCP not installed - only export version
    mcp = None
    main = None
    __all__ = ["__version__"]
