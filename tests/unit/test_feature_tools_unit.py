"""Unit tests for feature tree tools."""

from unittest.mock import MagicMock, Mock

import pytest

from hicad_mcp_server.tools.feature_tools import (
    hicad_get_feature_details,
    hicad_get_feature_tree,
    register_feature_tools,
)


class _Router:
    def __init__(self, response):
        self.response = response
        self.last_tool = None
        self.last_args = None

    def execute_tool(self, tool_name, args, **_kwargs):
        self.last_tool = tool_name
        self.last_args = args
        return self.response


def test_register_feature_tools(monkeypatch):
    """Ensure feature tools register correctly with MCP."""
    mcp = MagicMock()
    tools = {}

    def capture_tool(name=None, description=None):
        def decorator(func):
            tools[name] = func
            return func
        return decorator

    mcp.tool = Mock(side_effect=capture_tool)
    register_feature_tools(mcp, MagicMock())

    assert set(tools.keys()) == {"hicad_get_feature_tree", "hicad_get_feature_details"}


def test_get_feature_tree_prefers_sidecar(monkeypatch):
    """Feature tree tool should return sidecar response when available."""
    router = _Router({"success": True, "features": [{"id": 1}]})
    monkeypatch.setattr("hicad_mcp_server.tools.feature_tools.get_sidecar_router", lambda: router)

    result = hicad_get_feature_tree()

    assert result["success"] is True
    assert result["result"]["features"][0]["id"] == 1
    assert router.last_tool == "hicad_get_feature_tree"


def test_get_feature_tree_invalid_part_name(monkeypatch):
    """Non-string part_name should raise validation error."""
    router = _Router({"success": True, "features": []})
    monkeypatch.setattr("hicad_mcp_server.tools.feature_tools.get_sidecar_router", lambda: router)

    result = hicad_get_feature_tree(part_name=123)

    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_get_feature_tree_sidecar_unavailable(monkeypatch):
    """Sidecar None result should surface connection error."""
    router = _Router(None)
    monkeypatch.setattr("hicad_mcp_server.tools.feature_tools.get_sidecar_router", lambda: router)

    result = hicad_get_feature_tree()

    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_connection_error"


def test_get_feature_details_prefers_sidecar(monkeypatch):
    """Feature details should flow through sidecar."""
    router = _Router({"success": True, "feature": {"id": 7, "name": "AttachFlange"}})
    monkeypatch.setattr("hicad_mcp_server.tools.feature_tools.get_sidecar_router", lambda: router)

    result = hicad_get_feature_details(feature_id=7)

    assert result["success"] is True
    assert result["result"]["feature"]["id"] == 7
    assert router.last_tool == "hicad_get_feature_details"
    assert router.last_args["feature_id"] == 7


def test_get_feature_details_requires_feature_id(monkeypatch):
    """feature_id is required."""
    router = _Router({"success": True})
    monkeypatch.setattr("hicad_mcp_server.tools.feature_tools.get_sidecar_router", lambda: router)

    result = hicad_get_feature_details(feature_id=None)

    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_get_feature_details_rejects_negative_id(monkeypatch):
    """feature_id must be non-negative integer."""
    router = _Router({"success": True})
    monkeypatch.setattr("hicad_mcp_server.tools.feature_tools.get_sidecar_router", lambda: router)

    result = hicad_get_feature_details(feature_id=-5)

    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_get_feature_details_rejects_non_int(monkeypatch):
    """feature_id must be an integer value."""
    router = _Router({"success": True})
    monkeypatch.setattr("hicad_mcp_server.tools.feature_tools.get_sidecar_router", lambda: router)

    result = hicad_get_feature_details(feature_id="abc")

    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_get_feature_details_passes_part_name(monkeypatch):
    """Optional part_name should be forwarded to sidecar."""
    router = _Router({"success": True, "feature": {"id": 3}})
    monkeypatch.setattr("hicad_mcp_server.tools.feature_tools.get_sidecar_router", lambda: router)

    result = hicad_get_feature_details(feature_id=3, part_name="Panel_001")

    assert result["success"] is True
    assert router.last_args["part_name"] == "Panel_001"


def test_get_feature_details_sidecar_unavailable(monkeypatch):
    """Sidecar unavailable should map to connection error."""
    router = _Router(None)
    monkeypatch.setattr("hicad_mcp_server.tools.feature_tools.get_sidecar_router", lambda: router)

    result = hicad_get_feature_details(feature_id=1)

    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_connection_error"
