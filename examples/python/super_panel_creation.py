"""Example: Create a parametric sheet metal panel and add flanges.

Notes:
- hicad_set_hcm_variable and hicad_attach_flange require the HiCAD sidecar.
- hicad_apply_hcm_constraint is not supported in the current API build (manual constraints only).
- edge_id can be an edge index or edge hash; index order follows HiCAD's edge list.
"""

from hicad_mcp_server.tools.geometry_tools import (
    hicad_attach_flange,
    hicad_create_panel,
    hicad_set_hcm_variable,
)


def main() -> None:
    panel_response = hicad_create_panel(
        width=1000,
        height=500,
        thickness=3,
        flanges={"top": 25.4, "bottom": 25.4, "left": 25.4, "right": 25.4},
        position=[0, 0, 0],
    )

    if not panel_response.get("success"):
        raise RuntimeError(panel_response.get("error"))

    panel_id = panel_response["result"]["panel_id"]

    hicad_set_hcm_variable(
        name="i_l",
        value=1200,
        comment="Panel width",
        part_id=panel_id,
    )

    hicad_set_hcm_variable(
        name="i_h",
        value=600,
        comment="Panel height",
        part_id=panel_id,
    )

    hicad_attach_flange(
        part_id=panel_id,
        edge_id=2,
        length=30,
        angle=90,
        fitting_mode="no_shortening",
    )


if __name__ == "__main__":
    main()
