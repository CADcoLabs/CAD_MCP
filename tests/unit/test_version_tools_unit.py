"""
Unit tests for HiCAD version tools.
"""

import sys
import types

from unittest.mock import Mock

from hicad_mcp_server.tools import version_tools


def _install_fake_session(monkeypatch, **attrs):
    isd_module = types.ModuleType("ISD")
    scripting_module = types.ModuleType("ISD.Scripting")
    session = types.SimpleNamespace(**attrs)
    scripting_module.Session = session
    isd_module.Scripting = scripting_module
    monkeypatch.setitem(sys.modules, "ISD", isd_module)
    monkeypatch.setitem(sys.modules, "ISD.Scripting", scripting_module)


def test_get_version_with_session_version(monkeypatch):
    _install_fake_session(monkeypatch, Version="2025.1.0")
    mock_conn = Mock()
    mock_conn.is_connected.return_value = True
    mock_conn._hicad_api_path = r"C:\HiCAD\exe\API"
    monkeypatch.setattr(version_tools, "_connection_manager", mock_conn)

    result = version_tools.hicad_get_version()

    assert result["success"] is True
    assert result["result"]["version"] == "2025.1.0"
    assert result["result"]["connected"] is True


def test_get_version_without_version_attr(monkeypatch):
    _install_fake_session(monkeypatch)
    mock_conn = Mock()
    mock_conn.is_connected.return_value = False
    mock_conn._hicad_api_path = r"C:\HiCAD\exe\API"
    monkeypatch.setattr(version_tools, "_connection_manager", mock_conn)

    result = version_tools.hicad_get_version()

    assert result["success"] is True
    assert result["result"]["version"] == "Unknown"


def test_get_session_info_with_session_fields(monkeypatch):
    _install_fake_session(monkeypatch, ActiveDocument="test.hicad", UserName="tester")
    mock_conn = Mock()
    mock_conn.is_connected.return_value = True
    mock_conn.get_state.return_value = types.SimpleNamespace(value="connected")
    mock_conn.health_check.return_value = True
    mock_conn._last_error = None
    monkeypatch.setattr(version_tools, "_connection_manager", mock_conn)

    result = version_tools.hicad_get_session_info()

    assert result["success"] is True
    assert result["result"]["connected"] is True
    assert result["result"]["connection_state"] == "connected"
    assert result["result"]["active_document"] == "test.hicad"
    assert result["result"]["username"] == "tester"


def test_get_session_info_without_session_fields(monkeypatch):
    _install_fake_session(monkeypatch)
    mock_conn = Mock()
    mock_conn.is_connected.return_value = False
    mock_conn.get_state.return_value = types.SimpleNamespace(value="disconnected")
    mock_conn.health_check.return_value = False
    mock_conn._last_error = "no connection"
    monkeypatch.setattr(version_tools, "_connection_manager", mock_conn)

    result = version_tools.hicad_get_session_info()

    assert result["success"] is True
    assert result["result"]["connected"] is False
    assert result["result"]["connection_state"] == "disconnected"
    assert result["result"]["last_error"] == "no connection"


def test_list_assemblies_fallback(monkeypatch):
    mock_conn = Mock()
    monkeypatch.setattr(version_tools, "_connection_manager", mock_conn)
    monkeypatch.setitem(sys.modules, "System", None)

    result = version_tools.hicad_list_assemblies()

    assert result["success"] is True
    assert "loaded_assemblies" in result["result"]
    assert len(result["result"]["loaded_assemblies"]) > 0


def test_list_assemblies_with_mocked_system(monkeypatch):
    class _MockAssemblyName:
        def __init__(self, name):
            self.Name = name

    class _MockAssembly:
        def __init__(self, name):
            self._name = name
            self.FullName = f"{name}, Version=1.0.0.0"
            self.Location = r"C:\HiCAD\exe\API\mock.dll"

        def GetName(self):
            return _MockAssemblyName(self._name)

    class _MockDomain:
        @staticmethod
        def GetAssemblies():
            return [_MockAssembly("ISD.CAD.Creators"), _MockAssembly("Other.Lib")]

    class _MockAppDomain:
        CurrentDomain = _MockDomain()

    mock_system = types.SimpleNamespace(AppDomain=_MockAppDomain())
    monkeypatch.setitem(sys.modules, "System", mock_system)

    result = version_tools.hicad_list_assemblies()

    assert result["success"] is True
    assert result["result"]["total_count"] == 1
    assert result["result"]["loaded_assemblies"][0]["name"] == "ISD.CAD.Creators"
