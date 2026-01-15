# HiCAD MCP Server API Reference

## Overview

This document provides a reference for all available tools in the HiCAD MCP server. Each tool is accessible through the MCP protocol and can be called by the Qwen-Agent framework.

## Available Tools

### Version Tools

#### `hicad_get_version`

Returns HiCAD version information.

**Parameters:** None

**Return Value:**
```json
{
  "success": true,
  "result": {
    "version": "string",
    "api_path": "string",
    "connected": boolean
  },
  "error": null
}
```

**Example Usage:**
```
call_tool("hicad_get_version", {})
```

#### `hicad_get_session_info`

Returns HiCAD session state and connection health.

**Parameters:** None

**Return Value:**
```json
{
  "success": true,
  "result": {
    "connected": boolean,
    "connection_state": "string",
    "health_check": boolean,
    "last_error": "string or null",
    "active_document": "string (optional)",
    "username": "string (optional)"
  },
  "error": null
}
```

**Example Usage:**
```
call_tool("hicad_get_session_info", {})
```

#### `hicad_list_assemblies`

Lists loaded HiCAD assemblies for debugging purposes.

**Parameters:** None

**Return Value:**
```json
{
  "success": true,
  "result": {
    "loaded_assemblies": [
      {
        "name": "string",
        "full_name": "string",
        "location": "string"
      }
    ],
    "total_count": integer
  },
  "error": null
}
```

**Example Usage:**
```
call_tool("hicad_list_assemblies", {})
```

### Geometry Tools

#### `hicad_create_beam`

Create a structural beam in HiCAD with specified profile and dimensions.

**Parameters:**
```json
{
  "profile": "string",
  "height": "number",
  "width": "number (optional)",
  "position": "array[number] (optional, default: [0, 0, 0])"
}
```

**Return Value:**
```json
{
  "success": true,
  "result": {
    "beam_id": "string",
    "profile": "string",
    "dimensions": {
      "height": "number",
      "width": "number"
    },
    "position": "array[number]",
    "message": "string"
  },
  "error": null
}
```

**Example Usage:**
```
call_tool("hicad_create_beam", {
  "profile": "HEB300",
  "height": 300.0,
  "width": 300.0,
  "position": [0, 0, 0]
})
```

#### `hicad_create_path`

Create a 2D path in HiCAD using SmartPath2D or similar.

**Parameters:**
```json
{
  "points": "array[array[number]]",
  "closed": "boolean (optional, default: false)"
}
```

**Return Value:**
```json
{
  "success": true,
  "result": {
    "path_id": "string",
    "point_count": "integer",
    "closed": "boolean",
    "message": "string"
  },
  "error": null
}
```

**Example Usage:**
```
call_tool("hicad_create_path", {
  "points": [[0, 0], [100, 0], [100, 100], [0, 100]],
  "closed": true
})
```

#### `hicad_create_part`

Create a basic part in HiCAD from parameters.

**Parameters:**
```json
{
  "part_type": "string",
  "parameters": "object",
  "position": "array[number] (optional, default: [0, 0, 0])"
}
```

**Return Value:**
```json
{
  "success": true,
  "result": {
    "part_id": "string",
    "part_type": "string",
    "parameters": "object",
    "position": "array[number]",
    "message": "string"
  },
  "error": null
}
```

**Example Usage:**
```
call_tool("hicad_create_part", {
  "part_type": "box",
  "parameters": {
    "width": 100.0,
    "height": 50.0,
    "depth": 75.0
  },
  "position": [0, 0, 0]
})
```

### Data Tools

#### `hicad_query_parts`

Query parts in the current HiCAD document with optional filters.

**Parameters:**
```json
{
  "filters": {
    "part_type": "string (optional)",
    "material": "string (optional)",
    "name_pattern": "string (optional)"
  }
}
```

**Return Value:**
```json
{
  "success": true,
  "result": {
    "parts": [
      {
        "id": "string",
        "name": "string",
        "type": "string",
        "material": "string",
        "volume": "number",
        "mass": "number"
      }
    ],
    "count": "integer",
    "filters_applied": "object"
  },
  "error": null
}
```

