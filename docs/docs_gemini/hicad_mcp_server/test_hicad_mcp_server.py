"""Tests for the HiCAD MCP Server."""

import unittest
from unittest.mock import patch

import sys
from unittest.mock import MagicMock, patch

from hicad_mcp_server import HicadMCPServer


class TestHicadMCPServer(unittest.TestCase):
    """Tests for the HiCAD MCP Server."""

    def test_server_initialization(self):
        """Test that the server is initialized correctly."""
        server = HicadMCPServer()
        self.assertEqual(server.name, "hicad_mcp_server")
        self.assertEqual(server.deps, ["pythonnet"])

    @patch.dict(sys.modules, {"clr": MagicMock()})
    @patch("hicad_mcp_server.hicad_mcp_server.logging")
    def test_connect_and_cleanup(self, mock_logging):
        """Test the connect and cleanup methods."""
        # Mock the ISD.Scripting import
        mock_script_base = MagicMock()
        mock_script_base.BaseContext.Configuration.GetProductVersionString.return_value = "2023"
        sys.modules["ISD.Scripting"] = MagicMock(ScriptBase=mock_script_base)

        server = HicadMCPServer()
        server.connect()
        mock_logging.info.assert_any_call("Connecting to HiCAD...")
        mock_logging.info.assert_any_call("Connected to HiCAD.")
        self.assertIsNotNone(server._hicad)

        server.cleanup()
        mock_logging.info.assert_any_call("Cleaning up HiCAD connection...")
        mock_logging.info.assert_any_call("Cleaned up HiCAD connection.")
        self.assertIsNone(server._hicad)

        # Cleanup the mock
        del sys.modules["ISD.Scripting"]

    def test_list_tools(self):
        """Test the list_tools method."""
        server = HicadMCPServer()
        tools = server.list_tools()
        self.assertEqual(len(tools), 1)
        self.assertEqual(tools[0]["name"], "get_version")

    def test_call_tool_not_found(self):
        """Test calling a tool that does not exist."""
        server = HicadMCPServer()
        with self.assertRaises(NotImplementedError):
            server.call_tool("non_existent_tool", {})

    def test_call_tool_not_connected(self):
        """Test calling a tool without being connected."""
        server = HicadMCPServer()
        with self.assertRaises(ConnectionError):
            server.call_tool("get_version", {})

    @patch.dict(sys.modules, {"clr": MagicMock()})
    def test_call_get_version_tool(self):
        """Test calling the get_version tool."""
        # Mock the ISD.Scripting import
        mock_script_base = MagicMock()
        mock_script_base.BaseContext.Configuration.GetProductVersionString.return_value = "2023"
        sys.modules["ISD.Scripting"] = MagicMock(ScriptBase=mock_script_base)

        server = HicadMCPServer()
        server.connect()
        version = server.call_tool("get_version", {})
        self.assertEqual(version, "2023")

        # Cleanup the mock
        del sys.modules["ISD.Scripting"]

