"""Unit tests for error mapper."""
import pytest

from hicad_mcp_server.error_mapper import HiCADErrorMapper, handle_hicad_operation, MCPCodes
from hicad_mcp_server.connection_manager import HiCADConnectionError, HiCADAPIError, HiCADTimeoutError


def test_map_connection_error():
    error = HiCADErrorMapper.map_error(HiCADConnectionError("boom"))
    assert error["error_code"] == MCPCodes.CONNECTION_ERROR


def test_map_api_error():
    error = HiCADErrorMapper.map_error(HiCADAPIError("boom"))
    assert error["error_code"] == MCPCodes.API_ERROR


def test_map_timeout_error():
    error = HiCADErrorMapper.map_error(HiCADTimeoutError("boom"))
    assert error["error_code"] == MCPCodes.TIMEOUT_ERROR


def test_map_validation_error():
    error = HiCADErrorMapper.map_error(ValueError("bad"))
    assert error["error_code"] == MCPCodes.VALIDATION_ERROR


def test_map_not_found_error():
    error = HiCADErrorMapper.map_error(FileNotFoundError("missing"))
    assert error["error_code"] == MCPCodes.NOT_FOUND


def test_map_permission_error():
    error = HiCADErrorMapper.map_error(PermissionError("denied"))
    assert error["error_code"] == MCPCodes.PERMISSION_ERROR


def test_map_internal_error():
    error = HiCADErrorMapper.map_error(RuntimeError("boom"))
    assert error["error_code"] == MCPCodes.INTERNAL_ERROR


def test_handle_hicad_operation_success():
    result = handle_hicad_operation(lambda: {"ok": True})
    assert result["success"] is True
    assert result["result"]["ok"] is True


def test_handle_hicad_operation_error():
    def _boom():
        raise ValueError("bad")

    result = handle_hicad_operation(_boom)
    assert result["success"] is False
    assert result["error"]["error_code"] == MCPCodes.VALIDATION_ERROR


def test_map_sidecar_connection_includes_hint():
    error = HiCADErrorMapper.map_error(
        HiCADConnectionError("Sidecar connection failed: pipe missing")
    )
    assert "sidecar" in error["message"].lower()
    assert "sidecar" in error["details"]["hint"].lower()


def test_map_active_scene_includes_hint():
    error = HiCADErrorMapper.map_error(HiCADAPIError("ActiveScene is null"))
    assert "active scene" in error["details"]["hint"].lower()
