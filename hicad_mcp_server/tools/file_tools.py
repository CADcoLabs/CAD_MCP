"""
HiCAD File Tools - Tier 4 Tools (Optional)

Implements file operations for HiCAD including import and export functionality.
These tools allow importing and exporting various file formats in HiCAD.
"""

import clr
import logging
import os
from typing import Dict, Any, Optional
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


def _ensure_io_loaded():
    """Ensure ISD.CAD.IO assembly is loaded for file operations."""
    try:
        clr.AddReference("HiCAD.IO")
        try:
            from HiCAD.IO import AssemblyInit
            AssemblyInit.InitFactories()
        except Exception as exc:
            logger.warning("Failed to initialize HiCAD IO factories: %s", exc)
    except Exception as exc:
        logger.warning("Failed to load HiCAD.IO assembly: %s", exc)

    try:
        clr.AddReference("ISD.CAD.IO")
    except Exception as exc:
        raise RuntimeError(f"Failed to load ISD.CAD.IO assembly: {exc}") from exc

    try:
        clr.AddReference("ISD.CAD.Data")
    except Exception as exc:
        logger.warning("Failed to load ISD.CAD.Data assembly: %s", exc)


def _normalize_file_format(file_format: str) -> str:
    if not file_format or not isinstance(file_format, str):
        raise ValueError("file_format must be a non-empty string")
    return file_format.strip().lower()


