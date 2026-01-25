# HiCAD MCP Tool Specifications

**Version**: 1.3
**Last Updated**: 2026-01-24
**Total Tools**: 17

---

## Standard Response Envelope

All tools return a standardized response:

```json
{
  "success": true,
  "result": {},
  "error": null
}
```

When `success` is false, `result` is null and `error` contains the mapped error details.

---

## Table of Contents

1. Version Tools (3)
2. Geometry Tools (7)
3. Data Tools (3)
4. Feature Tree Tools (2)
5. File Tools (2)
6. API Discoveries (Task 2.2)
7. Known Limitations

---

## Version Tools

### hicad_get_version

**Category**: Information
**Description**: Returns HiCAD version information and connection status.
**API Used**: `ISD.Scripting.Session.Version`
**Requires HiCAD**: No (returns connection health if not connected)

**Parameters**: None

**Result Payload**:
```json
{
  "version": "2025.1.0",
  "api_path": "C:\\HiCAD\\exe\\API",
  "connected": true
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.version_tools import hicad_get_version

response = hicad_get_version()
print(response["result"]["version"])
```

**Error Cases**:
- Connection error accessing `Session`.

---

### hicad_get_session_info

**Category**: Information
**Description**: Returns session state and connection health.
**API Used**: `ISD.Scripting.Session`, `HiCADConnectionManager.health_check()`
**Requires HiCAD**: Yes

**Parameters**: None

**Result Payload**:
```json
{
  "connected": true,
  "connection_state": "connected",
  "health_check": true,
  "last_error": null,
  "active_document": "C:\\Projects\\Model.hic",
  "username": "Engineer1"
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.version_tools import hicad_get_session_info

response = hicad_get_session_info()
print(response["result"]["connection_state"])
```

**Error Cases**:
- Session attributes unavailable.

---

### hicad_list_assemblies

**Category**: Information
**Description**: Lists loaded HiCAD assemblies for debugging.
**API Used**: `System.AppDomain.CurrentDomain.GetAssemblies()`
**Requires HiCAD**: Yes

**Parameters**: None

**Result Payload**:
```json
{
  "loaded_assemblies": [
    {
      "name": "ISD.Scripting",
      "full_name": "ISD.Scripting, Version=2025.1.0.0",
      "location": "C:\\HiCAD\\exe\\API\\ISD.Scripting.dll"
    }
  ],
  "total_count": 5
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.version_tools import hicad_list_assemblies

response = hicad_list_assemblies()
print(response["result"]["total_count"])
```

**Error Cases**:
- Assembly list access fails (tool returns a minimal fallback list).

---

## Geometry Tools

### hicad_create_beam

**Category**: Creation
**Description**: Creates a structural beam sweep using a rectangular profile.
**API Used**: `ISD.CAD.Creators.PathSweepCreator`, `ISD.CAD.Creators.Paths.PolygonCreator`
**Requires HiCAD**: Yes

**Parameters**:
- `profile` (string, required): Beam profile code (stored for metadata only).
- `height` (float, required): Beam length in mm.
- `width` (float, optional): Cross-section size in mm.
- `position` (list[float], optional): [x, y, z] start coordinates.

**Result Payload**:
```json
{
  "beam_id": "12345678",
  "profile": "IPE200",
  "dimensions": {
    "height": 200.0,
    "width": 200.0,
    "length": 3000.0
  },
  "position": [0, 0, 0],
  "message": "Successfully created beam sweep for profile IPE200"
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.geometry_tools import hicad_create_beam

response = hicad_create_beam("IPE200", 3000, 200, [0, 0, 0])
print(response["result"]["beam_id"])
```

**Error Cases**:
- Invalid dimensions or profile string.
- HiCAD context creation failure.

---

### hicad_create_path

**Category**: Creation
**Description**: Creates a 2D path from point coordinates.
**API Used**: `ISD.CAD.Creators.Paths.PolygonCreator`
**Requires HiCAD**: Yes

**Parameters**:
- `points` (list[list[float]], required): List of [x, y] points.
- `closed` (bool, optional): Closes the path when true.

