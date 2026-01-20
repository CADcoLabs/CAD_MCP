"""Unit tests for data tools"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import sys

# Mock clr and HiCAD modules before importing data_tools
sys.modules['clr'] = MagicMock()
sys.modules['ISD.CAD.Data'] = MagicMock()
sys.modules['ISD.CAD.Contexts'] = MagicMock()

from hicad_mcp_server.tools.data_tools import register_data_tools

class TestDataTools:
    @pytest.fixture
    def mock_mcp(self):
        mcp = MagicMock()
        return mcp

    @pytest.fixture
    def mock_connection_manager(self):
        return MagicMock()

    @pytest.fixture
    def mock_context_manager(self):
        with patch('hicad_mcp_server.tools.data_tools.HiCADContextManager') as mock:
            yield mock

    def test_tool_registration(self, mock_mcp, mock_connection_manager):
        """Test that data tools are registered correctly"""
        # Mock tool decorator to capture name
        def tool_decorator(name=None, description=None):
            def decorator(func):
                return func
            return decorator
        
        mock_mcp.tool = Mock(side_effect=tool_decorator)
        
        register_data_tools(mock_mcp, mock_connection_manager)
        
        # Verify calls to mcp.tool
        assert mock_mcp.tool.call_count == 3
        tool_names = [call.kwargs['name'] for call in mock_mcp.tool.call_args_list]
        assert "hicad_query_parts" in tool_names
        assert "hicad_get_part_properties" in tool_names
        assert "hicad_traverse_assembly" in tool_names

    def test_query_parts_prefers_sidecar(self, monkeypatch, mock_connection_manager):
        """Ensure data tools return sidecar result when available."""
        import hicad_mcp_server.tools.data_tools as data_tools

        class _Router:
            def execute_tool(self, _tool_name, _args, **_kwargs):
                return {"success": True, "parts": [], "count": 0}

        class _FailContextManager:
            def __init__(self, *_args, **_kwargs):
                raise AssertionError("Context manager should not be used when sidecar returns")

        monkeypatch.setattr(data_tools, "get_sidecar_router", lambda: _Router())
        monkeypatch.setattr(data_tools, "HiCADContextManager", _FailContextManager)
        data_tools._connection_manager = mock_connection_manager

        response = data_tools.hicad_query_parts()

        assert response["success"] is True
        assert response["result"]["count"] == 0

    def test_query_parts_execution(self, mock_mcp, mock_connection_manager, mock_context_manager):
        """Test execution of hicad_query_parts"""
        registered_tools = {}
        def capture_tool(name=None, description=None):
            def decorator(func):
                registered_tools[name] = func
                return func
            return decorator
        
        mock_mcp.tool = Mock(side_effect=capture_tool)
        register_data_tools(mock_mcp, mock_connection_manager)
        
        query_tool = registered_tools["hicad_query_parts"]
        
        # Setup HiCAD mocks
        mock_ctx_mgr_instance = mock_context_manager.return_value
        mock_context = MagicMock()
        mock_ctx_mgr_instance.create_unconstrained_context.return_value = mock_context
        
        # Mock Assembly/Parts
        mock_root = MagicMock()
        mock_root.GetHashCode.return_value = "root_123"
        mock_root.Name = "RootAssembly"
        
        mock_part1 = MagicMock()
        mock_part1.GetHashCode.return_value = "part_1"
        mock_part1.Name = "Beam"
        mock_part1.Material = "Steel"
        mock_part1.SubParts = []
        
        mock_root.SubParts = [mock_part1]
        
        # Setup context.MainAssembly
        mock_context.MainAssembly = mock_root
        
        # Execute tool
        response = query_tool()
        
        # Verify
        assert response["success"] is True
        result = response["result"]
        assert result["success"] is True
        # Should collect root and part1
        assert len(result["parts"]) == 2 
        assert result["parts"][1]["id"] == "part_1"
        assert result["parts"][1]["name"] == "Beam"
        assert result["parts"][1]["material"] == "Steel"

    def test_query_parts_filter(self, mock_mcp, mock_connection_manager, mock_context_manager):
        """Test hicad_query_parts with filters"""
        registered_tools = {}
        def capture_tool(name=None, description=None):
            def decorator(func):
                registered_tools[name] = func
                return func
            return decorator
        
        mock_mcp.tool = Mock(side_effect=capture_tool)
        register_data_tools(mock_mcp, mock_connection_manager)
        
        query_tool = registered_tools["hicad_query_parts"]
        
        # Setup HiCAD mocks
        mock_ctx_mgr_instance = mock_context_manager.return_value
        mock_context = MagicMock()
        mock_ctx_mgr_instance.create_unconstrained_context.return_value = mock_context
        
        mock_root = MagicMock()
        mock_root.GetHashCode.return_value = "root"
        mock_root.Name = "Root"
        
        mock_part1 = MagicMock()
        mock_part1.GetHashCode.return_value = "p1"
        mock_part1.Name = "Part1"
        mock_part1.Material = "Steel"
        
        mock_part2 = MagicMock()
        mock_part2.GetHashCode.return_value = "p2"
        mock_part2.Name = "Part2"
        mock_part2.Material = "Aluminum"
        
        mock_root.SubParts = [mock_part1, mock_part2]
        mock_context.MainAssembly = mock_root
        
        # Execute with filter
        response = query_tool(filters={"material": "Steel"})
        
        assert response["success"] is True
        result = response["result"]
        assert len(result["parts"]) == 1
        assert result["parts"][0]["id"] == "p1"

    def test_get_part_properties(self, mock_mcp, mock_connection_manager, mock_context_manager):
        """Test hicad_get_part_properties"""
        registered_tools = {}
        def capture_tool(name=None, description=None):
            def decorator(func):
                registered_tools[name] = func
                return func
            return decorator
        
        mock_mcp.tool = Mock(side_effect=capture_tool)
        register_data_tools(mock_mcp, mock_connection_manager)
        
        tool = registered_tools["hicad_get_part_properties"]
        
        # Setup HiCAD mocks
        mock_ctx_mgr_instance = mock_context_manager.return_value
        mock_context = MagicMock()
        mock_ctx_mgr_instance.create_unconstrained_context.return_value = mock_context
        
        mock_root = MagicMock()
        mock_root.GetHashCode.return_value = "root_123"
        mock_part = MagicMock()
        mock_part.GetHashCode.return_value = "target_part"
        mock_part.Name = "Target"
        mock_part.Material = "Aluminium"
        mock_part.BoundingBox.MinX = 0.0
        mock_part.BoundingBox.MaxX = 100.0
        
        mock_root.SubParts = [mock_part]
        mock_context.MainAssembly = mock_root
        
        # Execute
        response = tool(part_id="target_part")
        
        assert response["success"] is True
        result = response["result"]
        assert result["properties"]["name"] == "Target"
        assert result["properties"]["material"] == "Aluminium"
        assert result["properties"]["bounding_box"]["max"][0] == 100.0

    def test_get_part_properties_not_found(self, mock_mcp, mock_connection_manager, mock_context_manager):
        """Test hicad_get_part_properties when part missing"""
        registered_tools = {}
        def capture_tool(name=None, description=None):
            def decorator(func):
                registered_tools[name] = func
                return func
            return decorator
        
        mock_mcp.tool = Mock(side_effect=capture_tool)
        register_data_tools(mock_mcp, mock_connection_manager)
        
        tool = registered_tools["hicad_get_part_properties"]
        
        # Setup HiCAD mocks
        mock_ctx_mgr_instance = mock_context_manager.return_value
        mock_context = MagicMock()
        mock_ctx_mgr_instance.create_unconstrained_context.return_value = mock_context
        mock_context.MainAssembly = MagicMock(SubParts=[])
        
        # Execute
        response = tool(part_id="missing_id")
        
        assert response["success"] is False
        assert "not found" in response["error"]["message"]

    def test_traverse_assembly(self, mock_mcp, mock_connection_manager, mock_context_manager):
        """Test hicad_traverse_assembly"""
        registered_tools = {}
        def capture_tool(name=None, description=None):
            def decorator(func):
                registered_tools[name] = func
                return func
            return decorator
        
        mock_mcp.tool = Mock(side_effect=capture_tool)
        register_data_tools(mock_mcp, mock_connection_manager)
        
        tool = registered_tools["hicad_traverse_assembly"]
        
        # Setup HiCAD mocks
        mock_ctx_mgr_instance = mock_context_manager.return_value
        mock_context = MagicMock()
        mock_ctx_mgr_instance.create_unconstrained_context.return_value = mock_context
        
        mock_root = MagicMock()
        mock_root.GetHashCode.return_value = "root"
        mock_root.Name = "Root"
        
        mock_child = MagicMock()
        mock_child.GetHashCode.return_value = "child"
        mock_child.Name = "Child"
        mock_child.SubParts = []
        
        mock_root.SubParts = [mock_child]
        mock_context.MainAssembly = mock_root
        
        # Execute
        response = tool()
        
        assert response["success"] is True
        result = response["result"]
        structure = result["assembly_structure"]
        assert structure["id"] == "root"
        assert len(structure["children"]) == 1
        assert structure["children"][0]["id"] == "child"

    def test_traverse_assembly_depth_limit(self, mock_mcp, mock_connection_manager, mock_context_manager):
        """Test hicad_traverse_assembly with max_depth"""
        registered_tools = {}
        def capture_tool(name=None, description=None):
            def decorator(func):
                registered_tools[name] = func
                return func
            return decorator
        
        mock_mcp.tool = Mock(side_effect=capture_tool)
        register_data_tools(mock_mcp, mock_connection_manager)
        
        tool = registered_tools["hicad_traverse_assembly"]
        
        # Setup HiCAD mocks
        mock_ctx_mgr_instance = mock_context_manager.return_value
        mock_context = MagicMock()
        mock_ctx_mgr_instance.create_unconstrained_context.return_value = mock_context
        
        mock_root = MagicMock()
        mock_root.GetHashCode.return_value = "root"
        
        mock_l1 = MagicMock()
        mock_l1.GetHashCode.return_value = "l1"
        
        mock_l2 = MagicMock()
        mock_l2.GetHashCode.return_value = "l2"
        
        mock_root.SubParts = [mock_l1]
        mock_l1.SubParts = [mock_l2]
        mock_l2.SubParts = []
        
        mock_context.MainAssembly = mock_root
        
        # Execute with depth 0 (only root)
        response = tool(max_depth=0)
        assert response["success"] is True
        result = response["result"]
        assert result["assembly_structure"]["id"] == "root"
        
        children = result["assembly_structure"]["children"]
        assert len(children) == 1
        assert children[0].get("max_depth_reached") is True
