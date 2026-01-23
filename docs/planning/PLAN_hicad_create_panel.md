# Plan: Implement hicad_create_panel Tool

**Session**: 27 | **Date**: 2026-01-21 | **Created by**: Opus 4.5 | **Execute with**: Sonnet 4.5 + Haiku

---

## Context for Handoff

### The Problem We Solved
User couldn't create proper parametric panels via Qwen chat. Codex created panels with **missing flanges** because it used sweeps. Investigation revealed:

1. **The 320-page tutorial** (`IMPERIAL Element Installation English Training book 2024 rev 0.pdf`) describes panel creation **without sweeps**
2. **Current MCP tools** only expose: `PathSweepCreator`, `BlockCreator`, `CylinderCreator`
3. **Actual HiCAD workflow** uses: "Sheet from sketch" → "Flanges to surface" → Variable assignment
4. **Root cause**: MCP has no sheet metal operations exposed

### Key Discovery (from tutorial pages 92-99)
The correct panel creation workflow:
1. Create sketch with rectangle
2. Use **"Sheet from sketch"** to derive sheet metal part
3. Use **"Sheet Metal > Flanges to surface"** or **"Attach Flange"** to add flanges
4. Assign variables: `i_l` (length), `i_h` (height), `flange_length`
5. NO SWEEPS INVOLVED

### User Decision
- **Primary**: Single high-level `hicad_create_panel` tool (Option B)
- **Future**: Granular tools (`hicad_attach_flange`, `hicad_set_variable`) for ultra-custom panels - deferred
- **Sweeps**: User has ZERO interest - do not implement or debug sweep functionality

---

## Summary

**Problem**: Qwen cannot create proper panels because MCP tools only expose `PathSweepCreator`, `BlockCreator`, `CylinderCreator`. The actual HiCAD workflow uses "Sheet from sketch" + "Flanges to surface" (no sweeps).

**Solution**: Create `hicad_create_panel` high-level tool that encapsulates the 7-step panel creation workflow from the IMPERIAL Element Installation tutorial (pages 92-99).

**Decision**: User chose Option B (single high-level tool) with future extensibility for granular tools.

---

## Implementation Steps

### 1. Update SessionHandoff.md
Add Session 27 notes:
- User deprioritized sweeps, focusing on parametric panels
- Discovered MCP tool gap (no sheet metal operations)
- Decided: `hicad_create_panel` as primary approach
- Tutorial workflow: Sheet from sketch → Flanges to surface → Variables

### 2. Create Panel Tool Specification
Add to `docs/tool_specifications.md`:

```
### hicad_create_panel

**Category**: Creation (Sheet Metal)
**Description**: Creates a parametric sheet-metal panel with flanges.
**API Used**: Sheet from sketch, Flanges to surface, Variable assignment

**Parameters**:
- `width` (float, required): Panel width in mm (maps to i_l)
- `height` (float, required): Panel height in mm (maps to i_h)
- `thickness` (float, required): Sheet thickness in mm
- `flanges` (object, optional): Flange configuration
  - `top` (float): Top flange length (0 = none)
  - `bottom` (float): Bottom flange length
  - `left` (float): Left flange length
  - `right` (float): Right flange length
- `position` (list[float], optional): [x, y, z] placement
- `name` (string, optional): Part name for catalogue

**Result**: Panel with parametric variables (i_l, i_h, flange_length)
```

### 3. Implement Sidecar C# Handler
File: `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs`

Add `ExecuteCreatePanel` method:
1. Create sketch with rectangle (width × height)
2. Use `Sheet from sketch` (NOT PathSweepCreator)
3. Attach flanges via `Sheet Metal > Flanges to surface`
4. Assign variables: i_l, i_h, flange_length
5. Return part ID and confirmation

Key APIs to use (from tutorial):
- `SheetFromSketch` or equivalent HiCAD.SheetMetal namespace
- `FlangeToSurface` / `AttachFlange`
- Variable assignment via Feature log

### 4. Add Python Tool Wrapper
File: `hicad_mcp_server/tools/geometry_tools.py`

Add `hicad_create_panel()` function that:
- Validates parameters
- Routes to sidecar with `create_panel` command
- Returns standardized response

### 5. Update System Prompt
File: `qwen_agent_config/system_prompt.txt`