**Example Usage:**
```
call_tool("hicad_query_parts", {
  "filters": {
    "material": "steel",
    "part_type": "structural"
  }
})
```

#### `hicad_get_part_properties`

Get detailed properties for a specific part in HiCAD.

**Parameters:**
```json
{
  "part_id": "string"
}
```

**Return Value:**
```json
{
  "success": true,
  "result": {
    "part_id": "string",
    "properties": {
      "id": "string",
      "name": "string",
      "material": "string",
      "density": "number",
      "volume": "number",
      "mass": "number",
      "surface_area": "number",
      "bounding_box": {
        "min": "array[number]",
        "max": "array[number]"
      },
      "centroid": "array[number]"
    }
  },
  "error": null
}
```

**Example Usage:**
```
call_tool("hicad_get_part_properties", {
  "part_id": "part_001"
})
```

#### `hicad_traverse_assembly`

Traverse the assembly structure in HiCAD and return hierarchical information.

**Parameters:**
```json
{
  "assembly_id": "string (optional)",
  "max_depth": "integer (optional, default: 5)"
}
```

**Return Value:**
```json
{
  "success": true,
  "result": {
    "assembly_structure": {
      "id": "string",
      "name": "string",
      "type": "string",
      "children": "array[structure_nodes]"
    },
    "max_depth_used": "integer",
    "assembly_id": "string"
  },
  "error": null
}
```

**Example Usage:**
```
call_tool("hicad_traverse_assembly", {
  "assembly_id": "assy_001",
  "max_depth": 3
})
```

### File Tools

#### `hicad_import_file`

Import a file into HiCAD (STEP, DXF, DWG, etc.).

**Parameters:**
```json
{
  "file_path": "string",
  "file_format": "string",
  "options": "object (optional)"
}
```

**Return Value:**
```json
{
  "success": true,
  "result": {
    "file_path": "string",
    "file_format": "string",
    "import_result": "string",
    "message": "string"
  },
  "error": null
}
```

**Example Usage:**
```
call_tool("hicad_import_file", {
  "file_path": "C:\\models\\part.step",
  "file_format": "step"
})
```

#### `hicad_export_file`

Export current document or selected entities to a file format.

**Parameters:**
```json
{
  "file_path": "string",
  "file_format": "string",
  "export_scope": "string (optional, default: 'document')",
  "options": "object (optional)"
}
```

**Return Value:**
```json
{
  "success": true,
  "result": {
    "file_path": "string",
    "file_format": "string",
    "export_scope": "string",
    "export_result": "string",
    "message": "string"
  },
  "error": null
}
```

**Example Usage:**
```
call_tool("hicad_export_file", {
  "file_path": "C:\\exports\\output.step",
  "file_format": "step",
  "export_scope": "document"
})
```

## Error Codes

The server may return the following error codes:

- `hicad_connection_error`: Problem connecting to HiCAD
- `hicad_api_error`: Error in HiCAD API operation
- `hicad_timeout_error`: Operation timed out
- `hicad_validation_error`: Invalid parameters provided
- `hicad_not_found`: Requested resource not found
- `hicad_permission_error`: Insufficient permissions
- `hicad_internal_error`: Internal server error

## Example MCP Session

```
> list_tools()
[
  {"name": "hicad_get_version", "description": "Returns HiCAD version information"},
  {"name": "hicad_create_beam", "description": "Create a structural beam in HiCAD..."},
  ...
]

> call_tool("hicad_get_version", {})
{
  "success": true,
  "result": {
    "version": "2025.0.0",
    "api_path": "C:\\HiCAD\\exe\\API",
    "connected": true
  },
  "error": null
}

> call_tool("hicad_create_beam", {"profile": "HEB300", "height": 300.0})
{
  "success": true,
  "result": {
    "beam_id": "beam_12345",
    "profile": "HEB300",
    "dimensions": {"height": 300.0, "width": 300.0},
    "position": [0, 0, 0],
    "message": "Successfully created beam with profile HEB300"
  },
  "error": null
}
```