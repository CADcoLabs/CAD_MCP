"""Unit tests for tool registry."""
import builtins
import sys
from unittest.mock import MagicMock

sys.modules.setdefault("clr", MagicMock())

from hicad_mcp_server.tools import register_all_tools


def test_register_all_tools_handles_missing_optional_modules(monkeypatch):
    mcp = MagicMock()
    conn = MagicMock()
    real_import = builtins.__import__

    def _fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name.endswith("data_tools") or name.endswith("file_tools"):
            raise ImportError("missing")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", _fake_import)
    register_all_tools(mcp, conn)
