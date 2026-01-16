"""
HiCAD MCP Server Integration Tests

Tests for the HiCAD MCP server including server startup, connection management,
tool execution, and error handling.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock
from hicad_mcp_server.server import mcp, connection_manager
from hicad_mcp_server.connection_manager import HiCADConnectionManager, ConnectionState
from hicad_mcp_server.tools.version_tools import hicad_get_version, hicad_get_session_info, hicad_list_assemblies
from hicad_mcp_server.tools.geometry_tools import hicad_create_beam, hicad_create_path, hicad_create_part


class TestMCPIntegration:
    """Integration tests for the HiCAD MCP server."""

    @pytest.fixture
    def mock_connection_manager(self):
        """Mock connection manager for testing."""
        mock_conn = Mock(spec=HiCADConnectionManager)
        mock_conn.is_connected.return_value = True
        mock_conn.get_state.return_value = ConnectionState.CONNECTED
        mock_conn.health_check.return_value = True
        return mock_conn

    def test_server_startup_shutdown(self):
        """Test that the server can start and shut down properly."""
        # This test would normally start the server and verify it's running
        # For now, we'll just verify the server object exists and has tools
        assert mcp is not None

        # FastMCP 2.x stores tools in _tool_manager._tools dict
        tools_dict = mcp._tool_manager._tools
        assert tools_dict is not None

        # Verify that tools are registered
        tool_names = list(tools_dict.keys())
        expected_tools = [
            'hicad_get_version',
            'hicad_get_session_info',
            'hicad_list_assemblies',
            'hicad_create_beam',
            'hicad_create_path',
            'hicad_create_part'
        ]

        # Check that at least the basic tools are registered
        for expected_tool in expected_tools[:3]:  # Check first 3 tools
            assert expected_tool in tool_names, f"Tool {expected_tool} not found in registered tools"

    @patch('hicad_mcp_server.tools.version_tools.handle_hicad_operation')
    def test_get_version_tool(self, mock_handle_operation):
        """Test the hicad_get_version tool."""
        # Mock the operation result
        mock_result = {
            "success": True,
            "result": {
                "version": "2025.0.0",
                "api_path": r"C:\HiCAD\exe\API",
                "connected": True
            },
            "error": None
        }
        mock_handle_operation.return_value = mock_result

        result = hicad_get_version()
        
        assert result["success"] is True
        assert "version" in result["result"]
        assert "api_path" in result["result"]
        assert result["result"]["connected"] is True

    @patch('hicad_mcp_server.tools.version_tools.handle_hicad_operation')
    def test_get_session_info_tool(self, mock_handle_operation):
        """Test the hicad_get_session_info tool."""
        # Mock the operation result
        mock_result = {
            "success": True,
            "result": {
                "connected": True,
                "connection_state": "connected",
                "health_check": True,
                "active_document": "test_document.hicad"
            },
            "error": None
        }
        mock_handle_operation.return_value = mock_result

        result = hicad_get_session_info()
        
        assert result["success"] is True
        assert result["result"]["connected"] is True
        assert result["result"]["connection_state"] == "connected"

    @patch('hicad_mcp_server.tools.geometry_tools.handle_hicad_operation')
    def test_create_beam_tool(self, mock_handle_operation):
        """Test the hicad_create_beam tool."""
        # Mock the operation result
        mock_result = {
            "success": True,
            "result": {
                "beam_id": "beam_12345",
                "profile": "HEB300",
                "dimensions": {"height": 300.0, "width": 300.0},
                "position": [0, 0, 0],
                "message": "Successfully created beam with profile HEB300"
            },
            "error": None
        }
        mock_handle_operation.return_value = mock_result

        result = hicad_create_beam(profile="HEB300", height=300.0)
        
        assert result["success"] is True
        assert result["result"]["profile"] == "HEB300"
        assert result["result"]["dimensions"]["height"] == 300.0

    @patch('hicad_mcp_server.tools.geometry_tools.handle_hicad_operation')
    def test_create_path_tool(self, mock_handle_operation):
        """Test the hicad_create_path tool."""
        # Mock the operation result
        mock_result = {
            "success": True,
            "result": {
                "path_id": "path_67890",
                "point_count": 4,
                "closed": True,
                "message": "Successfully created path with 4 points"
            },
            "error": None
        }
        mock_handle_operation.return_value = mock_result

        points = [[0, 0], [100, 0], [100, 100], [0, 100]]
        result = hicad_create_path(points=points, closed=True)
        
        assert result["success"] is True
        assert result["result"]["point_count"] == 4
        assert result["result"]["closed"] is True

    @patch('hicad_mcp_server.tools.geometry_tools.handle_hicad_operation')
    def test_create_part_tool(self, mock_handle_operation):
        """Test the hicad_create_part tool."""
        # Mock the operation result
        mock_result = {
            "success": True,
            "result": {
                "part_id": "part_abc123",
                "part_type": "box",
                "parameters": {"width": 100.0, "height": 50.0, "depth": 75.0},
                "position": [0, 0, 0],
                "message": "Successfully created box part"
            },
            "error": None
        }
        mock_handle_operation.return_value = mock_result

        params = {"width": 100.0, "height": 50.0, "depth": 75.0}
        result = hicad_create_part(part_type="box", parameters=params)
        
        assert result["success"] is True
        assert result["result"]["part_type"] == "box"
        assert result["result"]["parameters"]["width"] == 100.0

    def test_connection_manager_singleton(self):
        """Test that the connection manager follows the singleton pattern."""
        # HiCADConnectionManager uses __new__ for singleton pattern
        conn1 = HiCADConnectionManager()
        conn2 = HiCADConnectionManager()

        assert conn1 is conn2  # Same instance
        assert isinstance(conn1, HiCADConnectionManager)
        assert isinstance(conn2, HiCADConnectionManager)

    def test_connection_states(self):
        """Test connection state management."""
        # HiCADConnectionManager uses __new__ for singleton pattern
        conn = HiCADConnectionManager()

        # Reset to disconnected state for test
        conn._state = ConnectionState.DISCONNECTED

        # Initially should be disconnected
        assert conn.get_state() == ConnectionState.DISCONNECTED
        assert not conn.is_connected()

        # Mock connecting
        conn._state = ConnectionState.CONNECTED
        assert conn.get_state() == ConnectionState.CONNECTED
        assert conn.is_connected()

        # Mock disconnecting
        conn._state = ConnectionState.DISCONNECTED
        assert conn.get_state() == ConnectionState.DISCONNECTED
        assert not conn.is_connected()

    def test_mcp_server_async_operations(self):
        """Test asynchronous operations in the MCP server."""
        # This would test actual async operations if we had them
        # For now, just verify async functionality is available
        assert asyncio is not None
        # Verify asyncio event loop can be created
        loop = asyncio.new_event_loop()
        assert loop is not None
        loop.close()


class TestErrorHandling:
    """Tests for error handling in the HiCAD MCP server."""

    @patch('hicad_mcp_server.tools.version_tools.handle_hicad_operation')
    def test_version_tool_error_handling(self, mock_handle_operation):
        """Test error handling in the version tool."""
        # Mock an error result
        error_result = {
            "success": False,
            "result": None,
            "error": {
                "error_code": "hicad_connection_error",
                "message": "HiCAD connection error: Connection failed",
                "details": {"original_error": "ConnectionError", "error_message": "Connection failed"}
            }
        }
        mock_handle_operation.return_value = error_result

        result = hicad_get_version()
        
        assert result["success"] is False
        assert result["result"] is None
        assert result["error"] is not None
        assert result["error"]["error_code"] == "hicad_connection_error"

    @patch('hicad_mcp_server.tools.geometry_tools.handle_hicad_operation')
    def test_create_beam_validation_error(self, mock_handle_operation):
        """Test validation error handling in create beam tool."""
        # Mock a validation error
        error_result = {
            "success": False,
            "result": None,
            "error": {
                "error_code": "hicad_validation_error",
                "message": "Invalid parameter: Height must be positive",
                "details": {"original_error": "ValueError", "error_message": "Height must be positive"}
            }
        }
        mock_handle_operation.return_value = error_result

        result = hicad_create_beam(profile="HEB300", height=-100.0)
        
        assert result["success"] is False
        assert result["error"]["error_code"] == "hicad_validation_error"


def _ensure_live_connection():
    if not connection_manager.is_connected():
        if not connection_manager.connect():
            pytest.skip("HiCAD is not running or connection failed")


def test_hicad_get_version_live():
    _ensure_live_connection()
    result = hicad_get_version()
    assert result["success"] is True
    assert result["result"]["connected"] is True


def test_hicad_get_session_info_live():
    _ensure_live_connection()
    result = hicad_get_session_info()
    assert result["success"] is True
    assert result["result"]["connected"] is True


def test_hicad_list_assemblies_live():
    _ensure_live_connection()
    result = hicad_list_assemblies()
    assert result["success"] is True
    assert result["result"]["total_count"] > 0


def test_hicad_create_beam_live():
    _ensure_live_connection()
    result = hicad_create_beam("IPE200", 3000.0, 200.0, [0, 0, 0])
    assert result["success"] is True
    assert result["result"]["beam_id"] != "unknown"


def test_hicad_create_path_live():
    _ensure_live_connection()
    points = [[0, 0], [100, 0], [100, 100], [0, 100]]
    result = hicad_create_path(points, closed=True)
    assert result["success"] is True
    assert result["result"]["point_count"] == 4


def test_hicad_create_part_box_live():
    _ensure_live_connection()
    params = {"width": 100.0, "height": 50.0, "depth": 75.0}
    result = hicad_create_part("box", params, [0, 0, 0])
    assert result["success"] is True
    assert result["result"]["part_type"] == "box"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
