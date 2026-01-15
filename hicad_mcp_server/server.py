"""
HiCAD MCP Server - Main Server Implementation

Implements the core MCP server that connects to HiCAD using the connection manager.
Handles tool registration, execution, and error translation.
"""

import asyncio
import logging
from typing import Dict, Any, Optional
from fastmcp import FastMCP
from .connection_manager import HiCADConnectionManager
from .tools import register_all_tools
from .config import ServerConfig
from .error_mapper import HiCADErrorMapper

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize MCP server
mcp = FastMCP("HiCAD MCP Server", version="0.1.0")

# Connection manager singleton
connection_manager: Optional[HiCADConnectionManager] = None
config: Optional[ServerConfig] = None


@mcp.on_startup
async def startup():
    """Initialize HiCAD connection on server startup."""
    global connection_manager, config
    
    logger.info("Starting HiCAD MCP Server...")
    
    # Load configuration
    config = ServerConfig.load_from_env()
    
    # Initialize connection manager
    connection_manager = HiCADConnectionManager.get_instance()
    
    try:
        # Attempt to connect to HiCAD
        if connection_manager.connect():
            logger.info("HiCAD connection established successfully")
        else:
            logger.error("Failed to establish HiCAD connection")
            # Don't raise exception here as the server should still start
            # Tools will fail gracefully if connection isn't available
    except Exception as e:
        logger.error(f"Error during HiCAD connection startup: {e}")
        error_mapped = HiCADErrorMapper.map_error(e)
        logger.error(f"Mapped error: {error_mapped}")


@mcp.on_shutdown
async def shutdown():
    """Cleanup on server shutdown."""
    global connection_manager
    
    if connection_manager:
        try:
            connection_manager.disconnect()
            logger.info("HiCAD connection disconnected")
        except Exception as e:
            logger.error(f"Error during HiCAD disconnection: {e}")
    
    logger.info("HiCAD MCP Server shutdown complete")


# Register tools with the server
register_all_tools(mcp, connection_manager)


if __name__ == "__main__":
    # Load configuration for server host/port
    config = ServerConfig.load_from_env()
    
    logger.info(f"Starting HiCAD MCP Server on {config.host}:{config.port}")
    
    # Run the server
    mcp.run(host=config.host, port=config.port)