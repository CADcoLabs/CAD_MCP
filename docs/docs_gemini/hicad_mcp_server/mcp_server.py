"""Base class for MCP Servers."""
from __future__ import annotations

from typing import Any


class MCPServer:
    """Base class for MCP Servers."""

    def __init__(self, name: str, deps: list[str]) -> None:
        """Initialise the MCP Server."""
        self.name = name
        self.deps = deps

    def connect(self) -> None:
        """Connect to the application."""
        raise NotImplementedError

    def cleanup(self) -> None:
        """Clean up the connection."""
        raise NotImplementedError

    def list_tools(self) -> list[Any]:
        """List the available tools."""
        raise NotImplementedError

    def call_tool(self, tool_name: str, tool_args: dict[str, Any]) -> Any:
        """Call a tool."""
        raise NotImplementedError
