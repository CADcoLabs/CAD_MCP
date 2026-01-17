"""Unit tests for server configuration."""
import os

from hicad_mcp_server.config import ServerConfig, get_config


def test_load_from_env_defaults(monkeypatch):
    monkeypatch.delenv("HICAD_MCP_HOST", raising=False)
    monkeypatch.delenv("HICAD_MCP_PORT", raising=False)
    monkeypatch.delenv("HICAD_API_PATH", raising=False)

    config = ServerConfig.load_from_env()

    assert config.host == "127.0.0.1"
    assert config.port == 8000
    assert config.hicad_api_path == r"C:\HiCAD\exe\API"


def test_load_from_env_custom(monkeypatch):
    monkeypatch.setenv("HICAD_MCP_HOST", "0.0.0.0")
    monkeypatch.setenv("HICAD_MCP_PORT", "9000")
    monkeypatch.setenv("HICAD_API_PATH", r"C:\Custom\API")
    monkeypatch.setenv("HICAD_CONNECTION_RETRY_ATTEMPTS", "5")
    monkeypatch.setenv("HICAD_CONNECTION_RETRY_DELAY", "2.5")
    monkeypatch.setenv("HICAD_HEALTH_CHECK_INTERVAL", "45")
    monkeypatch.setenv("HICAD_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("HICAD_LOG_FILE", "C:\\logs\\hicad.log")
    monkeypatch.setenv("HICAD_OPERATION_TIMEOUT", "60")
    monkeypatch.setenv("HICAD_CONNECTION_TIMEOUT", "15")

    config = ServerConfig.load_from_env()

    assert config.host == "0.0.0.0"
    assert config.port == 9000
    assert config.hicad_api_path == r"C:\Custom\API"
    assert config.connection_retry_attempts == 5
    assert config.connection_retry_delay == 2.5
    assert config.health_check_interval == 45
    assert config.log_level == "DEBUG"
    assert config.log_file == os.path.normpath("C:\\logs\\hicad.log")
    assert config.operation_timeout == 60
    assert config.connection_timeout == 15


def test_to_dict_round_trip():
    config = ServerConfig(host="127.0.0.1", port=8123)
    data = config.to_dict()

    assert data["host"] == "127.0.0.1"
    assert data["port"] == 8123


def test_get_config_cached(monkeypatch):
    from hicad_mcp_server import config as config_module

    config_module._config = None
    first = get_config()
    monkeypatch.setenv("HICAD_MCP_HOST", "10.0.0.1")
    second = get_config()

    assert first is second
