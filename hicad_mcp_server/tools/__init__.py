"""
HiCAD MCP Tool Registry

Registers all available HiCAD tools with the MCP server.
Provides a centralized way to register and manage tools.
"""

import logging
from typing import Any
from fastmcp import FastMCP
from ..connection_manager import HiCADConnectionManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def register_all_tools(mcp: FastMCP, connection_manager: HiCADConnectionManager):
    """
    Register all HiCAD tools with the MCP server.
    
    Args:
        mcp: FastMCP server instance
        connection_manager: HiCAD connection manager instance
    """
    logger.info("Registering HiCAD tools...")
    
    # Import and register version tools
    from .version_tools import register_version_tools
    register_version_tools(mcp, connection_manager)
    
    # Import and register geometry tools
    from .geometry_tools import register_geometry_tools
    register_geometry_tools(mcp, connection_manager)
    
    # Import and register data tools (if available)
    try:
        from .data_tools import register_data_tools
        register_data_tools(mcp, connection_manager)
    except ImportError:
        logger.info("Data tools not available, skipping registration")

    # Import and register feature tree tools
    try:
        from .feature_tools import register_feature_tools
        register_feature_tools(mcp, connection_manager)
    except ImportError:
        logger.info("Feature tools not available, skipping registration")
    
    # Import and register file tools (if available)
    try:
        from .file_tools import register_file_tools
        register_file_tools(mcp, connection_manager)
    except ImportError:
        logger.info("File tools not available, skipping registration")
    
    logger.info("All HiCAD tools registered successfully")