**Result Payload**:
```json
{
  "path_id": "987654",
  "point_count": 4,
  "closed": true,
  "message": "Successfully created path with 4 points"
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.geometry_tools import hicad_create_path

response = hicad_create_path([[0, 0], [100, 0], [100, 100], [0, 100]], closed=True)
print(response["result"]["path_id"])
```

**Error Cases**:
- Fewer than 2 points or malformed points.

---

### hicad_create_part

**Category**: Creation
**Description**: Creates a basic part (box, cylinder, or extrusion).
**API Used**: `ISD.CAD.Creators.BlockCreator`, `ISD.CAD.Creators.CylinderCreator`, `ISD.CAD.Creators.PathSweepCreator`
**Requires HiCAD**: Yes

**Parameters**:
- `part_type` (string, required): `box`, `cylinder`, or `extrusion`.
- `parameters` (object, required): Dimensions for the part type.
- `position` (list[float], optional): [x, y, z] start coordinates.

**Result Payload**:
```json
{
  "part_id": "246810",
  "part_type": "box",
  "parameters": {"width": 100, "height": 50, "depth": 75},
  "position": [0, 0, 0],
  "message": "Successfully created box part"
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.geometry_tools import hicad_create_part

response = hicad_create_part("box", {"width": 100, "height": 50, "depth": 75})
print(response["result"]["part_id"])
```

**Error Cases**:
- Unsupported part type or invalid parameters.

---

### hicad_create_panel

**Category**: Creation (Sheet Metal)
**Description**: Creates a parametric sheet-metal panel with flanges using proper sheet metal operations (not sweeps).
**API Used**: `ISD.CAD.SheetMetal.BaseSheetCreator2`, `ISD.CAD.SheetMetal.AttachFlange2`
**Requires HiCAD**: Yes

**Parameters**:
- `width` (float, required): Panel width in mm (maps to parametric variable `i_l`)
- `height` (float, required): Panel height in mm (maps to parametric variable `i_h`)
- `thickness` (float, required): Sheet thickness in mm
- `flanges` (object, optional): Flange configuration with keys:
  - `top` (float): Top flange length in mm (0 or omit for no flange)
  - `bottom` (float): Bottom flange length in mm
  - `left` (float): Left flange length in mm
  - `right` (float): Right flange length in mm
- `position` (list[float], optional): [x, y, z] placement coordinates (default: [0, 0, 0])
- `name` (string, optional): Part name for catalogue

**Result Payload**:
```json
{
  "panel_id": "987654321",
  "dimensions": {
    "width": 1000.0,
    "height": 500.0,
    "thickness": 3.0
  },
  "flanges": {
    "top": 25.4,
    "bottom": 25.4,
    "left": 25.4,
    "right": 25.4
  },
  "position": [0, 0, 0],
  "message": "Successfully created sheet metal panel with flanges"
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.geometry_tools import hicad_create_panel

# Create panel with 1" flanges on all sides
response = hicad_create_panel(
    width=1000,
    height=500,
    thickness=3,
    flanges={"top": 25.4, "bottom": 25.4, "left": 25.4, "right": 25.4},
    position=[0, 0, 0]
)
print(response["result"]["panel_id"])
```

**Error Cases**:
- Invalid dimensions (width, height, thickness must be positive)
- Invalid flange configuration (negative flange lengths)
- Sheet Metal API initialization failure
- Edge selection failure for flange attachment

**Implementation Notes**:
- Uses `BaseSheetCreator2` to create rectangular base sheet
- Applies `AttachFlange2` modifiers to attach flanges to edges
- Does not assign parametric variables automatically (use `hicad_set_hcm_variable` after creation)
- Follows HiCAD IMPERIAL Element Installation tutorial workflow (pages 92-99)
- Does NOT use PathSweepCreator (sweeps cause missing flanges)

---

### hicad_set_hcm_variable

**Category**: Creation (Parametrics)
**Description**: Creates or updates an HCM variable for the active part or a specified part.
**API Used**: `ISD.CAD.Data.VariableSet`, `ISD.CAD.Data.VariableSetExtensions`, `ISD.CAD.Data.VariableExpressionSet`
**Requires HiCAD**: Yes (sidecar)

