"""
Feature Tree Tools for HiCAD MCP Server

Provides read-only access to the HiCAD Feature Tree (construction history) for parts.
These tools depend on the in-process HiCAD sidecar for accurate feature data.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from fastmcp import FastMCP

from ..connection_manager import HiCADConnectionError, HiCADConnectionManager
from ..error_mapper import handle_hicad_operation
from ..sidecar.router import get_sidecar_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_connection_manager: Optional[HiCADConnectionManager] = None


def _require_sidecar_result(tool_name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Invoke a sidecar tool and require a response."""
    router = get_sidecar_router()
    result = router.execute_tool(tool_name, payload)
    if result is None:
        raise HiCADConnectionError(
            "Feature tree tools require the HiCAD sidecar. "
            "Ensure HiCAD is running and HICAD_SIDECAR_MODE is not 'off'."
        )
    return result


def hicad_get_feature_tree(part_name: Optional[str] = None) -> Dict[str, Any]:
    """List all features in a part's feature tree."""

    def operation():
        if part_name is not None and not isinstance(part_name, str):
            raise ValueError("part_name must be a string when provided")

        payload: Dict[str, Any] = {"part_name": part_name}
        return _require_sidecar_result("hicad_get_feature_tree", payload)

    return handle_hicad_operation(operation)


def hicad_get_feature_details(feature_id: int, part_name: Optional[str] = None) -> Dict[str, Any]:
    """Get detailed information about a specific feature."""

    def operation():
        if feature_id is None:
            raise ValueError("feature_id is required")
        if isinstance(feature_id, bool):
            raise ValueError("feature_id must be an integer")

        try:
            feature_id_int = int(feature_id)
        except Exception as exc:  # pylint: disable=broad-except
            raise ValueError("feature_id must be an integer") from exc

        if feature_id_int < 0:
            raise ValueError("feature_id must be non-negative")

        if part_name is not None and not isinstance(part_name, str):
            raise ValueError("part_name must be a string when provided")

        payload: Dict[str, Any] = {"feature_id": feature_id_int, "part_name": part_name}
        return _require_sidecar_result("hicad_get_feature_details", payload)

    return handle_hicad_operation(operation)


def register_feature_tools(mcp: FastMCP, connection_manager: HiCADConnectionManager):
    """Register feature tree tools with the MCP server."""
    global _connection_manager
    _connection_manager = connection_manager

    logger.info("Registering feature tree tools...")

    mcp.tool(
        name="hicad_get_feature_tree",
        description="List all features in a HiCAD part's feature tree",
    )(hicad_get_feature_tree)

    mcp.tool(
        name="hicad_get_feature_details",
        description="Get detailed information about a specific HiCAD feature",
    )(hicad_get_feature_details)

    logger.info("Feature tree tools registered successfully")
