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
from ..sidecar.router import get_sidecar_router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Module-level connection manager reference (set during registration)
_connection_manager: HiCADConnectionManager = None


def _maybe_sidecar_result(tool_name: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    router = get_sidecar_router()
    return router.execute_tool(tool_name, payload)


def _ensure_math_loaded():
    """Ensure ISD.Math assembly is loaded for Point2D/Point3D usage."""
    try:
        clr.AddReference("ISD.Math")
    except Exception as exc:
        raise RuntimeError(f"Failed to load ISD.Math assembly: {exc}") from exc


def _ensure_creators_loaded():
    """Ensure HiCAD creators are initialized for factory-backed creators."""
    try:
        clr.AddReference("HiCAD.Creators")
        from HiCAD.Creators import AssemblyInit
        AssemblyInit.InitFactories()
    except Exception as exc:
        logger.warning(f"Failed to initialize HiCAD creators: {exc}")


def _build_point2d_list(points: List[List[float]]):
    """Create a .NET List[Point2D] from a list of [x, y] values."""
    _ensure_math_loaded()
    from System.Collections.Generic import List
    from ISD.Math import Point2D

    dotnet_points = List[Point2D]()
    for x_val, y_val in points:
        point = Point2D()
        point.X = float(x_val)
        point.Y = float(y_val)
        dotnet_points.Add(point)
    return dotnet_points


def _build_point3d_list(points: List[List[float]]):
    """Create a .NET List[Point3D] from a list of [x, y, z] values."""
    _ensure_math_loaded()
    from System.Collections.Generic import List
    from ISD.Math import Point3D

    dotnet_points = List[Point3D]()
    for x_val, y_val, z_val in points:
        point = Point3D()
        point.X = float(x_val)
        point.Y = float(y_val)
        point.Z = float(z_val)
        dotnet_points.Add(point)
    return dotnet_points


def _to_oriented_extent(value: float):
    """Create ISD.BaseTypes.OrientedExtent from a float."""
    try:
        clr.AddReference("ISD.BaseTypes")
    except Exception:
        pass
    from ISD.BaseTypes import OrientedExtent
    return OrientedExtent(float(value))


def _to_radius(value: float):
    """Create ISD.BaseTypes.Radius from a float."""
    try:
        clr.AddReference("ISD.BaseTypes")
    except Exception:
        pass
    from ISD.BaseTypes import Radius
    return Radius(float(value))


def hicad_create_beam(profile: str, height: float, width: Optional[float] = None,
                     position: Optional[List[float]] = None) -> Dict[str, Any]:
    """Create a structural beam in HiCAD."""
    # Default position if not provided
    if position is None:
        position = [0, 0, 0]

    def operation():
        _ensure_creators_loaded()
        if not profile or not isinstance(profile, str):
            raise ValueError("Profile must be a non-empty string")
        if height <= 0:
            raise ValueError("Height must be positive")
        if width is not None and width <= 0:
            raise ValueError("Width must be positive when provided")
        if len(position) != 3:
            raise ValueError("Position must have exactly 3 coordinates [x, y, z]")

        beam_length = float(height)
        section_size = float(width) if width is not None else 100.0

        sidecar_result = _maybe_sidecar_result(
            "hicad_create_beam",
            {
                "profile": profile,
                "height": height,
                "width": width,
                "position": position,
            },
        )
        if sidecar_result is not None:
            return sidecar_result

        # Create context manager for this operation
        ctx_mgr = HiCADContextManager(_connection_manager)

        try:
            # Create and begin an unconstrained context
            context = ctx_mgr.create_unconstrained_context()
            if not context:
                raise Exception("Could not create HiCAD context for beam creation")

            ctx_mgr.begin_context(context)

            try:
                from ISD.CAD.Creators import PathSweepCreator
                from ISD.CAD.Creators.Paths import PolygonCreator

                pos_x, pos_y, pos_z = position
                half = section_size / 2.0

                cross_section_points = [
                    [-half, -half],
                    [half, -half],
                    [half, half],
                    [-half, half],
                    [-half, -half]
                ]
                cross_section = PolygonCreator.CreatePath(_build_point2d_list(cross_section_points))

                sweepline_points = [
                    [pos_x, pos_y, pos_z],
                    [pos_x, pos_y, pos_z + beam_length]
                ]
                sweepline = PolygonCreator.CreatePath(_build_point3d_list(sweepline_points))

                creator = PathSweepCreator()
                creator.CrossSection = cross_section
                creator.Sweepline = sweepline

                beam = context.CreatePart(creator)

                return {
                    "success": True,
                    "beam_id": str(beam.GetHashCode()) if hasattr(beam, 'GetHashCode') else "unknown",
                    "profile": profile,
                    "dimensions": {"height": section_size, "width": section_size, "length": beam_length},
                    "position": position,
                    "message": f"Successfully created beam sweep for profile {profile}"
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
        _ensure_creators_loaded()
        if len(points) < 2:
            raise ValueError("At least 2 points are required to create a path")

        for i, point in enumerate(points):
            if len(point) != 2:
                raise ValueError(f"Point {i} must have exactly 2 coordinates [x, y]")

        sidecar_result = _maybe_sidecar_result(
            "hicad_create_path",
            {"points": points, "closed": closed},
        )
        if sidecar_result is not None:
            return sidecar_result

        ctx_mgr = HiCADContextManager(_connection_manager)

        try:
            context = ctx_mgr.create_unconstrained_context()
            if not context:
                raise Exception("Could not create HiCAD context for path creation")

            ctx_mgr.begin_context(context)

            try:
                from ISD.CAD.Creators.Paths import PolygonCreator

                path_points = points
                if closed and points[0] != points[-1]:
                    path_points = points + [points[0]]

                path = PolygonCreator.CreatePath(_build_point2d_list(path_points))
                return {
                    "success": True,
                    "path_id": str(path.GetHashCode()) if hasattr(path, 'GetHashCode') else "unknown",
                    "point_count": len(points),
                    "closed": closed,
                    "message": f"Successfully created path with {len(points)} points"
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
        _ensure_creators_loaded()
        if not part_type or not isinstance(part_type, str):
            raise ValueError("Part type must be a non-empty string")
        if len(position) != 3:
            raise ValueError("Position must have exactly 3 coordinates [x, y, z]")

        normalized_type = part_type.lower()
        if normalized_type == 'box':
            width = float(parameters.get('width', 100.0))
            height = float(parameters.get('height', 100.0))
            depth = float(parameters.get('depth', 100.0))
            if width <= 0 or height <= 0 or depth <= 0:
                raise ValueError("Box dimensions must be positive")
        elif normalized_type == 'cylinder':
            radius = float(parameters.get('radius', 50.0))
            height = float(parameters.get('height', 100.0))
            if radius <= 0 or height <= 0:
                raise ValueError("Cylinder radius and height must be positive")
        elif normalized_type == 'extrusion':
            profile_points = parameters.get('profile', [])
            height = float(parameters.get('height', 100.0))
            if height <= 0:
                raise ValueError("Extrusion height must be positive")
            if not isinstance(profile_points, list) or len(profile_points) < 3:
                raise ValueError("Extrusion profile must contain at least 3 points")
            for i, point in enumerate(profile_points):
                if len(point) != 2:
                    raise ValueError(f"Profile point {i} must have exactly 2 coordinates [x, y]")
        else:
            raise ValueError(f"Unsupported part type: {part_type}")

        sidecar_result = _maybe_sidecar_result(
            "hicad_create_part",
            {
                "part_type": part_type,
                "parameters": parameters,
                "position": position,
            },
        )
        if sidecar_result is not None:
            return sidecar_result

        ctx_mgr = HiCADContextManager(_connection_manager)

        try:
            context = ctx_mgr.create_unconstrained_context()
            if not context:
                raise Exception("Could not create HiCAD context for part creation")

            ctx_mgr.begin_context(context)

            try:
                if normalized_type == 'box':
                    from ISD.CAD.Creators import BlockCreator

                    creator = BlockCreator()
                    creator.Length = _to_oriented_extent(depth)
                    creator.Width = _to_oriented_extent(width)
                    creator.Height = _to_oriented_extent(height)
                    part = context.CreatePart(creator)

                elif normalized_type == 'cylinder':
                    from ISD.CAD.Creators import CylinderCreator

                    creator = CylinderCreator()
                    creator.Radius = _to_radius(radius)
                    creator.Height = _to_oriented_extent(height)
                    part = context.CreatePart(creator)

                elif normalized_type == 'extrusion':
                    from ISD.CAD.Creators import PathSweepCreator
                    from ISD.CAD.Creators.Paths import PolygonCreator

                    if profile_points[0] != profile_points[-1]:
                        profile_points = profile_points + [profile_points[0]]

                    cross_section = PolygonCreator.CreatePath(_build_point2d_list(profile_points))
                    pos_x, pos_y, pos_z = position
                    sweepline_points = [
                        [pos_x, pos_y, pos_z],
                        [pos_x, pos_y, pos_z + height]
                    ]
                    sweepline = PolygonCreator.CreatePath(_build_point3d_list(sweepline_points))

                    creator = PathSweepCreator()
                    creator.CrossSection = cross_section
                    creator.Sweepline = sweepline
                    part = context.CreatePart(creator)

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


def hicad_query_catalog(table_name: str) -> Dict[str, Any]:
    """Query HiCAD catalog table to retrieve available materials and specifications.

    Args:
        table_name: Name of the catalog table (e.g., 'BASE_SHEETS')

    Returns:
        Dict with:
        - table_id: Catalog table ID
        - columns: List of column names
        - rows: List of rows, each a dict with column values
        - row_count: Number of rows returned
    """

    def operation():
        # Query catalog via sidecar
        sidecar_result = _maybe_sidecar_result(
            "hicad_query_catalog",
            {
                "table_name": table_name,
            },
        )
        if sidecar_result is not None:
            return sidecar_result

        # Fallback: Direct API (requires ISD.CAD.PartSrv assembly)
        try:
            clr.AddReference("ISD.CAD.PartSrv")
            from ISD.CAD.PartSrv import PartSrv
        except Exception as e:
            raise RuntimeError(f"Failed to load ISD.CAD.PartSrv assembly: {e}") from e

        try:
            cat_part_srv = PartSrv()
            table_info = cat_part_srv.GetTable(table_name)

            if table_info is None:
                raise ValueError(f"Catalog table '{table_name}' not found")

            data_table = table_info.GetData()
            rows = []
            column_names = []

            # Extract column names
            for col in data_table.Columns:
                column_names.append(col.ColumnName)

            # Extract all rows
            for data_row in data_table.Rows:
                row_dict = {}
                for col_name in column_names:
                    row_dict[col_name] = data_row[col_name] if data_row[col_name] is not None else ""
                rows.append(row_dict)

            return {
                "success": True,
                "table_name": table_name,
                "table_id": table_info.Id,
                "columns": column_names,
                "rows": rows,
                "row_count": len(rows),
                "message": f"Successfully queried catalog table '{table_name}' ({len(rows)} rows)",
            }
        except Exception as e:
            logger.error(f"Error querying catalog: {e}")
            raise

    return handle_hicad_operation(operation)


def hicad_create_panel(width: float, height: float, thickness: float,
                      flanges: Optional[Dict[str, float]] = None,
                      position: Optional[List[float]] = None,
                      name: Optional[str] = None,
                      standard_id: Optional[int] = None,
                      item_id: Optional[int] = None) -> Dict[str, Any]:
    """Create a parametric sheet-metal panel with flanges in HiCAD.

    Args:
        width: Panel width in mm
        height: Panel height in mm
        thickness: Sheet thickness in mm (ignored if standard_id/item_id provided)
        flanges: Dict of flange definitions {'top': 25, 'bottom': 25, ...}
        position: [x, y, z] coordinates for panel placement
        name: Optional name for the panel
        standard_id: Catalog table ID for semi-finished product (e.g., BASE_SHEETS)
        item_id: Catalog row ID for specific material
    """
    if position is None:
        position = [0, 0, 0]
    if flanges is None:
        flanges = {}

    def operation():
        _ensure_creators_loaded()

        # Validate parameters
        if width <= 0 or height <= 0 or thickness <= 0:
            raise ValueError("Panel width, height, and thickness must be positive")
        if len(position) != 3:
            raise ValueError("Position must have exactly 3 coordinates [x, y, z]")

        # Validate flange lengths
        for side, length in flanges.items():
            if length < 0:
                raise ValueError(f"Flange length for {side} must be non-negative")
            if side.lower() not in ['top', 'bottom', 'left', 'right']:
                raise ValueError(f"Invalid flange side: {side}. Must be 'top', 'bottom', 'left', or 'right'")

        # Try sidecar first (preferred path for sheet metal operations)
        payload = {
            "width": width,
            "height": height,
            "thickness": thickness,
            "flanges": flanges,
            "position": position,
            "name": name,
        }

        # Add optional catalog parameters if provided
        if standard_id is not None:
            payload["standard_id"] = standard_id
        if item_id is not None:
            payload["item_id"] = item_id

        sidecar_result = _maybe_sidecar_result(
            "hicad_create_panel",
            payload,
        )
        if sidecar_result is not None:
            return sidecar_result

        # Fallback: Direct API (requires ISD.CAD.SheetMetal assembly)
        # Note: Sheet metal operations are complex and best handled by sidecar
        # This fallback provides basic functionality only
        ctx_mgr = HiCADContextManager(_connection_manager)

        try:
            context = ctx_mgr.create_unconstrained_context()
            if not context:
                raise Exception("Could not create HiCAD context for panel creation")

            ctx_mgr.begin_context(context)

            try:
                # Load sheet metal creators
                try:
                    clr.AddReference("ISD.CAD.SheetMetal")
                    from ISD.CAD.SheetMetal import BaseSheetCreator2, AttachFlange2
                except Exception as e:
                    raise RuntimeError(f"Failed to load sheet metal assembly: {e}") from e

                # Create base rectangular sheet
                creator = BaseSheetCreator2(
                    _to_oriented_extent(width),
                    _to_oriented_extent(height),
                    _to_oriented_extent(thickness)
                )

                panel = context.CreatePart(creator)
                if not panel:
                    raise Exception("Failed to create base sheet panel")

                panel_id = str(panel.GetHashCode()) if hasattr(panel, 'GetHashCode') else str(panel)
                flanges_applied = {}

                # Apply flanges if specified
                if flanges and hasattr(panel, 'Edges') and panel.Edges:
                    edges = list(panel.Edges)
                    logger.info(f"Found {len(edges)} edges on base sheet")

                    # Map flange sides to edge indices (assumes rectangular sheet)
                    # Edge ordering: 0=bottom, 1=right, 2=top, 3=left
                    flange_config = {
                        'bottom': (0, flanges.get('bottom', 0)),
                        'right': (1, flanges.get('right', 0)),
                        'top': (2, flanges.get('top', 0)),
                        'left': (3, flanges.get('left', 0))
                    }

                    for side, (edge_idx, length) in flange_config.items():
                        if length > 0 and edge_idx < len(edges):
                            try:
                                edge = edges[edge_idx]
                                # Create AttachFlange2 with 90-degree angle
                                flange_modifier = AttachFlange2(
                                    edge,
                                    None,  # Use semi-finished product radius
                                    90.0,  # 90-degree bend
                                    _to_oriented_extent(length),
                                    None,  # No allowance method
                                    AttachFlange2.LengthParam.LengthMode.EntireLength,
                                    AttachFlange2.FittingModeParam.FittingMode.Automatic
                                )
                                panel.Apply(flange_modifier)
                                flanges_applied[side] = length
                                logger.info(f"Applied {side} flange with length {length}mm")
                            except Exception as e:
                                logger.warning(f"Failed to apply {side} flange: {e}")

                return {
                    "success": True,
                    "panel_id": panel_id,
                    "dimensions": {
                        "width": width,
                        "height": height,
                        "thickness": thickness
                    },
                    "flanges": flanges_applied,
                    "position": position,
                    "message": f"Successfully created sheet metal panel {width}×{height}mm with {len(flanges_applied)} flanges"
                }

            finally:
                ctx_mgr.end_context()
                ctx_mgr.cleanup_contexts()

        except Exception as e:
            logger.error(f"Error creating panel: {e}")
            raise

    return handle_hicad_operation(operation)


def hicad_set_hcm_variable(
    name: str,
    value: Any,
    comment: Optional[str] = None,
    part_id: Optional[str] = None
) -> Dict[str, Any]:
    """Create or update an HCM variable for the active part or specified part."""
    def operation():
        if not name or not isinstance(name, str):
            raise ValueError("name must be a non-empty string")
        if value is None:
            raise ValueError("value is required")
        if comment is not None and not isinstance(comment, str):
            raise ValueError("comment must be a string when provided")
        if part_id is not None and not isinstance(part_id, str):
            raise ValueError("part_id must be a string when provided")

        payload: Dict[str, Any] = {"name": name, "value": value}
        if comment is not None:
            payload["comment"] = comment
        if part_id is not None:
            payload["part_id"] = part_id

        sidecar_result = _maybe_sidecar_result("hicad_set_hcm_variable", payload)
        if sidecar_result is None:
            raise RuntimeError("hicad_set_hcm_variable requires the HiCAD sidecar")
        return sidecar_result

    return handle_hicad_operation(operation)


def hicad_apply_hcm_constraint(
    constraint_type: str,
    entity1_id: str,
    entity2_id: Optional[str] = None,
    value: Optional[Any] = None,
    sketch_id: Optional[str] = None
) -> Dict[str, Any]:
    """Apply an HCM constraint between sketch entities."""
    def operation():
        if not constraint_type or not isinstance(constraint_type, str):
            raise ValueError("constraint_type must be a non-empty string")
        if not entity1_id or not isinstance(entity1_id, str):
            raise ValueError("entity1_id must be a non-empty string")
        if entity2_id is not None and not isinstance(entity2_id, str):
            raise ValueError("entity2_id must be a string when provided")
        if sketch_id is not None and not isinstance(sketch_id, str):
            raise ValueError("sketch_id must be a string when provided")
        if value is not None and not isinstance(value, (int, float, str)):
            raise ValueError("value must be a number or string when provided")

        normalized = constraint_type.strip().lower()
        allowed = {"distance_x", "distance_y", "distance_absolute", "coincident", "fix"}
        if normalized not in allowed:
            raise ValueError(f"Unsupported constraint_type: {constraint_type}")
        if normalized != "fix" and not entity2_id:
            raise ValueError("entity2_id is required for this constraint type")

        payload: Dict[str, Any] = {
            "constraint_type": constraint_type,
            "entity1_id": entity1_id,
        }
        if entity2_id is not None:
            payload["entity2_id"] = entity2_id
        if value is not None:
            payload["value"] = value
        if sketch_id is not None:
            payload["sketch_id"] = sketch_id

        sidecar_result = _maybe_sidecar_result("hicad_apply_hcm_constraint", payload)
        if sidecar_result is None:
            raise RuntimeError("hicad_apply_hcm_constraint requires the HiCAD sidecar")
        return sidecar_result

    return handle_hicad_operation(operation)


def hicad_attach_flange(
    part_id: str,
    edge_id: Any,
    length: Any,
    angle: Any,
    bend_radius: Optional[float] = None,
    fitting_mode: Optional[str] = None
) -> Dict[str, Any]:
    """Attach a flange to a selected edge of an existing sheet metal part."""
    def operation():
        if not part_id or not isinstance(part_id, str):
            raise ValueError("part_id must be a non-empty string")
        if edge_id is None:
            raise ValueError("edge_id is required")
        if length is None:
            raise ValueError("length is required")
        if angle is None:
            raise ValueError("angle is required")
        if not isinstance(edge_id, (int, float, str)):
            raise ValueError("edge_id must be a number or string")
        if not isinstance(length, (int, float, str)):
            raise ValueError("length must be a number or string")
        if not isinstance(angle, (int, float, str)):
            raise ValueError("angle must be a number or string")
        if bend_radius is not None and not isinstance(bend_radius, (int, float)):
            raise ValueError("bend_radius must be a number when provided")
        if fitting_mode is not None and not isinstance(fitting_mode, str):
            raise ValueError("fitting_mode must be a string when provided")

        payload: Dict[str, Any] = {
            "part_id": part_id,
            "edge_id": edge_id,
            "length": length,
            "angle": angle,
        }
        if bend_radius is not None:
            payload["bend_radius"] = bend_radius
        if fitting_mode is not None:
            payload["fitting_mode"] = fitting_mode

        sidecar_result = _maybe_sidecar_result("hicad_attach_flange", payload)
        if sidecar_result is None:
            raise RuntimeError("hicad_attach_flange requires the HiCAD sidecar")
        return sidecar_result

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

    mcp.tool(
        name="hicad_create_panel",
        description="Create a parametric sheet-metal panel with flanges in HiCAD"
    )(hicad_create_panel)

    mcp.tool(
        name="hicad_set_hcm_variable",
        description="Create or update an HCM constraint variable in a part"
    )(hicad_set_hcm_variable)

    mcp.tool(
        name="hicad_apply_hcm_constraint",
        description="Apply a geometric HCM constraint between sketch entities"
    )(hicad_apply_hcm_constraint)

    mcp.tool(
        name="hicad_attach_flange",
        description="Attach a flange to a selected edge of an existing sheet metal part"
    )(hicad_attach_flange)

    logger.info("Geometry tools registered successfully")
