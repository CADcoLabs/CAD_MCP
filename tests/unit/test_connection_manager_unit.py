"""
Unit tests for HiCAD connection manager and context manager.
"""

import sys
import time
import types

import pytest

from hicad_mcp_server.connection_manager import (
    HiCADConnectionManager,
    HiCADContextManager,
    HiCADConnectionError,
    HiCADAPIError,
    ConnectionState,
)


def _install_fake_scriptbase(monkeypatch, has_expected_attrs=True):
    isd_module = types.ModuleType("ISD")
    scripting_module = types.ModuleType("ISD.Scripting")
    if has_expected_attrs:
        script_base = types.SimpleNamespace(Run=lambda: None)
    else:
        script_base = types.SimpleNamespace()
    scripting_module.ScriptBase = script_base
    isd_module.Scripting = scripting_module
    monkeypatch.setitem(sys.modules, "ISD", isd_module)
    monkeypatch.setitem(sys.modules, "ISD.Scripting", scripting_module)


def _install_fake_contexts(monkeypatch):
    isd_module = types.ModuleType("ISD")
    contexts_module = types.ModuleType("ISD.CAD.Contexts")

    class _FakeContext:
        def Begin(self):
            return None

        def End(self):
            return None

    contexts_module.UnconstrainedContext = _FakeContext
    isd_module.CAD = types.SimpleNamespace(Contexts=contexts_module)
    monkeypatch.setitem(sys.modules, "ISD", isd_module)
    monkeypatch.setitem(sys.modules, "ISD.CAD.Contexts", contexts_module)


def test_connect_success(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.DISCONNECTED
    monkeypatch.setattr("hicad_mcp_server.connection_manager.clr.AddReference", lambda _: None)
    _install_fake_scriptbase(monkeypatch, has_expected_attrs=True)

    assert conn.connect() is True
    assert conn.get_state() == ConnectionState.CONNECTED


def test_connect_missing_attrs(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.DISCONNECTED
    monkeypatch.setattr("hicad_mcp_server.connection_manager.clr.AddReference", lambda _: None)
    _install_fake_scriptbase(monkeypatch, has_expected_attrs=False)

    assert conn.connect() is False
    assert conn.get_state() == ConnectionState.ERROR


def test_connect_import_error(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.DISCONNECTED
    monkeypatch.setattr("hicad_mcp_server.connection_manager.clr.AddReference", lambda _: None)
    monkeypatch.setitem(sys.modules, "ISD.Scripting", None)

    with pytest.raises(HiCADConnectionError):
        conn.connect()


def test_disconnect_resets_state():
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.CONNECTED
    conn._script_base_instance = object()

    assert conn.disconnect() is True
    assert conn.get_state() == ConnectionState.DISCONNECTED


def test_execute_with_retry_recovers(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.DISCONNECTED

    calls = {"count": 0}

    def operation():
        calls["count"] += 1
        if calls["count"] < 2:
            raise RuntimeError("fail once")
        return "ok"

    def _connect():
        conn._state = ConnectionState.CONNECTED
        return True

    monkeypatch.setattr(conn, "connect", _connect)
    monkeypatch.setattr(conn, "disconnect", lambda: True)
    monkeypatch.setattr(time, "sleep", lambda _: None)

    assert conn.execute_with_retry(operation, max_retries=2, retry_delay=0.0) == "ok"


def test_health_check_short_circuit():
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.CONNECTED
    conn._last_health_check = time.time()

    assert conn.health_check() is True


def test_health_check_unhealthy_when_no_scriptbase():
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.CONNECTED
    conn._last_health_check = 0
    conn._script_base_instance = None

    assert conn.health_check() is False


def test_context_manager_create_unconstrained_context_not_connected():
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.DISCONNECTED
    ctx_mgr = HiCADContextManager(conn)

    with pytest.raises(HiCADAPIError):
        ctx_mgr.create_unconstrained_context()


def test_context_manager_create_unconstrained_context_success(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.CONNECTED
    _install_fake_contexts(monkeypatch)
    ctx_mgr = HiCADContextManager(conn)

    context = ctx_mgr.create_unconstrained_context()
    assert context is not None


def test_context_manager_begin_end():
    conn = HiCADConnectionManager()
    ctx_mgr = HiCADContextManager(conn)

    class _FakeContext:
        def Begin(self):
            return None

        def End(self):
            return None

    context = _FakeContext()
    assert ctx_mgr.begin_context(context) is True
    assert ctx_mgr.end_context() is True
    assert ctx_mgr.end_context() is True
