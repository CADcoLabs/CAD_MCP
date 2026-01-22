"""
Unit tests for HiCAD geometry tools.
"""

import sys
import types

from hicad_mcp_server.tools import geometry_tools


def test_create_beam_invalid_profile():
    result = geometry_tools.hicad_create_beam(profile="", height=100.0)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_beam_negative_height():
    result = geometry_tools.hicad_create_beam(profile="IPE200", height=-10.0)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_beam_negative_width():
    result = geometry_tools.hicad_create_beam(profile="IPE200", height=10.0, width=-5.0)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_beam_invalid_position():
    result = geometry_tools.hicad_create_beam(profile="IPE200", height=10.0, position=[0, 0])
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_path_requires_two_points():
    result = geometry_tools.hicad_create_path(points=[[0, 0]], closed=False)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_path_validates_point_format():
    result = geometry_tools.hicad_create_path(points=[[0, 0], [1, 2, 3]], closed=False)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_part_requires_type():
    result = geometry_tools.hicad_create_part(part_type="", parameters={})
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_part_requires_position_length():
    result = geometry_tools.hicad_create_part(part_type="box", parameters={}, position=[0, 0])
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_part_box_requires_positive_dimensions():
    params = {"width": -1, "height": 1, "depth": 1}
    result = geometry_tools.hicad_create_part(part_type="box", parameters=params)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_part_cylinder_requires_positive_dimensions():
    params = {"radius": 1, "height": 0}
    result = geometry_tools.hicad_create_part(part_type="cylinder", parameters=params)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_part_extrusion_requires_profile_points():
    params = {"profile": [[0, 0], [1, 0]], "height": 10}
    result = geometry_tools.hicad_create_part(part_type="extrusion", parameters=params)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_part_extrusion_requires_point_format():
    params = {"profile": [[0, 0], [1, 0], [1, 1, 1]], "height": 10}
    result = geometry_tools.hicad_create_part(part_type="extrusion", parameters=params)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_part_extrusion_requires_positive_height():
    params = {"profile": [[0, 0], [1, 0], [1, 1]], "height": -1}
    result = geometry_tools.hicad_create_part(part_type="extrusion", parameters=params)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_part_rejects_unsupported_type():
    result = geometry_tools.hicad_create_part(part_type="sphere", parameters={})
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_beam_prefers_sidecar(monkeypatch):
    class _Router:
        def execute_tool(self, _tool_name, _args, **_kwargs):
            return {"beam_id": "sidecar"}

    class _FailContextManager:
        def __init__(self, *_args, **_kwargs):
            raise AssertionError("Context manager should not be used when sidecar returns")

    monkeypatch.setattr(geometry_tools, "get_sidecar_router", lambda: _Router())
    monkeypatch.setattr(geometry_tools, "HiCADContextManager", _FailContextManager)

    result = geometry_tools.hicad_create_beam(profile="IPE200", height=100.0)

    assert result["success"] is True
    assert result["result"]["beam_id"] == "sidecar"


def _install_fake_creators(monkeypatch):
    isd_module = types.ModuleType("ISD")
    cad_module = types.ModuleType("ISD.CAD")
    creators_module = types.ModuleType("ISD.CAD.Creators")
    creators_paths_module = types.ModuleType("ISD.CAD.Creators.Paths")

    class _FakePath:
        def GetHashCode(self):
            return 123

    class _FakePart:
        def GetHashCode(self):
            return 456

    class _FakeCreator:
        def __init__(self):
            self.CrossSection = None
            self.Sweepline = None

    class _FakeBlockCreator:
        def __init__(self):
            self.Length = 0
            self.Width = 0
            self.Height = 0

    class _FakeCylinderCreator:
        def __init__(self):
            self.Radius = 0
            self.Height = 0

    class _FakePolygonCreator:
        @staticmethod
        def CreatePath(_):
            return _FakePath()

    creators_module.PathSweepCreator = _FakeCreator
    creators_module.BlockCreator = _FakeBlockCreator
    creators_module.CylinderCreator = _FakeCylinderCreator
    creators_paths_module.PolygonCreator = _FakePolygonCreator

    cad_module.Creators = creators_module
    isd_module.CAD = cad_module

    monkeypatch.setitem(sys.modules, "ISD", isd_module)
    monkeypatch.setitem(sys.modules, "ISD.CAD", cad_module)
    monkeypatch.setitem(sys.modules, "ISD.CAD.Creators", creators_module)
    monkeypatch.setitem(sys.modules, "ISD.CAD.Creators.Paths", creators_paths_module)

    return _FakePart


