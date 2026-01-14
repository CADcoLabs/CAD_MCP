"""HiCAD MCP Server to control HiCAD via its .NET API."""
from __future__ import annotations

import logging
from typing import Any

from .mcp_server import MCPServer


class HicadMCPServer(MCPServer):
    """HiCAD MCP Server."""

    def __init__(self) -> None:
        """Initialise the HiCAD MCP Server."""
        super().__init__(name="hicad_mcp_server", deps=["pythonnet"])
        self._hicad = None

    def connect(self) -> None:
        """Connect to the HiCAD application.

        This method uses pythonnet to load the HiCAD .NET API assemblies and
        connect to the running HiCAD application. The HiCAD DLLs must be
        available in the environment.
        """
        logging.info("Connecting to HiCAD...")
        try:
            import clr

            # TODO: The user needs to provide the path to the HiCAD DLLs.
            # For example: clr.AddReference("C:/HICAD/2023/exe/ISD.Core.API")
            # clr.AddReference("C:/HICAD/2023/exe/ISD.Scripting")
            # clr.AddReference("C:/HICAD/2023/exe/ISD.BaseTypes")
            # clr.AddReference("C:/HICAD/2023/exe/HiCAD.Data")

            from ISD.Scripting import ScriptBase

            self._hicad = ScriptBase.BaseContext
            if self._hicad is None:
                raise ConnectionError("Failed to get HiCAD context. Is HiCAD running?")
            logging.info("Connected to HiCAD.")
        except Exception as e:
            logging.error(f"Failed to connect to HiCAD: {e}")
            raise ConnectionAbortedError from e

    def cleanup(self) -> None:
        """Clean up the HiCAD connection."""
        logging.info("Cleaning up HiCAD connection...")
        self._hicad = None
        logging.info("Cleaned up HiCAD connection.")

    def list_tools(self) -> list[Any]:
        """List the available tools."""
        return [
            {
                "name": "get_version",
                "description": "Get the HiCAD version.",
                "args": [],
            }
        ]

    def call_tool(self, tool_name: str, tool_args: dict[str, Any]) -> Any:
        """Call a tool."""
        if tool_name == "get_version":
            if not self._hicad:
                raise ConnectionError("Not connected to HiCAD.")
            return self._hicad.Configuration.GetProductVersionString()
        raise NotImplementedError(f"Tool '{tool_name}' not found.")

