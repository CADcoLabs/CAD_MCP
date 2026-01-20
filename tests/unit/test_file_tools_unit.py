"""Unit tests for file tools"""
import sys
import types
from unittest.mock import MagicMock, Mock, patch

import pytest

# Mock clr and HiCAD modules before importing file_tools
sys.modules["clr"] = MagicMock()

io_module = types.ModuleType("ISD.CAD.IO")
file_io_mock = MagicMock()


class DummyStepImportSettings:
    pass


class DummyDXFImportSettings:
    def __init__(self):
        self.ConfigurationFile = None


class DummyCADfixImportSettings:
    class FileFormat:
        IGES = "IGES"

    def __init__(self):
        self.Format = None


class DummyStepExportSettings:
    def __init__(self, nodes=None):
        self.nodes = nodes


class DummyCADfixExportSettings:
    class FileFormat:
        DXF = "DXF"
        DWG = "DWG"
        IGES = "IGES"

    def __init__(self):
        self.Format = None
        self.Nodes = None


io_module.FileIO = file_io_mock
io_module.StepImportSettings = DummyStepImportSettings
io_module.DXFImportSettings = DummyDXFImportSettings
io_module.CADfixImportSettings = DummyCADfixImportSettings
io_module.StepExportSettings = DummyStepExportSettings
io_module.CADfixExportSettings = DummyCADfixExportSettings

sys.modules["ISD.CAD.IO"] = io_module
sys.modules["ISD"] = MagicMock()
sys.modules["ISD.CAD"] = MagicMock()

from hicad_mcp_server.tools.file_tools import register_file_tools


