"""
HiCAD Version Tools - Tier 1 Tools

Implements version, session, and assembly information tools for HiCAD.
These are foundational tools that provide basic system information.
"""

import clr
import logging
from typing import Dict, Any
from fastmcp import FastMCP
from ..connection_manager import HiCADConnectionManager
from ..error_mapper import handle_hicad_operation

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Module-level connection manager reference (set during registration)
_connection_manager: HiCADConnectionManager = None


def hicad_get_version() -> Dict[str, Any]:
    """Get HiCAD version information."""
    def operation():
        # Access HiCAD version through ScriptBase
        version = "Unknown"
        try:
            from ISD.Scripting import Session
            if hasattr(Session, 'Version'):
                version = Session.Version
        except Exception:
            try:
                import win32com.client.dynamic as dyn
                version = dyn.Dispatch("HiCAD.CadClickInterface").GetVersion()
            except Exception as exc:
                logger.warning(f"COM version lookup failed: {exc}")

        return {
            "version": str(version),
            "api_path": _connection_manager._hicad_api_path if _connection_manager else "unknown",
            "connected": _connection_manager.is_connected() if _connection_manager else False
        }

    return handle_hicad_operation(operation)


def hicad_get_session_info() -> Dict[str, Any]:
    """Get HiCAD session information and connection health."""
    def operation():
        # Get session information
        session_info = {
            "connected": _connection_manager.is_connected() if _connection_manager else False,
            "connection_state": _connection_manager.get_state().value if _connection_manager else "unknown",
            "health_check": _connection_manager.health_check() if _connection_manager else False,
            "last_error": _connection_manager._last_error if _connection_manager else None
        }

        # Try to get additional session details if available
        try:
            from ISD.Scripting import Session
            if hasattr(Session, 'ActiveDocument'):
                session_info["active_document"] = str(Session.ActiveDocument)
            if hasattr(Session, 'UserName'):
                session_info["username"] = str(Session.UserName)
        except Exception as e:
            logger.warning(f"Could not get extended session info: {e}")
            try:
                import win32com.client.dynamic as dyn
                session_info["active_document"] = dyn.Dispatch(
                    "HiCAD.InternalInterface"
                ).GetCurrentDrawingName()
            except Exception as exc:
                logger.warning(f"COM session lookup failed: {exc}")

        return session_info

    return handle_hicad_operation(operation)


def hicad_list_assemblies() -> Dict[str, Any]:
    """List loaded HiCAD assemblies."""
    def operation():
        # Get loaded assemblies
        loaded_assemblies = []

        try:
            # Get list of loaded assemblies from clr
            import System
            assemblies = System.AppDomain.CurrentDomain.GetAssemblies()

            for assembly in assemblies:
                assembly_name = assembly.GetName().Name
                if 'ISD' in assembly_name or 'HiCAD' in assembly_name:
                    loaded_assemblies.append({
                        "name": assembly_name,
                        "full_name": str(assembly.FullName),
                        "location": assembly.Location if assembly.Location else "In-memory"
                    })
        except Exception as e:
            logger.warning(f"Could not get detailed assembly info: {e}")
            # Fallback to basic assembly list
            loaded_assemblies = ["ISD.Scripting", "ISD.CAD.Contexts", "ISD.CAD.Creators",
                                "ISD.CAD.Data", "ISD.CAD.IO"]

        return {
            "loaded_assemblies": loaded_assemblies,
            "total_count": len(loaded_assemblies)
        }

    return handle_hicad_operation(operation)


def register_version_tools(mcp: FastMCP, connection_manager: HiCADConnectionManager):
    """
    Register version-related tools with the MCP server.

    Args:
        mcp: FastMCP server instance
        connection_manager: HiCAD connection manager instance
    """
    global _connection_manager
    _connection_manager = connection_manager

    logger.info("Registering version tools...")

    # Register tools with MCP using the decorator
    mcp.tool(
        name="hicad_get_version",
        description="Returns HiCAD version information"
    )(hicad_get_version)

    mcp.tool(
        name="hicad_get_session_info",
        description="Returns HiCAD session state and connection health"
    )(hicad_get_session_info)

    mcp.tool(
        name="hicad_list_assemblies",
        description="Lists loaded HiCAD assemblies for debugging purposes"
    )(hicad_list_assemblies)

    logger.info("Version tools registered successfully")
