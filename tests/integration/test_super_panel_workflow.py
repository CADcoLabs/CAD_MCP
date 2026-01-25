"""
Integration tests for the Super Panel workflow (Task 2.6).

These tests require a live HiCAD session and prepared sketches/parts.
Set environment variables to enable.
"""

import os
import pytest

from hicad_mcp_server.connection_manager import HiCADConnectionManager
from hicad_mcp_server.tools.geometry_tools import (
    hicad_set_hcm_variable,
    hicad_apply_hcm_constraint,
    hicad_attach_flange,
)


_connection_manager = HiCADConnectionManager()


def _ensure_live_connection():
    if not _connection_manager.is_connected():
        try:
            if not _connection_manager.connect():
                pytest.skip("HiCAD is not running or connection failed")
        except Exception as exc:
            pytest.skip(f"HiCAD connection failed: {exc}")


def test_super_panel_set_hcm_variable_live():
    _ensure_live_connection()
    part_id = os.getenv("HICAD_SUPER_PANEL_PART_ID")
    if not part_id:
        pytest.skip("Set HICAD_SUPER_PANEL_PART_ID to a target part ID")

    result = hicad_set_hcm_variable(name="i_nr", value=5, part_id=part_id)
    assert result["success"] is True


@pytest.mark.xfail(reason="Explicit HCM constraint API is not exposed in current HiCAD build")
def test_super_panel_apply_constraints_live():
    _ensure_live_connection()
    sketch_id = os.getenv("HICAD_SUPER_PANEL_SKETCH_ID")
    if not sketch_id:
        pytest.skip("Set HICAD_SUPER_PANEL_SKETCH_ID to a target sketch ID")

    result = hicad_apply_hcm_constraint(
        constraint_type="distance_x",
        entity1_id="Point_0",
        entity2_id="Aux_Line_Vertical",
        sketch_id=sketch_id,
    )
    assert result["success"] is True


def test_super_panel_attach_flange_live():
    _ensure_live_connection()
    part_id = os.getenv("HICAD_SUPER_PANEL_PART_ID")
    edge_id = os.getenv("HICAD_SUPER_PANEL_EDGE_ID")
    if not part_id or not edge_id:
        pytest.skip("Set HICAD_SUPER_PANEL_PART_ID and HICAD_SUPER_PANEL_EDGE_ID")

    result = hicad_attach_flange(
        part_id=part_id,
        edge_id=edge_id,
        length=25.4,
        angle=90,
    )
    assert result["success"] is True
