"""
HiCAD MCP Server Configuration

Manages server configuration including host, port, connection parameters,
and environment variable support.
"""

import os
from typing import Optional
from dataclasses import dataclass


@dataclass
class ServerConfig:
    """Configuration class for HiCAD MCP server."""
    
    # Server configuration
    host: str = "127.0.0.1"
    port: int = 8000
    
    # Connection parameters
    hicad_api_path: str = r"C:\HiCAD\exe\API"
    connection_retry_attempts: int = 3
    connection_retry_delay: float = 1.0
    health_check_interval: int = 30  # seconds
    
    # Logging configuration
    log_level: str = "INFO"
    log_file: Optional[str] = None
    
    # Timeout configuration
    operation_timeout: int = 30  # seconds
    connection_timeout: int = 10  # seconds

    @classmethod
    def load_from_env(cls) -> 'ServerConfig':
        """Load configuration from environment variables."""
        return cls(
            host=os.getenv('HICAD_MCP_HOST', '127.0.0.1'),
            port=int(os.getenv('HICAD_MCP_PORT', '8000')),
            hicad_api_path=os.getenv('HICAD_API_PATH', r'C:\HiCAD\exe\API'),
            connection_retry_attempts=int(os.getenv('HICAD_CONNECTION_RETRY_ATTEMPTS', '3')),
            connection_retry_delay=float(os.getenv('HICAD_CONNECTION_RETRY_DELAY', '1.0')),
            health_check_interval=int(os.getenv('HICAD_HEALTH_CHECK_INTERVAL', '30')),
            log_level=os.getenv('HICAD_LOG_LEVEL', 'INFO'),
            log_file=os.getenv('HICAD_LOG_FILE', None),
            operation_timeout=int(os.getenv('HICAD_OPERATION_TIMEOUT', '30')),
            connection_timeout=int(os.getenv('HICAD_CONNECTION_TIMEOUT', '10'))
        )

    def to_dict(self) -> dict:
        """Convert configuration to dictionary."""
        return {
            'host': self.host,
            'port': self.port,
            'hicad_api_path': self.hicad_api_path,
            'connection_retry_attempts': self.connection_retry_attempts,
            'connection_retry_delay': self.connection_retry_delay,
            'health_check_interval': self.health_check_interval,
            'log_level': self.log_level,
            'log_file': self.log_file,
            'operation_timeout': self.operation_timeout,
            'connection_timeout': self.connection_timeout
        }


# Global configuration instance
_config: Optional[ServerConfig] = None


def get_config() -> ServerConfig:
    """Get the global configuration instance."""
    global _config
    if _config is None:
        _config = ServerConfig.load_from_env()
    return _config