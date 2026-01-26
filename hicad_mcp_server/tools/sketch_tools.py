"""
HiCAD Sketch Tools - Tier 2 Tools

Implements tools for creating and manipulating 2D sketches in HiCAD.
These tools enable the "Super Panel" workflow by allowing programmatic sketch creation
and constraint application.
"""

import logging
from typing import Dict, Any, List, Optional
from fastmcp import FastMCP
from ..connection_manager import HiCADConnectionManager
from ..error_mapper import handle_hicad_operation
from ..sidecar.router import get_sidecar_router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Module-level connection manager reference
_connection_manager: HiCADConnectionManager = None


def _maybe_sidecar_result(tool_name: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    router = get_sidecar_router()
    return router.execute_tool(tool_name, payload)


def hicad_create_sketch(plane: str = "XY", parent_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Create a new 2D sketch on specified construction plane.
    
    Args:
        plane: Construction plane ("XY", "XZ", "YZ"). Defaults to "XY".
        parent_id: Optional ID of parent assembly. If omitted, uses active assembly.
    """
    def operation():
        payload = {
            "plane": plane,
        }
        if parent_id:
            payload["parent_id"] = parent_id

        # Sketches must be created via sidecar to ensure proper UI state/threading
        sidecar_result = _maybe_sidecar_result("hicad_create_sketch", payload)
        if sidecar_result is None:
            raise RuntimeError("hicad_create_sketch requires the HiCAD sidecar connection")
        return sidecar_result

    return handle_hicad_operation(operation)


def hicad_draw_line(start: List[float], end: List[float],
                    sketch_id: Optional[str] = None,
                    auxiliary: bool = False) -> Dict[str, Any]:
    """
    Draw a line segment in the active or specified sketch.
    
    Args:
        start: [x, y] coordinates of start point
        end: [x, y] coordinates of end point
        sketch_id: Optional ID of target sketch. If omitted, uses active sketch.
        auxiliary: If True, marks line as construction geometry (if supported).
    """
    def operation():
        if len(start) != 2 or len(end) != 2:
            raise ValueError("Start and end points must have exactly 2 coordinates [x, y]")

        payload = {
            "start": start,
            "end": end,
            "auxiliary": auxiliary
        }
        if sketch_id:
            payload["sketch_id"] = sketch_id

        sidecar_result = _maybe_sidecar_result("hicad_draw_line", payload)
        if sidecar_result is None:
            raise RuntimeError("hicad_draw_line requires the HiCAD sidecar connection")
        return sidecar_result

    return handle_hicad_operation(operation)


def hicad_draw_polygon(points: List[List[float]],
                       sketch_id: Optional[str] = None,
                       closed: bool = True) -> Dict[str, Any]:
    """
    Draw a multi-point polygon in sketch.
    
    Args:
        points: List of [x, y] coordinates
        sketch_id: Optional ID of target sketch.
        closed: If True, connects last point to first point.
    """
    def operation():
        if len(points) < 2:
            raise ValueError("Polygon must have at least 2 points")
        
        for p in points:
            if len(p) != 2:
                raise ValueError("All points must have [x, y] coordinates")

        payload = {
            "points": points,
            "closed": closed
        }
        if sketch_id:
            payload["sketch_id"] = sketch_id

        sidecar_result = _maybe_sidecar_result("hicad_draw_polygon", payload)
        if sidecar_result is None:
            raise RuntimeError("hicad_draw_polygon requires the HiCAD sidecar connection")
        return sidecar_result

    return handle_hicad_operation(operation)


def hicad_auto_dimension_sketch(sketch_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Apply automatic dimensioning/constraints to sketch.
    This attempts to fully constrain the sketch geometry.
    """
    def operation():
        payload = {}
        if sketch_id:
            payload["sketch_id"] = sketch_id

        sidecar_result = _maybe_sidecar_result("hicad_auto_dimension_sketch", payload)
        if sidecar_result is None:
            raise RuntimeError("hicad_auto_dimension_sketch requires the HiCAD sidecar connection")
        return sidecar_result

    return handle_hicad_operation(operation)


def register_sketch_tools(mcp: FastMCP, connection_manager: HiCADConnectionManager):
    """
    Register sketch tools with the MCP server.
    """
    global _connection_manager
    _connection_manager = connection_manager

    logger.info("Registering sketch tools...")

    mcp.tool(
        name="hicad_create_sketch",
        description="Create a new 2D sketch on specified construction plane"
    )(hicad_create_sketch)

    mcp.tool(
        name="hicad_draw_line",
        description="Draw a line in the active or specified sketch"
    )(hicad_draw_line)

    mcp.tool(
        name="hicad_draw_polygon",
        description="Draw a multi-point polygon in sketch"
    )(hicad_draw_polygon)

    mcp.tool(
        name="hicad_auto_dimension_sketch",
        description="Apply automatic dimensioning/constraints to sketch"
    )(hicad_auto_dimension_sketch)
    
    logger.info("Sketch tools registered successfully")
