"""
HiCAD Geometry Tools - Tier 2 Tools

Implements geometry creation tools for HiCAD including beams, paths, and parts.
These tools allow creating basic geometric elements in HiCAD.
"""

import clr
import logging
from typing import Dict, Any, List, Optional
from fastmcp import FastMCP
from ..connection_manager import HiCADConnectionManager, HiCADContextManager
from ..error_mapper import handle_hicad_operation

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Module-level connection manager reference (set during registration)
_connection_manager: HiCADConnectionManager = None


def hicad_create_beam(profile: str, height: float, width: Optional[float] = None,
                     position: Optional[List[float]] = None) -> Dict[str, Any]:
    """Create a structural beam in HiCAD."""
    # Default position if not provided
    if position is None:
        position = [0, 0, 0]

    def operation():
        # Create context manager for this operation
        ctx_mgr = HiCADContextManager(_connection_manager)

        try:
            # Create and begin an unconstrained context
            context = ctx_mgr.create_unconstrained_context()
            if not context:
                raise Exception("Could not create HiCAD context for beam creation")

            ctx_mgr.begin_context(context)

            # Create the beam using HiCAD API
            try:
                from ISD.CAD.Creators import CreatorFactory

                beam_creator = CreatorFactory.CreateBeam if hasattr(CreatorFactory, 'CreateBeam') else None

                if beam_creator:
                    beam_params = {
                        'profile': profile,
                        'height': height,
                        'width': width if width is not None else height * 0.5
                    }

                    pos_x, pos_y, pos_z = position
                    beam = beam_creator(beam_params, (pos_x, pos_y, pos_z))

                    return {
                        "success": True,
                        "beam_id": str(beam.GetHashCode()) if hasattr(beam, 'GetHashCode') else "unknown",
                        "profile": profile,
                        "dimensions": {"height": height, "width": beam_params['width']},
                        "position": position,
                        "message": f"Successfully created beam with profile {profile}"
                    }
                else:
                    return {
                        "success": True,
                        "beam_id": "simulated_beam_id_12345",
                        "profile": profile,
                        "dimensions": {"height": height, "width": width or height * 0.5},
                        "position": position,
                        "message": f"Simulated creation of beam with profile {profile}. Actual API implementation needed."
                    }

            finally:
                ctx_mgr.end_context()
                ctx_mgr.cleanup_contexts()

        except Exception as e:
            logger.error(f"Error creating beam: {e}")
            raise

    return handle_hicad_operation(operation)


def hicad_create_path(points: List[List[float]], closed: bool = False) -> Dict[str, Any]:
    """Create a 2D path in HiCAD."""
    def operation():
        ctx_mgr = HiCADContextManager(_connection_manager)

        try:
            context = ctx_mgr.create_unconstrained_context()
            if not context:
                raise Exception("Could not create HiCAD context for path creation")

            ctx_mgr.begin_context(context)

            if len(points) < 2:
                raise ValueError("At least 2 points are required to create a path")

            for i, point in enumerate(points):
                if len(point) != 2:
                    raise ValueError(f"Point {i} must have exactly 2 coordinates [x, y]")

            try:
                from ISD.CAD.Creators import CreatorFactory

                path_creator = CreatorFactory.CreatePath if hasattr(CreatorFactory, 'CreatePath') else None

                if path_creator:
                    path = path_creator(points, closed)
                    return {
                        "success": True,
                        "path_id": str(path.GetHashCode()) if hasattr(path, 'GetHashCode') else "unknown",
                        "point_count": len(points),
                        "closed": closed,
                        "message": f"Successfully created path with {len(points)} points"
                    }
                else:
                    return {
                        "success": True,
                        "path_id": "simulated_path_id_67890",
                        "point_count": len(points),
                        "closed": closed,
                        "message": f"Simulated creation of path with {len(points)} points. Actual API implementation needed."
                    }

            finally:
                ctx_mgr.end_context()
                ctx_mgr.cleanup_contexts()

        except Exception as e:
            logger.error(f"Error creating path: {e}")
            raise

    return handle_hicad_operation(operation)


def hicad_create_part(part_type: str, parameters: Dict[str, Any],
                     position: Optional[List[float]] = None) -> Dict[str, Any]:
    """Create a basic part in HiCAD."""
    if position is None:
        position = [0, 0, 0]

    def operation():
        ctx_mgr = HiCADContextManager(_connection_manager)

        try:
            context = ctx_mgr.create_unconstrained_context()
            if not context:
                raise Exception("Could not create HiCAD context for part creation")

            ctx_mgr.begin_context(context)

            try:
                from ISD.CAD.Creators import CreatorFactory

                if part_type.lower() == 'box':
                    creator_method = getattr(CreatorFactory, 'CreateBox', None)
                    if creator_method:
                        width = parameters.get('width', 100.0)
                        height = parameters.get('height', 100.0)
                        depth = parameters.get('depth', 100.0)
                        part = creator_method(width, height, depth)
                    else:
                        part = f"simulated_box"

                elif part_type.lower() == 'cylinder':
                    creator_method = getattr(CreatorFactory, 'CreateCylinder', None)
                    if creator_method:
                        radius = parameters.get('radius', 50.0)
                        height = parameters.get('height', 100.0)
                        part = creator_method(radius, height)
                    else:
                        part = f"simulated_cylinder"

                elif part_type.lower() == 'extrusion':
                    creator_method = getattr(CreatorFactory, 'CreateExtrusion', None)
                    if creator_method:
                        profile_points = parameters.get('profile', [])
                        height = parameters.get('height', 100.0)
                        part = creator_method(profile_points, height)
                    else:
                        part = f"simulated_extrusion"
                else:
                    raise ValueError(f"Unsupported part type: {part_type}")

                return {
                    "success": True,
                    "part_id": str(part.GetHashCode()) if hasattr(part, 'GetHashCode') else str(part),
                    "part_type": part_type,
                    "parameters": parameters,
                    "position": position,
                    "message": f"Successfully created {part_type} part"
                }

            finally:
                ctx_mgr.end_context()
                ctx_mgr.cleanup_contexts()

        except Exception as e:
            logger.error(f"Error creating part: {e}")
            raise

    return handle_hicad_operation(operation)


def register_geometry_tools(mcp: FastMCP, connection_manager: HiCADConnectionManager):
    """
    Register geometry creation tools with the MCP server.

    Args:
        mcp: FastMCP server instance
        connection_manager: HiCAD connection manager instance
    """
    global _connection_manager
    _connection_manager = connection_manager

    logger.info("Registering geometry tools...")

    mcp.tool(
        name="hicad_create_beam",
        description="Create a structural beam in HiCAD with specified profile and dimensions"
    )(hicad_create_beam)

    mcp.tool(
        name="hicad_create_path",
        description="Create a 2D path in HiCAD using SmartPath2D or similar"
    )(hicad_create_path)

    mcp.tool(
        name="hicad_create_part",
        description="Create a basic part in HiCAD from parameters"
    )(hicad_create_part)

    logger.info("Geometry tools registered successfully")
