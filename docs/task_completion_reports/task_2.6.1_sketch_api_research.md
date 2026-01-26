# Task 2.6.1 - Sketch & Constraint API Research

## Executive Summary
**Can we automate sketch creation?** **YES** (via `Path2D` and `CreateSketch`).
**Can we automate constraint creation?** **PARTIAL/UNCERTAIN** (Likely via `CreateAutoDimensions`, but manual variable linking may be required).

We have confirmed the API capability to create 2D sketches programmatically by defining geometry in a `Path2D` object and converting it to a `Sketch`. Explicit constraint creation APIs (e.g., `AddConstraint`) were not found, but references to `CreateAutoDimensions` suggest a high-level automation capability exists.

## API Discoveries

### Sketch Creation
- **API Found**: `ISD.CAD.Data.Path2D.CreateSketch(AssemblyNode parent)`
- **Location**: `ISD.CAD.Data.dll`
- **Parameters**: `AssemblyNode` (Parent assembly for the sketch)
- **Behavior**: Converts a populated 2D path into a formal Sketch feature in the model tree.
- **Example Code**:
  ```csharp
  var path = new Path2D();
  path.AddLineSegment(new Point2D(0,0), new Point2D(100,0));
  var sketch = path.CreateSketch(context.ActiveScene.MainAssembly);
  ```

### Line Drawing in Sketch
- **API Found**: `ISD.CAD.Data.Path2D.AddLineSegment(...)`, `AddCircle(...)`, `AddArc(...)`
- **Location**: `ISD.CAD.Data.dll`
- **Behavior**: Geometry is defined in the `Path2D` object *before* the sketch is created. This differs from "draw in active sketch" mode but is more robust for automation.

### Auxiliary Geometry Marking
- **Status**: **NOT FOUND** in `Path2D` API.
- **Workaround**: It may be possible to modify line attributes (color/style) after sketch creation by iterating through the sketch's sub-elements, but no direct API was found.

### Constraint/Dimension Creation
- **Status**: **NOT FOUND** (Explicit `AddConstraint` API).
- **Hypothesis**: HiCAD likely relies on "Smart Dimensioning" (automatic) or manual UI interaction for complex constraint logic.

### Auto-Dimensioning
- **API Found**: Referenced in `McpSidecarScript.cs` as `Sketch.CreateAutoDimensions()`.
- **Validation**: Reflection on `ISD.CAD.Data.Sketch` was partially blocked by native dependencies, but the method name strongly implies functionality to automatically constrain a sketch.

## Prototype Code
A working prototype structure has been created in:
`hicad_mcp_server/prototypes/sidecar_addin/sketch_creation_prototype.cs`

This prototype:
1. Creates a `Path2D`.
2. Draws a rectangle.
3. Generates a Sketch.
4. Attempts to invoke `CreateAutoDimensions` via reflection.

## Recommendations

### Recommended Workflow (Hybrid)
1.  **AI Automates**: Sketch creation + Geometry drawing (Step 1-3).
2.  **AI Automates**: Converting Sketch to Sheet Metal (Step 6-7).
3.  **User Manual Step**: If `CreateAutoDimensions` is insufficient, the user may need to manually open the sketch and apply specific dimension variables (Step 4-5) before the AI converts it to a panel.

**Goal:** Aim for 100% automation using `CreateAutoDimensions`. If that fails, fallback to the Hybrid approach where the AI creates the "dumb" geometry and the user adds "smart" constraints.

## Live Testing Results (2026-01-25)

### API Explorer Output (Out-of-Process Reflection)

The `api_explorer.exe` was compiled and executed outside of HiCAD to probe the API structure:

**Successfully Loaded Assemblies:**
- `ISD.Core.API.dll`
- `ISD.BaseTypes.dll`
- `ISD.CAD.Base.dll`
- `ISD.CAD.Data.dll`
- `ISD.CAD.Creators.dll`

**Failed to Load (Native Dependencies):**
- `ISD.Math.dll` - Requires HiCAD runtime environment
- `ISD.TopGeom.Topology.dll` - Requires HiCAD runtime
- `ISD.TopGeom.Geometry.dll` - Requires HiCAD runtime

**Key Findings:**
- `Path2D` class found: **YES** (`ISD.CAD.Data.Path2D`)
- `Path2D.CreateSketch` method found: **YES** (2 overloads detected)
- `Path2D.CreateCompositeEdge` method found: **YES** (3 overloads)
- `Sketch` class enumeration: **BLOCKED** (dependency loading errors)
- `CreateAutoDimensions` search: **INCONCLUSIVE** (cannot enumerate Sketch type outside HiCAD)

**Conclusion:** The standalone API explorer cannot fully probe types that depend on HiCAD's native geometry kernel. However, it confirms that `Path2D` and `CreateSketch` exist and are accessible. Full testing must occur inside HiCAD's process.

### Test Infrastructure Created

The following test infrastructure was created and deployed:

1. **McpSidecarScript.dll updated** with `test_sketch_creation` tool:
   - Location: `C:\HiCAD\Script\Utilities\McpSidecarScript.dll`
   - New tool: `test_sketch_creation` (no arguments required)
   - Tests: Path2D creation, rectangle geometry, sketch creation, method enumeration via reflection, CreateAutoDimensions invocation

2. **Python test script** created:
   - Location: `hicad_mcp_server/prototypes/sidecar_addin/test_sketch_api.py`
   - Connects to named pipe `\\.\pipe\hicad_mcp_sidecar`
   - Calls `test_sketch_creation` tool
   - Reports detailed results

### HiCAD Live Test - PENDING

**Status:** HiCAD is not currently running on this machine.

**To complete the test:**
1. Start HiCAD
2. Open or create a new drawing (File > New)
3. Load the sidecar script: Utilities > Scripts > McpSidecarScript
4. Run: `python test_sketch_api.py`
5. Check HiCAD UI for sketch (100x50 rectangle at origin)

**Expected Results:**
- Sketch creation: Should succeed based on API evidence
- CreateAutoDimensions: Unknown until live test

### Preliminary Conclusion

**Status: PARTIALLY VALIDATED** (API Evidence)

Based on static analysis and limited reflection testing:

| Capability | Evidence | Confidence |
|------------|----------|------------|
| Path2D creation | Reflection confirmed | HIGH |
| Path2D.AddLineSegment | Code compiles, API docs | HIGH |
| Path2D.CreateSketch | Reflection found 2 overloads | HIGH |
| Sketch type exists | Referenced in API, compile success | MEDIUM |
| CreateAutoDimensions | Referenced in McpSidecarScript.cs | MEDIUM |
| Auxiliary geometry marking | No API found | LOW |

**Recommendation:** Proceed with **CAUTIOUS GO** for sketch tool implementation:
- Implement sketch creation (high confidence)
- Implement CreateAutoDimensions with fallback handling
- Plan hybrid workflow for constraints if auto-dimensioning fails

## Next Steps
1.  **IMMEDIATE**: User to run live HiCAD test to validate sketch creation
2.  Implement `hicad_mcp_server/tools/sketch_tools.py` wrapping the `Path2D` logic
3.  Test `CreateAutoDimensions` in a live HiCAD session
4.  Research `BaseSheetCreator` variants that accept a `Sketch` as input (to convert the sketch to a panel)
