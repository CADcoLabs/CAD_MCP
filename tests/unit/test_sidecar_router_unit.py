"""Unit tests for sidecar routing behavior."""

import pytest

from hicad_mcp_server.connection_manager import HiCADAPIError, HiCADConnectionError, HiCADTimeoutError
from hicad_mcp_server.sidecar.client import SidecarClient, SidecarConnectionError, SidecarProtocolError, SidecarTimeout
from hicad_mcp_server.sidecar.fake_server import FakePipeConnector, FakeSidecarServer
from hicad_mcp_server.sidecar.router import SidecarRouter


def test_router_executes_tool_and_returns_result(monkeypatch):
    monkeypatch.setenv("HICAD_SIDECAR_MODE", "force")
    captured = {}

    def handler(command, payload):
        if command == "tool":
            captured["payload"] = payload
            return {"status": "ok", "result": {"ok": True}}
        return {"status": "error", "message": "unexpected"}

    server = FakeSidecarServer(handler=handler)
    client = SidecarClient(connector=FakePipeConnector(server=server))
    router = SidecarRouter()
    router._client = client

    result = router.execute_tool("hicad_query_parts", {"filters": {"material": "Steel"}})

    assert captured["payload"]["tool"] == "hicad_query_parts"
    assert captured["payload"]["args"]["filters"]["material"] == "Steel"
    assert result == {"ok": True}


def test_router_auto_returns_none_on_connection_error(monkeypatch):
    monkeypatch.setenv("HICAD_SIDECAR_MODE", "auto")
    router = SidecarRouter()

    class _FailClient:
        def request(self, *_args, **_kwargs):
            raise SidecarConnectionError("pipe missing")

    monkeypatch.setattr(router, "_client_instance", lambda: _FailClient())

    assert router.execute_tool("hicad_query_parts", {}) is None


def test_router_force_raises_on_connection_error(monkeypatch):
    monkeypatch.setenv("HICAD_SIDECAR_MODE", "force")
    router = SidecarRouter()

    class _FailClient:
        def request(self, *_args, **_kwargs):
            raise SidecarConnectionError("pipe missing")

    monkeypatch.setattr(router, "_client_instance", lambda: _FailClient())

    with pytest.raises(HiCADConnectionError):
        router.execute_tool("hicad_query_parts", {})


def test_router_timeout_maps_to_hicad_timeout(monkeypatch):
    monkeypatch.setenv("HICAD_SIDECAR_MODE", "force")
    router = SidecarRouter()

    class _TimeoutClient:
        def request(self, *_args, **_kwargs):
            raise SidecarTimeout("no response")

    monkeypatch.setattr(router, "_client_instance", lambda: _TimeoutClient())

    with pytest.raises(HiCADTimeoutError):
        router.execute_tool("hicad_query_parts", {})


def test_router_protocol_error_maps_to_hicad_api(monkeypatch):
    monkeypatch.setenv("HICAD_SIDECAR_MODE", "force")
    router = SidecarRouter()

    class _ProtocolClient:
        def request(self, *_args, **_kwargs):
            raise SidecarProtocolError("bad response")

    monkeypatch.setattr(router, "_client_instance", lambda: _ProtocolClient())

    with pytest.raises(HiCADAPIError):
        router.execute_tool("hicad_query_parts", {})