def _install_fake_context_manager(monkeypatch, fake_part_cls):
    class _FakeContext:
        def CreatePart(self, _):
            return fake_part_cls()

    class _FakeContextManager:
        def __init__(self, _):
            pass

        def create_unconstrained_context(self):
            return _FakeContext()

        def begin_context(self, _):
            return True

        def end_context(self):
            return True

        def cleanup_contexts(self):
            return None

    monkeypatch.setattr(geometry_tools, "HiCADContextManager", _FakeContextManager)
    monkeypatch.setattr(geometry_tools, "_build_point2d_list", lambda points: points)
    monkeypatch.setattr(geometry_tools, "_build_point3d_list", lambda points: points)
    monkeypatch.setattr(geometry_tools, "_to_oriented_extent", lambda value: value)
    monkeypatch.setattr(geometry_tools, "_to_radius", lambda value: value)


def test_create_beam_success(monkeypatch):
    fake_part_cls = _install_fake_creators(monkeypatch)
    _install_fake_context_manager(monkeypatch, fake_part_cls)

    result = geometry_tools.hicad_create_beam(profile="IPE200", height=1000.0, width=200.0)

    assert result["success"] is True
    assert result["result"]["beam_id"] == "456"


def test_create_path_success(monkeypatch):
    _install_fake_creators(monkeypatch)
    _install_fake_context_manager(monkeypatch, object)

    result = geometry_tools.hicad_create_path(points=[[0, 0], [1, 0], [1, 1]], closed=True)

    assert result["success"] is True
    assert result["result"]["path_id"] == "123"


def test_create_part_box_success(monkeypatch):
    fake_part_cls = _install_fake_creators(monkeypatch)
    _install_fake_context_manager(monkeypatch, fake_part_cls)

    params = {"width": 10, "height": 20, "depth": 30}
    result = geometry_tools.hicad_create_part(part_type="box", parameters=params)

    assert result["success"] is True
    assert result["result"]["part_id"] == "456"


def test_create_part_cylinder_success(monkeypatch):
    fake_part_cls = _install_fake_creators(monkeypatch)
    _install_fake_context_manager(monkeypatch, fake_part_cls)

    params = {"radius": 5, "height": 25}
    result = geometry_tools.hicad_create_part(part_type="cylinder", parameters=params)

    assert result["success"] is True
    assert result["result"]["part_id"] == "456"


def test_create_part_extrusion_success(monkeypatch):
    fake_part_cls = _install_fake_creators(monkeypatch)
    _install_fake_context_manager(monkeypatch, fake_part_cls)

    params = {"profile": [[0, 0], [1, 0], [1, 1]], "height": 10}
    result = geometry_tools.hicad_create_part(part_type="extrusion", parameters=params)

    assert result["success"] is True
    assert result["result"]["part_id"] == "456"


def test_create_panel_negative_width():
    result = geometry_tools.hicad_create_panel(width=-100, height=500, thickness=3)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_panel_negative_height():
    result = geometry_tools.hicad_create_panel(width=1000, height=-500, thickness=3)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_panel_negative_thickness():
    result = geometry_tools.hicad_create_panel(width=1000, height=500, thickness=-3)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_panel_invalid_position():
    result = geometry_tools.hicad_create_panel(
        width=1000, height=500, thickness=3, position=[0, 0]
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_panel_negative_flange_length():
    result = geometry_tools.hicad_create_panel(
        width=1000, height=500, thickness=3, flanges={"top": -25.4}
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_panel_invalid_flange_side():
    result = geometry_tools.hicad_create_panel(
        width=1000, height=500, thickness=3, flanges={"front": 25.4}
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_create_panel_prefers_sidecar(monkeypatch):
    class _Router:
        def execute_tool(self, _tool_name, _args, **_kwargs):
            return {"panel_id": "sidecar_panel"}

    class _FailContextManager:
        def __init__(self, *_args, **_kwargs):
            raise AssertionError("Context manager should not be used when sidecar returns")

    monkeypatch.setattr(geometry_tools, "get_sidecar_router", lambda: _Router())
    monkeypatch.setattr(geometry_tools, "HiCADContextManager", _FailContextManager)

    result = geometry_tools.hicad_create_panel(
        width=1000, height=500, thickness=3, flanges={"top": 25.4}
    )

    assert result["success"] is True
    assert result["result"]["panel_id"] == "sidecar_panel"
