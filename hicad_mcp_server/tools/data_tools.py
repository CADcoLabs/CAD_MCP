"""
HiCAD Data Tools - Tier 3 Tools (Optional)

Implements data query tools for HiCAD including part queries, property access, and assembly traversal.
These tools allow querying and retrieving data from HiCAD models.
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

# Module-level connection manager reference
_connection_manager: HiCADConnectionManager = None


def _maybe_sidecar_result(tool_name: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    router = get_sidecar_router()
    return router.execute_tool(tool_name, payload)


def _ensure_data_loaded():
    """Ensure HiCAD data assembly factories are initialized."""
    try:
        clr.AddReference("HiCAD.Data")
        from HiCAD.Data import AssemblyInit
        AssemblyInit.InitFactories()
    except Exception as exc:
        logger.warning(f"Failed to initialize HiCAD data factories: {exc}")


def hicad_query_parts(filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Query parts in the current HiCAD document."""
    def operation():
        _ensure_data_loaded()
        sidecar_result = _maybe_sidecar_result(
            "hicad_query_parts",
            {"filters": filters or {}},
        )
        if sidecar_result is not None:
            return sidecar_result
        # Create context manager for this operation
        ctx_mgr = HiCADContextManager(_connection_manager)
        
        try:
            # Create and begin an unconstrained context
            context = ctx_mgr.create_unconstrained_context()
            if not context:
                raise Exception("Could not create HiCAD context for part query")
            
            ctx_mgr.begin_context(context)
            
            # Query parts using HiCAD API
            try:
                # Access MainAssembly from context
                root_assembly = None
                if hasattr(context, 'MainAssembly'):
                    root_assembly = context.MainAssembly
                elif hasattr(context, 'ActivePart'):
                    root_assembly = context.ActivePart
                
                parts = []
                
                if root_assembly:
                    # Helper to traverse
                    def collect_parts(node):
                        if node is None:
                            return
                        
                        # Extract basic info
                        part_info = {
                            "id": str(node.GetHashCode()),
                            "name": getattr(node, 'Name', 'unnamed'),
                            "type": type(node).__name__
                        }
                        
                        # Add material if available
                        if hasattr(node, 'Material'):
                            part_info["material"] = str(node.Material)
                            
                        parts.append(part_info)
                        
                        # Traverse children
                        # Check for SubParts property (common in HiCAD API)
                        if hasattr(node, 'SubParts'):
                            for child in node.SubParts:
                                collect_parts(child)
                        # Fallback or additional check for Parts property
                        elif hasattr(node, 'Parts'):
                            for child in node.Parts:
                                collect_parts(child)
                    
                    collect_parts(root_assembly)
                
                # Filter results
                result_parts = []
                for part in parts:
                    if filters:
                        matches = True
                        for key, value in filters.items():
                            if part.get(key) != value:
                                matches = False
                                break
                        if not matches:
                            continue
                    result_parts.append(part)
                
                return {
                    "success": True,
                    "parts": result_parts,
                    "count": len(result_parts),
                    "filters_applied": filters or {}
                }
                
            finally:
                # Always end and clean up the context
                ctx_mgr.end_context()
                ctx_mgr.cleanup_contexts()
                
        except Exception as e:
            logger.error(f"Error querying parts: {e}")
            raise
    
    return handle_hicad_operation(operation)


def hicad_get_part_properties(part_id: str) -> Dict[str, Any]:
    """Get detailed properties for a specific part."""
    def operation():
        _ensure_data_loaded()
        sidecar_result = _maybe_sidecar_result(
            "hicad_get_part_properties",
            {"part_id": part_id},
        )
        if sidecar_result is not None:
            return sidecar_result
        # Create context manager for this operation
        ctx_mgr = HiCADContextManager(_connection_manager)
        
        try:
            # Create and begin an unconstrained context
            context = ctx_mgr.create_unconstrained_context()
            if not context:
                raise Exception("Could not create HiCAD context for part properties")
            
            ctx_mgr.begin_context(context)
            
            # Get part properties using HiCAD API
            try:
                root_assembly = getattr(context, 'MainAssembly', getattr(context, 'ActivePart', None))
                
                found_node = None
                
                # Traverse to find node by ID (GetHashCode)
                # Using a stack for iterative traversal to avoid recursion limits
                if root_assembly:
                    stack = [root_assembly]
                    while stack:
                        node = stack.pop()
                        if str(node.GetHashCode()) == part_id:
                            found_node = node
                            break
                        
                        if hasattr(node, 'SubParts'):
                            stack.extend(node.SubParts)
                        elif hasattr(node, 'Parts'):
                            stack.extend(node.Parts)
                
                if not found_node:
                    raise ValueError(f"Part with ID {part_id} not found")
                
                # Extract properties
                properties = {
                    "id": part_id,
                    "name": getattr(found_node, 'Name', 'unnamed'),
                    "type": type(found_node).__name__,
                    "material": str(getattr(found_node, 'Material', 'Unknown'))
                }
                
                # Try to get BoundingBox
                if hasattr(found_node, 'BoundingBox'):
                    bbox = found_node.BoundingBox
                    # Assuming Box3D or similar with Min/Max properties
                    if bbox:
                        properties["bounding_box"] = {
                            "min": [bbox.MinX, bbox.MinY, bbox.MinZ] if hasattr(bbox, 'MinX') else "unknown",
                            "max": [bbox.MaxX, bbox.MaxY, bbox.MaxZ] if hasattr(bbox, 'MaxX') else "unknown"
                        }
                
                return {
                    "success": True,
                    "part_id": part_id,
                    "properties": properties,
                    "message": f"Retrieved properties for part {part_id}"
                }
                
            finally:
                # Always end and clean up the context
                ctx_mgr.end_context()
                ctx_mgr.cleanup_contexts()
                
        except Exception as e:
            logger.error(f"Error getting part properties: {e}")
            raise
    
    return handle_hicad_operation(operation)


