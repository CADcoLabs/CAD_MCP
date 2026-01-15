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


def register_version_tools(mcp: FastMCP, connection_manager: HiCADConnectionManager):
    """
    Register version-related tools with the MCP server.
    
    Args:
        mcp: FastMCP server instance
        connection_manager: HiCAD connection manager instance
    """
    logger.info("Registering version tools...")
    
    # Register hicad_get_version tool
    @mcp.tool(
        name="hicad_get_version",
        description="Returns HiCAD version information",
        parameters={
            "type": "object",
            "properties": {},
            "required": []
        }
    )
    def hicad_get_version(**kwargs) -> Dict[str, Any]:
        """Get HiCAD version information."""
        def operation():
            # Access HiCAD version through ScriptBase
            from ISD.Scripting import Session
            version = Session.Version if hasattr(Session, 'Version') else "Unknown"
            
            return {
                "version": str(version),
                "api_path": connection_manager._hicad_api_path,
                "connected": connection_manager.is_connected()
            }
        
        return handle_hicad_operation(operation)

    # Register hicad_get_session_info tool
    @mcp.tool(
        name="hicad_get_session_info",
        description="Returns HiCAD session state and connection health",
        parameters={
            "type": "object",
            "properties": {},
            "required": []
        }
    )
    def hicad_get_session_info(**kwargs) -> Dict[str, Any]:
        """Get HiCAD session information and connection health."""
        def operation():
            # Get session information
            session_info = {
                "connected": connection_manager.is_connected(),
                "connection_state": connection_manager.get_state().value,
                "health_check": connection_manager.health_check(),
                "last_error": connection_manager._last_error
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
            
            return session_info
        
        return handle_hicad_operation(operation)

    # Register hicad_list_assemblies tool
    @mcp.tool(
        name="hicad_list_assemblies",
        description="Lists loaded HiCAD assemblies for debugging purposes",
        parameters={
            "type": "object",
            "properties": {},
            "required": []
        }
    )
    def hicad_list_assemblies(**kwargs) -> Dict[str, Any]:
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

    logger.info("Version tools registered successfully")