class TestFileTools:
    @pytest.fixture
    def mock_mcp(self):
        return MagicMock()

    @pytest.fixture
    def mock_connection_manager(self):
        return MagicMock()

    @pytest.fixture
    def registered_tools(self, mock_mcp, mock_connection_manager):
        file_io_mock.reset_mock()
        tools = {}

        def capture_tool(name=None, description=None):
            def decorator(func):
                tools[name] = func
                return func
            return decorator

        mock_mcp.tool = Mock(side_effect=capture_tool)
        register_file_tools(mock_mcp, mock_connection_manager)
        return tools

    @pytest.fixture
    def mock_context(self):
        with patch("hicad_mcp_server.tools.file_tools.HiCADContextManager") as mock_ctx_mgr:
            context = MagicMock()
            mock_ctx_mgr.return_value.create_unconstrained_context.return_value = context
            yield context

    def test_tool_registration(self, mock_mcp, mock_connection_manager):
        """Test that file tools are registered correctly"""
        def tool_decorator(name=None, description=None):
            def decorator(func):
                return func
            return decorator

        mock_mcp.tool = Mock(side_effect=tool_decorator)
        register_file_tools(mock_mcp, mock_connection_manager)

        assert mock_mcp.tool.call_count == 2
        tool_names = [call.kwargs["name"] for call in mock_mcp.tool.call_args_list]
        assert "hicad_import_file" in tool_names
        assert "hicad_export_file" in tool_names

    def test_import_prefers_sidecar(self, monkeypatch):
        """Ensure file tools return sidecar result when available."""
        import hicad_mcp_server.tools.file_tools as file_tools

        class _Router:
            def execute_tool(self, _tool_name, _args, **_kwargs):
                return {"imported_entity_id": "sidecar"}

        class _FailContextManager:
            def __init__(self, *_args, **_kwargs):
                raise AssertionError("Context manager should not be used when sidecar returns")

        monkeypatch.setattr(file_tools, "get_sidecar_router", lambda: _Router())
        monkeypatch.setattr(file_tools, "HiCADContextManager", _FailContextManager)

        response = file_tools.hicad_import_file("C:\\model.step", "step")

        assert response["success"] is True
        assert response["result"]["imported_entity_id"] == "sidecar"

    def test_import_file_not_found(self, registered_tools, mock_context):
        """Test error handling when import file is missing"""
        tool = registered_tools["hicad_import_file"]

        with patch("hicad_mcp_server.tools.file_tools.os.path.exists", return_value=False):
            response = tool("C:\\missing.step", "step")

        assert response["success"] is False
        assert response["error"]["error_code"] == "hicad_not_found"

    def test_import_unsupported_format(self, registered_tools, mock_context):
        """Test import with unsupported format"""
        tool = registered_tools["hicad_import_file"]

        with patch("hicad_mcp_server.tools.file_tools.os.path.exists", return_value=True):
            response = tool("C:\\model.obj", "obj")

        assert response["success"] is False
        assert response["error"]["error_code"] == "hicad_validation_error"

    def test_import_step_success(self, registered_tools, mock_context):
        """Test STEP import success path"""
        tool = registered_tools["hicad_import_file"]

        result_obj = MagicMock()
        result_obj.GetHashCode.return_value = 123
        file_io_mock.Load.return_value = result_obj

        with patch("hicad_mcp_server.tools.file_tools.os.path.exists", return_value=True):
            response = tool("C:\\model.step", "step")

        assert response["success"] is True
        result = response["result"]
        assert result["imported_entity_id"] == "123"
        file_io_mock.Load.assert_called_once()

    def test_import_dxf_configuration_file(self, registered_tools, mock_context):
        """Test DXF import with configuration file option"""
        tool = registered_tools["hicad_import_file"]

        file_io_mock.Load.return_value = MagicMock()
        options = {"configuration_file": "C:\\HiCAD\\sys\\acadhcad.dat"}

        with patch("hicad_mcp_server.tools.file_tools.os.path.exists", return_value=True):
            response = tool("C:\\model.dxf", "dxf", options)

        assert response["success"] is True
        _, settings = file_io_mock.Load.call_args[0]
        assert settings.ConfigurationFile == options["configuration_file"]

    def test_import_iges_uses_cadfix_settings(self, registered_tools, mock_context):
        """Test IGES import uses CADfix settings"""
        tool = registered_tools["hicad_import_file"]

        file_io_mock.Load.return_value = MagicMock()

        with patch("hicad_mcp_server.tools.file_tools.os.path.exists", return_value=True):
            response = tool("C:\\model.igs", "igs")

        assert response["success"] is True
        _, settings = file_io_mock.Load.call_args[0]
        assert settings.Format == DummyCADfixImportSettings.FileFormat.IGES

    def test_export_existing_file_without_overwrite(self, registered_tools, mock_context):
        """Test export refuses to overwrite without option"""
        tool = registered_tools["hicad_export_file"]

        with patch("hicad_mcp_server.tools.file_tools.os.path.isdir", return_value=False), \
                patch("hicad_mcp_server.tools.file_tools.os.path.exists", return_value=True):
            response = tool("C:\\exports\\out.step", "step")

        assert response["success"] is False
        assert response["error"]["error_code"] == "hicad_validation_error"

    def test_export_step_document(self, registered_tools, mock_context):
        """Test STEP export for full document"""
        tool = registered_tools["hicad_export_file"]

        with patch("hicad_mcp_server.tools.file_tools.os.path.isdir", return_value=False), \
                patch("hicad_mcp_server.tools.file_tools.os.path.exists", side_effect=[False, True]), \
                patch("hicad_mcp_server.tools.file_tools.os.path.getsize", return_value=1024), \
                patch("hicad_mcp_server.tools.file_tools.os.makedirs"):
            response = tool("C:\\exports\\out.step", "step", "document", {"overwrite": True})

        assert response["success"] is True
        _, settings = file_io_mock.Save.call_args[0]
        assert isinstance(settings, DummyStepExportSettings)

    def test_export_step_selection_uses_selected_nodes(self, registered_tools, mock_context):
        """Test STEP export uses selected nodes when requested"""
        tool = registered_tools["hicad_export_file"]

        mock_scene = MagicMock()
        mock_scene.SelectedNodes = [MagicMock(), MagicMock()]
        mock_context.ActiveScene = mock_scene

        with patch("hicad_mcp_server.tools.file_tools.os.path.isdir", return_value=False), \
                patch("hicad_mcp_server.tools.file_tools.os.path.exists", side_effect=[False, True]), \
                patch("hicad_mcp_server.tools.file_tools.os.path.getsize", return_value=2048), \
                patch("hicad_mcp_server.tools.file_tools.os.makedirs"):
            response = tool("C:\\exports\\sel.step", "step", "selection", {"overwrite": True})

        assert response["success"] is True
        _, settings = file_io_mock.Save.call_args[0]
        assert settings.nodes == mock_scene.SelectedNodes

    def test_export_cadfix_selection_sets_nodes(self, registered_tools, mock_context):
        """Test CADfix export uses selected nodes"""
        tool = registered_tools["hicad_export_file"]

        mock_scene = MagicMock()
        mock_scene.SelectedNodes = [MagicMock()]
        mock_context.ActiveScene = mock_scene

        with patch("hicad_mcp_server.tools.file_tools.os.path.isdir", return_value=False), \
                patch("hicad_mcp_server.tools.file_tools.os.path.exists", side_effect=[False, True]), \
                patch("hicad_mcp_server.tools.file_tools.os.path.getsize", return_value=512), \
                patch("hicad_mcp_server.tools.file_tools.os.makedirs"):
            response = tool("C:\\exports\\out.dxf", "dxf", "selection", {"overwrite": True})

        assert response["success"] is True
        _, settings = file_io_mock.Save.call_args[0]
        assert settings.Nodes == mock_scene.SelectedNodes
        assert settings.Format == DummyCADfixExportSettings.FileFormat.DXF

    def test_export_invalid_scope(self, registered_tools, mock_context):
        """Test export rejects invalid scope"""
        tool = registered_tools["hicad_export_file"]

        with patch("hicad_mcp_server.tools.file_tools.os.path.isdir", return_value=False), \
                patch("hicad_mcp_server.tools.file_tools.os.path.exists", return_value=False):
            response = tool("C:\\exports\\out.step", "step", "invalid")

        assert response["success"] is False
        assert response["error"]["error_code"] == "hicad_validation_error"