**Parameters**:
- `name` (string, required): Variable name (e.g., `i_l`, `i_h`, `thickness`).
- `value` (number or string, required): Numeric value or expression string.
- `comment` (string, optional): Comment to store on the variable.
- `part_id` (string, optional): Target part hash ID (defaults to active part).

**Result Payload**:
```json
{
  "name": "i_l",
  "part_id": "987654321",
  "is_formula": false,
  "value": 1200.0,
  "comment": "Panel width"
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.geometry_tools import hicad_set_hcm_variable

response = hicad_set_hcm_variable(
    name="i_l",
    value=1200,
    comment="Panel width"
)
print(response["result"]["value"])
```

**Error Cases**:
- Part not found or no active part.
- VariableSet unavailable for the part.
- Expression values require `VariableExpressionSet` support.
- Sidecar not connected.

---

### hicad_apply_hcm_constraint

**Category**: Creation (Parametrics)
**Description**: Requests a 2D sketch HCM constraint between entities.
**API Used**: Intended `ISD.CAD.Data.Sketch`, `HCM` constraint APIs (not exposed in current build).
**Requires HiCAD**: Yes (sidecar)

**Parameters**:
- `constraint_type` (string, required): `distance_x`, `distance_y`, `distance_absolute`, `coincident`, `fix`.
- `entity1_id` (string, required): Sketch entity identifier.
- `entity2_id` (string, optional): Second entity identifier (required unless `constraint_type` is `fix`).
- `value` (number or string, optional): Dimension value when applicable.
- `sketch_id` (string, optional): Sketch identifier (defaults to active sketch).

**Example Usage**:
```python
from hicad_mcp_server.tools.geometry_tools import hicad_apply_hcm_constraint

response = hicad_apply_hcm_constraint(
    constraint_type="coincident",
    entity1_id="123",
    entity2_id="456"
)
```

**Error Cases**:
- Returns `NotSupportedException` because explicit HCM constraints are not exposed via the current HiCAD API.
- No active sketch or invalid entity IDs.
- Sidecar not connected.

---

### hicad_attach_flange

**Category**: Creation (Sheet Metal)
**Description**: Attaches a flange to an existing sheet metal part edge.
**API Used**: `ISD.CAD.SheetMetal.AttachFlange2`
**Requires HiCAD**: Yes (sidecar)

**Parameters**:
- `part_id` (string, required): Target sheet metal part ID.
- `edge_id` (string or number, required): Edge index or edge hash code string.
- `length` (number or string, required): Flange length in mm (must parse to a positive number).
- `angle` (number or string, required): Flange angle in degrees (must parse to a positive number).
- `bend_radius` (number, optional): Bend radius in mm (defaults to 2x thickness when available).
- `fitting_mode` (string, optional): Flange fitting mode (examples: `no_shortening`, `shortening_external`, `shortening_internal`,
  `angle_dependent_external`, `angle_dependent_internal`, `shorten_to_tangent_ext`, `shorten_to_tangent_int`,
  `up_to_plane_external`, `up_to_plane_internal`).

**Result Payload**:
```json
{
  "part_id": "987654321",
  "edge_index": 2,
  "length": 30.0,
  "angle": 90.0,
  "fitting_mode": "ShorteningExternal",
  "bend_radius": 6.0
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.geometry_tools import hicad_attach_flange

response = hicad_attach_flange(
    part_id="987654321",
    edge_id=2,
    length=30,
    angle=90,
    fitting_mode="no_shortening"
)
print(response["result"]["edge_index"])
```

**Error Cases**:
- Part not found or not a sheet metal part.
- Edge index out of range or edge hash not found.
- Non-positive length or angle.
- Unsupported `fitting_mode` string.
- Sidecar not connected.

---

## Data Tools

### hicad_query_parts

**Category**: Query
**Description**: Returns a list of parts with optional filters.
**API Used**: `context.MainAssembly`, `Node.SubParts`, `Node.Parts`
**Requires HiCAD**: Yes

**Parameters**:
- `filters` (object, optional): Key-value filters (e.g., material, type).