def hicad_traverse_assembly(assembly_id: Optional[str] = None, max_depth: int = 5) -> Dict[str, Any]:
    """Traverse the assembly structure in HiCAD."""
    def operation():
        _ensure_data_loaded()
        sidecar_result = _maybe_sidecar_result(
            "hicad_traverse_assembly",
            {"assembly_id": assembly_id, "max_depth": max_depth},
        )
        if sidecar_result is not None:
            return sidecar_result
        # Create context manager for this operation
        ctx_mgr = HiCADContextManager(_connection_manager)
        
        try:
            # Create and begin an unconstrained context
            context = ctx_mgr.create_unconstrained_context()
            if not context:
                raise Exception("Could not create HiCAD context for assembly traversal")
            
            ctx_mgr.begin_context(context)
            
            # Traverse assembly using HiCAD API
            try:
                root_assembly = getattr(context, 'MainAssembly', getattr(context, 'ActivePart', None))
                
                start_node = root_assembly
                
                # If assembly_id provided, find it first
                if assembly_id and root_assembly:
                    # Find specific node
                    found = None
                    stack = [root_assembly]
                    while stack:
                        node = stack.pop()
                        if str(node.GetHashCode()) == assembly_id:
                            found = node
                            break
                        if hasattr(node, 'SubParts'):
                            stack.extend(node.SubParts)
                        elif hasattr(node, 'Parts'):
                            stack.extend(node.Parts)
                    if found:
                        start_node = found
                    else:
                        raise ValueError(f"Assembly with ID {assembly_id} not found")
                
                if not start_node:
                        return {
                        "success": True,
                        "assembly_structure": {},
                        "message": "No active assembly found"
                    }

                def build_tree(node, current_depth):
                    if current_depth > max_depth:
                        return {
                            "id": str(node.GetHashCode()),
                            "name": getattr(node, 'Name', 'unnamed'),
                            "max_depth_reached": True
                        }
                    
                    tree_node = {
                        "id": str(node.GetHashCode()),
                        "name": getattr(node, 'Name', 'unnamed'),
                        "type": type(node).__name__,
                        "children": []
                    }
                    
                    children = []
                    if hasattr(node, 'SubParts'):
                        children = node.SubParts
                    elif hasattr(node, 'Parts'):
                        children = node.Parts
                        
                    for child in children:
                        tree_node["children"].append(build_tree(child, current_depth + 1))
                        
                    return tree_node

                structure = build_tree(start_node, 0)
                
                return {
                    "success": True,
                    "assembly_structure": structure,
                    "max_depth_used": max_depth,
                    "assembly_id": assembly_id or "root"
                }
                
            finally:
                # Always end and clean up the context
                ctx_mgr.end_context()
                ctx_mgr.cleanup_contexts()
                
        except Exception as e:
            logger.error(f"Error traversing assembly: {e}")
            raise
    
    return handle_hicad_operation(operation)


def register_data_tools(mcp: FastMCP, connection_manager: HiCADConnectionManager):
    """
    Register data query tools with the MCP server.
    
    Args:
        mcp: FastMCP server instance
        connection_manager: HiCAD connection manager instance
    """
    global _connection_manager
    _connection_manager = connection_manager
    
    logger.info("Registering data tools...")
    
    # Register hicad_query_parts tool
    mcp.tool(
        name="hicad_query_parts",
        description="Query parts in the current HiCAD document with optional filters"
    )(hicad_query_parts)

    # Register hicad_get_part_properties tool
    mcp.tool(
        name="hicad_get_part_properties",
        description="Get detailed properties for a specific part in HiCAD"
    )(hicad_get_part_properties)

    # Register hicad_traverse_assembly tool
    mcp.tool(
        name="hicad_traverse_assembly",
        description="Traverse the assembly structure in HiCAD and return hierarchical information"
    )(hicad_traverse_assembly)

    logger.info("Data tools registered successfully")
