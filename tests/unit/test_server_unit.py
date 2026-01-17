"""Unit tests for server lifespan."""
import asyncio
from unittest.mock import MagicMock

from hicad_mcp_server import server


def test_hicad_lifespan_connect_success(monkeypatch):
    mock_conn = MagicMock()
    mock_conn.connect.return_value = True
    mock_conn.disconnect.return_value = True

    dummy_config = server.ServerConfig(host="127.0.0.1", port=8000)
    monkeypatch.setattr(server, "connection_manager", mock_conn)
    monkeypatch.setattr(server.ServerConfig, "load_from_env", classmethod(lambda cls: dummy_config))

    async def _run():
        async with server.hicad_lifespan(server.mcp) as ctx:
            assert ctx["connection_manager"] is mock_conn
            assert ctx["config"] == dummy_config

    asyncio.run(_run())

    mock_conn.disconnect.assert_called_once()


def test_hicad_lifespan_connect_returns_false(monkeypatch):
    mock_conn = MagicMock()
    mock_conn.connect.return_value = False
    mock_conn.disconnect.return_value = True

    dummy_config = server.ServerConfig(host="127.0.0.1", port=8000)
    monkeypatch.setattr(server, "connection_manager", mock_conn)
    monkeypatch.setattr(server.ServerConfig, "load_from_env", classmethod(lambda cls: dummy_config))

    async def _run():
        async with server.hicad_lifespan(server.mcp) as ctx:
            assert ctx["connection_manager"] is mock_conn

    asyncio.run(_run())

    mock_conn.disconnect.assert_called_once()


def test_hicad_lifespan_connect_exception(monkeypatch):
    mock_conn = MagicMock()
    mock_conn.connect.side_effect = RuntimeError("boom")
    mock_conn.disconnect.return_value = True

    dummy_config = server.ServerConfig(host="127.0.0.1", port=8000)
    monkeypatch.setattr(server, "connection_manager", mock_conn)
    monkeypatch.setattr(server.ServerConfig, "load_from_env", classmethod(lambda cls: dummy_config))

    map_error = MagicMock(return_value={"error_code": "test"})
    monkeypatch.setattr(server.HiCADErrorMapper, "map_error", map_error)

    async def _run():
        async with server.hicad_lifespan(server.mcp) as ctx:
            assert ctx["connection_manager"] is mock_conn

    asyncio.run(_run())

    map_error.assert_called_once()
    mock_conn.disconnect.assert_called_once()


def test_hicad_lifespan_disconnect_exception(monkeypatch):
    mock_conn = MagicMock()
    mock_conn.connect.return_value = True
    mock_conn.disconnect.side_effect = RuntimeError("boom")

    dummy_config = server.ServerConfig(host="127.0.0.1", port=8000)
    monkeypatch.setattr(server, "connection_manager", mock_conn)
    monkeypatch.setattr(server.ServerConfig, "load_from_env", classmethod(lambda cls: dummy_config))

    async def _run():
        async with server.hicad_lifespan(server.mcp):
            return None

    asyncio.run(_run())