**Result Payload**:
```json
{
  "parts": [
    {"id": "1", "name": "Root", "type": "Assembly"},
    {"id": "2", "name": "Beam", "type": "Part", "material": "Steel"}
  ],
  "count": 2,
  "filters_applied": {}
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.data_tools import hicad_query_parts

response = hicad_query_parts({"material": "Steel"})
print(response["result"]["count"])
```

**Error Cases**:
- No active assembly or context failure.

---

### hicad_get_part_properties

**Category**: Query
**Description**: Returns detailed properties for a specific part ID.
**API Used**: `Node.GetHashCode()`, `Node.BoundingBox`
**Requires HiCAD**: Yes

**Parameters**:
- `part_id` (string, required): Hash code ID of the target node.

**Result Payload**:
```json
{
  "part_id": "2",
  "properties": {
    "id": "2",
    "name": "Beam",
    "type": "Part",
    "material": "Steel",
    "bounding_box": {
      "min": [0, 0, 0],
      "max": [100, 200, 300]
    }
  },
  "message": "Retrieved properties for part 2"
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.data_tools import hicad_get_part_properties

response = hicad_get_part_properties("2")
print(response["result"]["properties"]["material"])
```

**Error Cases**:
- Part ID not found.

---

### hicad_traverse_assembly

**Category**: Query
**Description**: Traverses assemblies and returns hierarchical structure.
**API Used**: `Node.SubParts`, `Node.Parts`
**Requires HiCAD**: Yes

**Parameters**:
- `assembly_id` (string, optional): Target assembly node ID.
- `max_depth` (int, optional): Depth limit (default 5).

**Result Payload**:
```json
{
  "assembly_structure": {
    "id": "root",
    "name": "Root",
    "type": "Assembly",
    "children": []
  },
  "max_depth_used": 5,
  "assembly_id": "root"
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.data_tools import hicad_traverse_assembly

response = hicad_traverse_assembly(max_depth=2)
print(response["result"]["assembly_id"])
```

**Error Cases**:
- Assembly ID not found.

---

## Feature Tree Tools

### hicad_get_feature_tree

**Category**: Data Query  
**Description**: Lists all features in a part's construction history (feature protocol).  
**API Used**: `ISD.CAD.Data.Part.FeatureProtocol`, `ISD.CAD.Data.Feature`  
**Requires HiCAD**: Yes (via sidecar)

**Parameters**:
- `part_name` (string, optional): Part name to query (defaults to active part).

**Result Payload**:
```json
{
  "features": [
    {
      "id": 1,
      "name": "BaseSheet",
      "active": true,
      "has_errors": false,
      "error_messages": null,
      "modified": false,
      "comment": "",
      "execute_condition": ""
    }
  ],
  "total_count": 1,
  "has_errors": false,
  "part_name": "Panel_001"
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.feature_tools import hicad_get_feature_tree

tree = hicad_get_feature_tree()
print(tree["result"]["total_count"])
```

**Error Cases**:
- No active part found.
- Specified part not found.
- Feature protocol disabled for the part.

---

### hicad_get_feature_details

**Category**: Data Query  
**Description**: Returns detailed information for a specific feature ID.  
**API Used**: `ISD.CAD.Data.Feature` members (`ErrorStrings`, `GetEdges`, `GetFaces`)  
**Requires HiCAD**: Yes (via sidecar)

**Parameters**:
- `feature_id` (int, required): Feature identifier from `hicad_get_feature_tree`.
- `part_name` (string, optional): Part containing the feature (defaults to active part).

**Result Payload**:
```json
{
  "feature": {
    "id": 2,
    "name": "AttachFlange",
    "active": true,
    "has_errors": true,
    "error_messages": [
      "Edge is not adjacent to cover surface"
    ],
    "modified": false,
    "comment": "Left flange",
    "execute_condition": "1==1",
    "version": "17.0.0.0",
    "last_compute_version": "17.0.0.0",
    "edge_count": 12,
    "face_count": 4
  },
  "part_name": "Panel_001"
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.feature_tools import (
    hicad_get_feature_tree,
    hicad_get_feature_details,
)

tree = hicad_get_feature_tree()
first_feature_id = tree["result"]["features"][0]["id"]
details = hicad_get_feature_details(feature_id=first_feature_id)
print(details["result"]["feature"]["name"])
```

