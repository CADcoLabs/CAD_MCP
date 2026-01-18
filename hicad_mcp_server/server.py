"""
HiCAD MCP Server - Main Server Implementation

Implements the core MCP server that connects to HiCAD using the connection manager.
Handles tool registration, execution, and error translation.
"""

import logging
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional
from fastmcp import FastMCP
from .connection_manager import HiCADConnectionManager
from .tools import register_all_tools
from .config import ServerConfig
from .error_mapper import HiCADErrorMapper

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Connection manager singleton - initialize immediately so tools can capture it
# The actual .connect() call happens during lifespan startup
# HiCADConnectionManager uses __new__ for singleton, so calling the constructor
# always returns the same instance
connection_manager = HiCADConnectionManager()
config: Optional[ServerConfig] = None


@asynccontextmanager
async def hicad_lifespan(server: FastMCP):
    """
    Lifespan context manager for HiCAD MCP Server.

    Handles startup (connect to HiCAD) and shutdown (disconnect) lifecycle.
    Uses FastMCP 2.x lifespan pattern instead of deprecated on_startup/on_shutdown.
    """
    global config

    # === STARTUP ===
    logger.info("Starting HiCAD MCP Server...")

    # Load configuration
    config = ServerConfig.load_from_env()

    try:
        # Attempt to connect to HiCAD
        if connection_manager.connect():
            logger.info("HiCAD connection established successfully")
        else:
            logger.warning("Failed to establish HiCAD connection - tools will fail gracefully")
    except Exception as e:
        logger.error(f"Error during HiCAD connection startup: {e}")
        error_mapped = HiCADErrorMapper.map_error(e)
        logger.error(f"Mapped error: {error_mapped}")

    # Yield control to the server (runs while server is active)
    yield {"connection_manager": connection_manager, "config": config}

    # === SHUTDOWN ===
    logger.info("Shutting down HiCAD MCP Server...")

    try:
        connection_manager.disconnect()
        logger.info("HiCAD connection disconnected")
    except Exception as e:
        logger.error(f"Error during HiCAD disconnection: {e}")

    logger.info("HiCAD MCP Server shutdown complete")


# Initialize MCP server with lifespan handler
mcp = FastMCP("HiCAD MCP Server", version="0.1.0", lifespan=hicad_lifespan)

# Register tools with the server
# connection_manager is now initialized (singleton) so tools capture a valid reference
register_all_tools(mcp, connection_manager)


if __name__ == "__main__":
    import sys
    
    # Load configuration for server host/port
    config = ServerConfig.load_from_env()

    if "--stdio" in sys.argv:
        logger.info("Starting HiCAD MCP Server in Stdio mode")
        mcp.run(transport="stdio")
    else:
        logger.info(f"Starting HiCAD MCP Server on {config.host}:{config.port}")
        # Run the server
        mcp.run(host=config.host, port=config.port)