def _normalize_options(options: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if options is None:
        return {}
    if not isinstance(options, dict):
        raise ValueError("options must be a dictionary when provided")
    return options


def _validate_file_path(file_path: str) -> str:
    if not file_path or not isinstance(file_path, str):
        raise ValueError("file_path must be a non-empty string")
    return file_path


def _normalize_export_scope(export_scope: str) -> str:
    if not export_scope or not isinstance(export_scope, str):
        raise ValueError("export_scope must be a non-empty string")
    normalized_scope = export_scope.strip().lower()
    if normalized_scope not in ("document", "selection"):
        raise ValueError(f"Unsupported export_scope: {export_scope}")
    return normalized_scope


def _get_selected_nodes(context):
    if not hasattr(context, "ActiveScene") or context.ActiveScene is None:
        raise ValueError("No active scene available for selection export")

    scene = context.ActiveScene
    if not hasattr(scene, "SelectedNodes"):
        raise ValueError("Active scene does not expose SelectedNodes")

    selected_nodes = scene.SelectedNodes
    count = None
    if hasattr(selected_nodes, "Count"):
        count = selected_nodes.Count
    elif hasattr(selected_nodes, "__len__"):
        count = len(selected_nodes)

    if count is not None and count == 0:
        raise ValueError("No selected nodes available for selection export")

    return selected_nodes


def _build_import_settings(file_format: str, options: Dict[str, Any]):
    _ensure_io_loaded()
    from ISD.CAD.IO import FileIO, StepImportSettings, DXFImportSettings, CADfixImportSettings

    normalized_format = _normalize_file_format(file_format)

    if normalized_format in ("step", "stp"):
        return FileIO, StepImportSettings()

    if normalized_format in ("dxf", "dwg"):
        settings = DXFImportSettings()
        config_file = options.get("configuration_file")
        if config_file:
            settings.ConfigurationFile = config_file
        return FileIO, settings

    if normalized_format in ("iges", "igs"):
        settings = CADfixImportSettings()
        settings.Format = CADfixImportSettings.FileFormat.IGES
        return FileIO, settings

    raise ValueError(f"Unsupported format: {file_format}")


def _build_export_settings(file_format: str, export_scope: str, context):
    _ensure_io_loaded()
    from ISD.CAD.IO import FileIO, StepExportSettings, CADfixExportSettings

    normalized_format = _normalize_file_format(file_format)
    normalized_scope = _normalize_export_scope(export_scope)

    if normalized_format in ("step", "stp"):
        if normalized_scope == "selection":
            selected_nodes = _get_selected_nodes(context)
            return FileIO, StepExportSettings(selected_nodes)
        return FileIO, StepExportSettings()

    if normalized_format in ("dxf", "dwg", "iges", "igs"):
        settings = CADfixExportSettings()
        format_map = {
            "dxf": CADfixExportSettings.FileFormat.DXF,
            "dwg": CADfixExportSettings.FileFormat.DWG,
            "iges": CADfixExportSettings.FileFormat.IGES,
            "igs": CADfixExportSettings.FileFormat.IGES,
        }
        settings.Format = format_map[normalized_format]

        if normalized_scope == "selection":
            settings.Nodes = _get_selected_nodes(context)

        return FileIO, settings

    raise ValueError(f"Unsupported format: {file_format}")


def hicad_import_file(file_path: str, file_format: str,
                      options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Import a file into HiCAD."""
    def operation():
        sidecar_result = _maybe_sidecar_result(
            "hicad_import_file",
            {"file_path": file_path, "file_format": file_format, "options": options or {}},
        )
        if sidecar_result is not None:
            return sidecar_result
        ctx_mgr = HiCADContextManager(_connection_manager)

        try:
            context = ctx_mgr.create_unconstrained_context()
            if not context:
                raise Exception("Could not create HiCAD context for file import")

            ctx_mgr.begin_context(context)

            try:
                options_dict = _normalize_options(options)
                file_path_value = _validate_file_path(file_path)

                if not os.path.exists(file_path_value):
                    raise FileNotFoundError(f"File not found: {file_path_value}")

                file_io, settings = _build_import_settings(file_format, options_dict)
                result = file_io.Load(file_path_value, settings)

                if hasattr(context, "EnforceBrowserUpdate"):
                    context.EnforceBrowserUpdate()

                imported_id = None
                imported_type = None
                if result is not None:
                    imported_type = type(result).__name__
                    if hasattr(result, "GetHashCode"):
                        imported_id = str(result.GetHashCode())

                return {
                    "success": True,
                    "file_path": file_path_value,
                    "file_format": file_format,
                    "imported_entity_id": imported_id,
                    "imported_entity_type": imported_type,
                    "message": f"Successfully imported {file_format.upper()} file: {file_path_value}"
                }

            finally:
                ctx_mgr.end_context()
                ctx_mgr.cleanup_contexts()

        except Exception as e:
            logger.error(f"Error importing file: {e}")
            raise

    return handle_hicad_operation(operation)


def hicad_export_file(file_path: str, file_format: str,
                      export_scope: str = "document",
                      options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Export current document or selected entities to a file format."""
    def operation():
        sidecar_result = _maybe_sidecar_result(
            "hicad_export_file",
            {
                "file_path": file_path,
                "file_format": file_format,
                "export_scope": export_scope,
                "options": options or {},
            },
        )
        if sidecar_result is not None:
            return sidecar_result
        ctx_mgr = HiCADContextManager(_connection_manager)

        try:
            context = ctx_mgr.create_unconstrained_context()
            if not context:
                raise Exception("Could not create HiCAD context for file export")

            ctx_mgr.begin_context(context)

            try:
                options_dict = _normalize_options(options)
                file_path_value = _validate_file_path(file_path)
                _normalize_export_scope(export_scope)

                if os.path.isdir(file_path_value):
                    raise ValueError(f"file_path must be a file path, not a directory: {file_path_value}")

                overwrite = bool(options_dict.get("overwrite", False))
                if os.path.exists(file_path_value) and not overwrite:
                    raise ValueError(
                        "file_path already exists; set options.overwrite to true to replace it"
                    )

                output_dir = os.path.dirname(file_path_value)
                if output_dir:
                    os.makedirs(output_dir, exist_ok=True)

                file_io, settings = _build_export_settings(file_format, export_scope, context)
                file_io.Save(file_path_value, settings)

                if not os.path.exists(file_path_value):
                    raise RuntimeError("Export failed - file was not created")

                file_size = os.path.getsize(file_path_value)

                return {
                    "success": True,
                    "file_path": file_path_value,
                    "file_format": file_format,
                    "export_scope": export_scope,
                    "file_size_bytes": file_size,
                    "message": f"Successfully exported to {file_format.upper()} file: {file_path_value}"
                }

            finally:
                ctx_mgr.end_context()
                ctx_mgr.cleanup_contexts()

        except Exception as e:
            logger.error(f"Error exporting file: {e}")
            raise

    return handle_hicad_operation(operation)


def register_file_tools(mcp: FastMCP, connection_manager: HiCADConnectionManager):
    """
    Register file operation tools with the MCP server.

    Args:
        mcp: FastMCP server instance
        connection_manager: HiCAD connection manager instance
    """
    global _connection_manager
    _connection_manager = connection_manager

    logger.info("Registering file tools...")

    mcp.tool(
        name="hicad_import_file",
        description="Import a file into HiCAD (STEP, DXF, DWG, etc.)"
    )(hicad_import_file)

    mcp.tool(
        name="hicad_export_file",
        description="Export current document or selected entities to a file format"
    )(hicad_export_file)

    logger.info("File tools registered successfully")
