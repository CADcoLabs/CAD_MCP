# HiCAD API Schema Overview

## Tool Selection

**Chosen approach**: Python reflection via pythonnet.

**Rationale**:
- Direct access to .NET metadata without requiring ILSpy/dnSpy.
- Works with the existing project dependency set (pythonnet already installed).
- Enables automated XML doc ingestion from `C:\HiCAD\exe\API\*.xml`.
- Reproducible: single command regenerates all schemas.

## Extraction Methodology

1. Load each target assembly from `C:\HiCAD\exe\API` (and `C:\HiCAD\exe` for Helios).
2. Register an `AssemblyResolve` handler to pull dependencies from `exe` and `API` directories.
3. Reflect exported public types and collect:
   - Methods (public, including inherited and special-name accessors)
   - Properties (public)
   - Events
   - Constructors
   - Inheritance and interfaces
4. Parse XML documentation files when present and attach summaries/remarks/param docs.
5. Emit structured JSON per assembly to `rag_data/api_schemas/`.
6. Validate each JSON file against Draft 7 data schema.

## Schema File Structure

Each output file (one per assembly) is JSON data with this structure:

- `schema_version`: version string for the extraction format
- `generated_at`: UTC timestamp
- `assembly`: name, full name, and path
- `xml_doc_path`: XML documentation file (if present)
- `namespaces`: list of namespaces in the assembly
- `classes`: array of reflected types with:
  - class/interface/struct/enum metadata
  - methods, properties, events, constructors
  - XML doc summaries and param docs (when available)
  - `is_priority_namespace` boolean for targeted namespaces
- `statistics`: counts of types, methods, properties, events
- `type_load_errors`: any loader exceptions encountered

## Sample Schema Excerpt

```
{
  "assembly": {
    "name": "ISD.Scripting",
    "path": "C:\\HiCAD\\exe\\API\\ISD.Scripting.dll"
  },
  "classes": [
    {
      "full_name": "ISD.Scripting.ScriptBase",
      "kind": "class",
      "methods": [
        {"name": "Compile"},
        {"name": "Execute"}
      ]
    }
  ]
}
```

## Output Locations

- Schema generator: `hicad_mcp_server/schema_generator/`
- Schema data files: `rag_data/api_schemas/*.json`
- Validation schema: `hicad_mcp_server/schema_generator/api_schema_data_schema.json`

## Notes

- `ISD.PDM.API.dll` was not found in the HiCAD 2025 install tree, so `ISD.CAD.Bridge.Helios.dll` is used as the 17th target to meet the minimum schema file requirement.
- All JSON files validate against Draft 7 using `jsonschema`.