Add concrete example:
```
User: "Create a panel 1000mm × 500mm with 1" flanges on all sides"
Assistant: [calls hicad_create_panel(width=1000, height=500, thickness=3,
           flanges={"top": 25.4, "bottom": 25.4, "left": 25.4, "right": 25.4})]
```

### 6. Add Unit Tests
File: `tests/unit/test_geometry_tools_unit.py`

Test `hicad_create_panel` parameter validation and sidecar routing.

---

## Files to Modify

1. `SessionHandoff.md` - Session 27 notes
2. `docs/tool_specifications.md` - Add hicad_create_panel spec
3. `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs` - C# implementation
4. `hicad_mcp_server/tools/geometry_tools.py` - Python wrapper
5. `qwen_agent_config/system_prompt.txt` - Add panel example
6. `tests/unit/test_geometry_tools_unit.py` - Tests

---

## Verification

1. **Unit test**: `pytest tests/unit/test_geometry_tools_unit.py -v`
2. **Sidecar test**: With HiCAD open, run:
   ```bash
   python -m hicad_mcp_server.sidecar.diagnostics --tool hicad_create_panel \
     --args '{"width":1000,"height":500,"thickness":3,"flanges":{"top":25.4,"bottom":25.4}}'
   ```
3. **Chat UI test**: "Create a 1000mm × 500mm panel with 1 inch flanges"
4. **Visual verification**: Panel appears in HiCAD with flanges, variables visible in Part Variables dialog

---

## Future Extensibility (Deferred)

For ultra-custom panels, add granular tools later:
- `hicad_attach_flange` - Add flange to existing edge
- `hicad_set_variable` - Modify existing variable
- `hicad_create_variable` - Create new parametric variable
- User interaction pause mechanism for manual selection

---

## Risk: Unknown Sheet Metal API

The sidecar C# implementation depends on finding the correct HiCAD Sheet Metal APIs. If `SheetFromSketch` isn't directly accessible, may need to:
1. Research HiCAD.SheetMetal namespace in API docs
2. Check if it's exposed differently than Creators namespace
3. Fallback: Use macro recording to capture the API calls

**Mitigation**: Start with API discovery in sidecar before full implementation.

---

## Key Reference Files

**Tutorial source** (sharded for RAG):
- `rag_data/official_docs/NotebookLM_Export/Sources/IMPERIAL Element Installation English Training.html`
- Exercise 1 (pages 3-5): Basic panel with flanges
- Exercise 11 (pages 92-99): Variable installation elements with i_nr

**Current sidecar implementation**:
- `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs`
- Lines 303-330: Current (incorrect) sweep-based approach
- Deployed to: `C:\HiCAD\Script\Utilities\McpSidecarScript.dll`

**API documentation**:
- `docs/docs_codex/HiCAD_API/html/` - Search for SheetMetal, FlangeCreator, SheetFromSketch

**System prompt**:
- `qwen_agent_config/system_prompt.txt` - Needs panel creation example

---

## First Task: API Discovery (Assign to Sonnet)

Before implementing, research HiCAD Sheet Metal APIs:

```csharp
// Search for these in HiCAD API docs or via reflection:
// - HiCAD.SheetMetal namespace
// - ISD.CAD.Creators.SheetFromSketchCreator (or similar)
// - FlangeCreator, FlangeToSurface
// - Variable assignment APIs
```

Check `docs/docs_codex/HiCAD_API/html/` for relevant classes.

---

## SessionHandoff.md Update (Assign to Haiku)

Add Session 27 summary:
```markdown
## RECENT CHANGES (Session 27 - Opus 4.5)

### Strategic Discovery
- User deprioritized sweeps entirely (ZERO interest)
- Focus: Parametric panels from 320-page tutorial
- Root cause found: MCP lacks sheet metal tools
- Codex used sweeps because no "Sheet from sketch" tool existed

### Decision Made
- Create `hicad_create_panel` high-level tool (Option B)
- Encapsulates: Sheet from sketch → Flanges to surface → Variables
- Defer granular tools until needed

### Plan Created
- See: `PLAN_hicad_create_panel.md` (project root)
- Executor: Sonnet 4.5 + Haiku
- First step: API discovery for Sheet Metal namespace

### Key Insight
Tutorial (pages 92-99) creates panels WITHOUT sweeps:
1. Sheet from sketch
2. Flanges to surface
3. Variable assignment (i_l, i_h, flange_length)
```