**Error Cases**:
- `feature_id` missing or invalid.
- Feature not found in the part.
- Feature protocol disabled for the part.

---

## File Tools

### hicad_import_file

**Category**: File I/O
**Description**: Imports a file into the active HiCAD scene.
**API Used**: `ISD.CAD.IO.FileIO.Load`, `StepImportSettings`, `DXFImportSettings`, `CADfixImportSettings`
**Requires HiCAD**: Yes

**Parameters**:
- `file_path` (string, required): Full path to import file.
- `file_format` (string, required): `step`, `stp`, `dxf`, `dwg`, `iges`, `igs`.
- `options` (object, optional):
  - `configuration_file` (string): DXF/DWG import config file path.

**Result Payload**:
```json
{
  "file_path": "C:\\models\\part.step",
  "file_format": "step",
  "imported_entity_id": "12345",
  "imported_entity_type": "Node",
  "message": "Successfully imported STEP file: C:\\models\\part.step"
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.file_tools import hicad_import_file

response = hicad_import_file("C:\\models\\part.step", "step")
print(response["result"]["imported_entity_id"])
```

**Error Cases**:
- File not found or unsupported format.
- HiCAD context creation failure.

---

### hicad_export_file

**Category**: File I/O
**Description**: Exports the active document or selection to a file.
**API Used**: `ISD.CAD.IO.FileIO.Save`, `StepExportSettings`, `CADfixExportSettings`, `Scene.SelectedNodes`
**Requires HiCAD**: Yes

**Parameters**:
- `file_path` (string, required): Output file path.
- `file_format` (string, required): `step`, `stp`, `dxf`, `dwg`, `iges`, `igs`.
- `export_scope` (string, optional): `document` or `selection` (default `document`).
- `options` (object, optional):
  - `overwrite` (bool): Allow overwriting existing file (default false).

**Result Payload**:
```json
{
  "file_path": "C:\\exports\\part.step",
  "file_format": "step",
  "export_scope": "document",
  "file_size_bytes": 1024,
  "message": "Successfully exported to STEP file: C:\\exports\\part.step"
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.file_tools import hicad_export_file

response = hicad_export_file("C:\\exports\\part.step", "step", "document", {"overwrite": True})
print(response["result"]["file_size_bytes"])
```

**Error Cases**:
- Unsupported export scope or file format.
- File exists without `options.overwrite`.
- No selection when `export_scope` is `selection`.

---

## API Discoveries (Task 2.2)

**Core Contexts**:
- `ISD.CAD.Contexts.UnconstrainedContext` (active scene access and browser update).

**Creation APIs**:
- `ISD.CAD.Creators.PathSweepCreator`
- `ISD.CAD.Creators.BlockCreator`
- `ISD.CAD.Creators.CylinderCreator`
- `ISD.CAD.Creators.Paths.PolygonCreator`

**Data APIs**:
- `ISD.CAD.Data.Node`, `Node.SubParts`, `Node.Parts`
- `ISD.CAD.Data.Scene.SelectedNodes`

**File I/O APIs**:
- `ISD.CAD.IO.FileIO.Load` and `FileIO.Save`
- `ISD.CAD.IO.StepImportSettings`, `ISD.CAD.IO.StepExportSettings`
- `ISD.CAD.IO.DXFImportSettings`
- `ISD.CAD.IO.CADfixImportSettings`, `ISD.CAD.IO.CADfixExportSettings`

---

## Known Limitations

- File export will not overwrite existing files unless `options.overwrite` is true.
- Selection exports require an active scene with selected nodes.
- Import formats are limited to STEP, DXF/DWG, and IGES/IGS in current implementation.
- Explicit HCM constraint creation is not exposed in the current HiCAD API build; `hicad_apply_hcm_constraint` returns a not-supported error.
- Flange length/angle in `hicad_attach_flange` must be numeric values (formulas are not supported).

---

**END OF TOOL SPECIFICATIONS**
