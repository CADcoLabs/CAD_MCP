"""
Unit tests for HiCAD connection manager and context manager.
"""

import sys
import time
import types

import pytest
from unittest.mock import Mock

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


def _install_fake_scriptbase_with_context(monkeypatch, has_context=True):
    isd_module = types.ModuleType("ISD")
    scripting_module = types.ModuleType("ISD.Scripting")
    script_base = types.SimpleNamespace(
        BaseContext=object() if has_context else None,
        HasContext=has_context,
        InitContext=lambda *_: None,
    )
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


def test_connect_success_base_context(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.DISCONNECTED
    monkeypatch.setattr("hicad_mcp_server.connection_manager.clr.AddReference", lambda _: None)
    _install_fake_scriptbase_with_context(monkeypatch, has_context=True)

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


def test_connect_when_already_connected(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.CONNECTED
    monkeypatch.setattr("hicad_mcp_server.connection_manager.logger.info", lambda *_: None)

    assert conn.connect() is True


def test_connect_addreference_warning(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.DISCONNECTED

    def _raise_reference(_):
        raise RuntimeError("missing assembly")

    monkeypatch.setattr("hicad_mcp_server.connection_manager.clr.AddReference", _raise_reference)
    _install_fake_scriptbase(monkeypatch, has_expected_attrs=True)

    assert conn.connect() is True


def test_disconnect_raises_error(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.CONNECTED

    def _raise_info(*_args, **_kwargs):
        raise RuntimeError("log failure")

    monkeypatch.setattr("hicad_mcp_server.connection_manager.logger.info", _raise_info)

    with pytest.raises(HiCADConnectionError):
        conn.disconnect()


def test_execute_with_retry_raises_after_retries(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.DISCONNECTED

    def _connect():
        conn._state = ConnectionState.CONNECTED
        return True

    monkeypatch.setattr(conn, "connect", _connect)
    monkeypatch.setattr(conn, "disconnect", lambda: True)
    monkeypatch.setattr(time, "sleep", lambda *_: None)

    def _operation():
        raise RuntimeError("always fail")

    with pytest.raises(RuntimeError):
        conn.execute_with_retry(_operation, max_retries=1, retry_delay=0.0)


def test_execute_with_retry_connect_failure(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.DISCONNECTED
    monkeypatch.setattr(conn, "connect", lambda: False)

    with pytest.raises(HiCADConnectionError):
        conn.execute_with_retry(lambda: None, max_retries=0, retry_delay=0.0)


def test_health_check_not_connected():
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.DISCONNECTED
    conn._last_health_check = 0

    assert conn.health_check() is False


def test_health_check_handles_base_context_error():
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.CONNECTED
    conn._last_health_check = 0

    class _Broken:
        @property
        def BaseContext(self):
            raise RuntimeError("base context failure")

    conn._script_base_instance = _Broken()

    assert conn.health_check() is False
    assert conn.get_state() == ConnectionState.CONNECTED


def test_execute_hicad_operation_connection_error(monkeypatch):
    conn = HiCADConnectionManager()

    def _raise():
        raise HiCADConnectionError("no connection")

    monkeypatch.setattr(conn, "execute_with_retry", lambda *_: _raise())

    with pytest.raises(HiCADConnectionError):
        conn.execute_hicad_operation(lambda: None)


def test_execute_hicad_operation_api_error(monkeypatch):
    conn = HiCADConnectionManager()
    monkeypatch.setattr(conn, "execute_with_retry", lambda *_: (_ for _ in ()).throw(RuntimeError("boom")))

    with pytest.raises(HiCADAPIError):
        conn.execute_hicad_operation(lambda: None)


def test_create_drawing_context_prefers_drawing(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.CONNECTED

    contexts_module = types.ModuleType("ISD.CAD.Contexts")

    class _DrawingContext:
        pass

    contexts_module.DrawingContext = _DrawingContext
    monkeypatch.setitem(sys.modules, "ISD.CAD.Contexts", contexts_module)

    ctx_mgr = HiCADContextManager(conn)
    context = ctx_mgr.create_drawing_context()
    assert isinstance(context, _DrawingContext)


def test_create_drawing_context_fallback_part(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.CONNECTED

    contexts_module = types.ModuleType("ISD.CAD.Contexts")

    class _PartContext:
        pass

    contexts_module.PartContext = _PartContext
    monkeypatch.setitem(sys.modules, "ISD.CAD.Contexts", contexts_module)

    ctx_mgr = HiCADContextManager(conn)
    context = ctx_mgr.create_drawing_context()
    assert isinstance(context, _PartContext)


def test_create_drawing_context_missing_all(monkeypatch):
    conn = HiCADConnectionManager()
    conn._state = ConnectionState.CONNECTED

    contexts_module = types.ModuleType("ISD.CAD.Contexts")
    monkeypatch.setitem(sys.modules, "ISD.CAD.Contexts", contexts_module)

    ctx_mgr = HiCADContextManager(conn)
    with pytest.raises(HiCADAPIError):
        ctx_mgr.create_drawing_context()


def test_begin_context_uses_activate():
    conn = HiCADConnectionManager()
    ctx_mgr = HiCADContextManager(conn)

    context = types.SimpleNamespace(Activate=Mock())
    assert ctx_mgr.begin_context(context) is True
    context.Activate.assert_called_once()


def test_begin_context_error_pops_stack():
    conn = HiCADConnectionManager()
    ctx_mgr = HiCADContextManager(conn)

    class _BadContext:
        def Begin(self):
            raise RuntimeError("begin fail")

    with pytest.raises(HiCADAPIError):
        ctx_mgr.begin_context(_BadContext())
    assert ctx_mgr._context_stack == []


def test_end_context_uses_deactivate():
    conn = HiCADConnectionManager()
    ctx_mgr = HiCADContextManager(conn)

    context = types.SimpleNamespace(Deactivate=Mock())
    ctx_mgr.begin_context(context)
    assert ctx_mgr.end_context() is True
    context.Deactivate.assert_called_once()


def test_end_context_error():
    conn = HiCADConnectionManager()
    ctx_mgr = HiCADContextManager(conn)

    class _BadContext:
        def End(self):
            raise RuntimeError("end fail")

    ctx_mgr.begin_context(_BadContext())
    with pytest.raises(HiCADAPIError):
        ctx_mgr.end_context()


def test_cleanup_contexts_handles_errors():
    conn = HiCADConnectionManager()
    ctx_mgr = HiCADContextManager(conn)

    class _BadContext:
        def End(self):
            raise RuntimeError("end fail")

    ctx_mgr._context_stack.append(_BadContext())
    ctx_mgr._active_contexts.append("dummy")
    ctx_mgr.cleanup_contexts()
    assert ctx_mgr._active_contexts == []
