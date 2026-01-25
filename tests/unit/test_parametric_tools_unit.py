"""
Unit tests for parametric HCM tools.
"""

from hicad_mcp_server.tools import geometry_tools


def _install_sidecar(monkeypatch, result):
    class _Router:
        def execute_tool(self, _tool_name, _args, **_kwargs):
            return result

    monkeypatch.setattr(geometry_tools, "get_sidecar_router", lambda: _Router())



def test_set_hcm_variable_requires_name():
    result = geometry_tools.hicad_set_hcm_variable(name="", value=1)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_set_hcm_variable_requires_value():
    result = geometry_tools.hicad_set_hcm_variable(name="i_nr", value=None)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_set_hcm_variable_rejects_non_string_comment():
    result = geometry_tools.hicad_set_hcm_variable(name="i_nr", value=4, comment=123)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_set_hcm_variable_rejects_non_string_part_id():
    result = geometry_tools.hicad_set_hcm_variable(name="i_nr", value=4, part_id=123)
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_set_hcm_variable_prefers_sidecar(monkeypatch):
    _install_sidecar(monkeypatch, {"name": "i_nr", "value": 4})

    result = geometry_tools.hicad_set_hcm_variable(name="i_nr", value=4)

    assert result["success"] is True
    assert result["result"]["name"] == "i_nr"


def test_apply_hcm_constraint_requires_constraint_type():
    result = geometry_tools.hicad_apply_hcm_constraint(
        constraint_type="",
        entity1_id="Point_0",
        entity2_id="Axis",
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_apply_hcm_constraint_requires_entity1_id():
    result = geometry_tools.hicad_apply_hcm_constraint(
        constraint_type="distance_x",
        entity1_id="",
        entity2_id="Axis",
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_apply_hcm_constraint_requires_entity2_for_distance():
    result = geometry_tools.hicad_apply_hcm_constraint(
        constraint_type="distance_x",
        entity1_id="Point_0",
        entity2_id=None,
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_apply_hcm_constraint_rejects_invalid_type():
    result = geometry_tools.hicad_apply_hcm_constraint(
        constraint_type="parallel",
        entity1_id="Point_0",
        entity2_id="Axis",
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_apply_hcm_constraint_rejects_invalid_value_type():
    result = geometry_tools.hicad_apply_hcm_constraint(
        constraint_type="distance_x",
        entity1_id="Point_0",
        entity2_id="Axis",
        value={"bad": True},
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_apply_hcm_constraint_prefers_sidecar(monkeypatch):
    _install_sidecar(monkeypatch, {"constraint_type": "distance_x"})

    result = geometry_tools.hicad_apply_hcm_constraint(
        constraint_type="distance_x",
        entity1_id="Point_0",
        entity2_id="Axis",
    )

    assert result["success"] is True
    assert result["result"]["constraint_type"] == "distance_x"


def test_attach_flange_requires_part_id():
    result = geometry_tools.hicad_attach_flange(
        part_id="",
        edge_id=0,
        length=25.4,
        angle=90,
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_attach_flange_requires_edge_id():
    result = geometry_tools.hicad_attach_flange(
        part_id="123",
        edge_id=None,
        length=25.4,
        angle=90,
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_attach_flange_requires_length():
    result = geometry_tools.hicad_attach_flange(
        part_id="123",
        edge_id=0,
        length=None,
        angle=90,
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_attach_flange_requires_angle():
    result = geometry_tools.hicad_attach_flange(
        part_id="123",
        edge_id=0,
        length=25.4,
        angle=None,
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_attach_flange_rejects_invalid_edge_id_type():
    result = geometry_tools.hicad_attach_flange(
        part_id="123",
        edge_id=["bad"],
        length=25.4,
        angle=90,
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_attach_flange_rejects_invalid_length_type():
    result = geometry_tools.hicad_attach_flange(
        part_id="123",
        edge_id=0,
        length={"bad": True},
        angle=90,
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_attach_flange_rejects_invalid_angle_type():
    result = geometry_tools.hicad_attach_flange(
        part_id="123",
        edge_id=0,
        length=25.4,
        angle={"bad": True},
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_attach_flange_rejects_invalid_bend_radius_type():
    result = geometry_tools.hicad_attach_flange(
        part_id="123",
        edge_id=0,
        length=25.4,
        angle=90,
        bend_radius="bad",
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_attach_flange_rejects_invalid_fitting_mode_type():
    result = geometry_tools.hicad_attach_flange(
        part_id="123",
        edge_id=0,
        length=25.4,
        angle=90,
        fitting_mode=123,
    )
    assert result["success"] is False
    assert result["error"]["error_code"] == "hicad_validation_error"


def test_attach_flange_prefers_sidecar(monkeypatch):
    _install_sidecar(monkeypatch, {"part_id": "123", "edge_index": 0})

    result = geometry_tools.hicad_attach_flange(
        part_id="123",
        edge_id=0,
        length=25.4,
        angle=90,
    )

    assert result["success"] is True
    assert result["result"]["part_id"] == "123"
