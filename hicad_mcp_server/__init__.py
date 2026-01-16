"""
HiCAD MCP Server Package

Provides MCP (Model Context Protocol) server implementation for HiCAD automation.
"""

from .connection_manager import HiCADConnectionManager
from .error_mapper import HiCADErrorMapper
from .config import ServerConfig

__all__ = [
    "HiCADConnectionManager",
    "HiCADErrorMapper",
    "ServerConfig",
]

__version__ = "0.1.0"
