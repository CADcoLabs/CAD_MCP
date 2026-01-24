# Parametric Panel Implementation Plan - Task 2.6

**Created**: 2026-01-24 (Session 37)
**Status**: APPROVED - Ready for implementation
**Priority**: CRITICAL - Project viability depends on success
**Assigned To**: Codex GPT-5.2 (Session 38-39)

---

## Executive Summary

**Problem**: Current `hicad_create_panel` tool CANNOT create true parametric Super Panels as required by IMPERIAL Element Installation training manual (pages 92-99).

**Solution**: Implement 3 new MCP tools to enable sketch-based parametric panel workflow with HCM variables and conditional formulas.

**User Statement**:
> "If we cannot create a good parametric panel with flanges and all of the necessary variables, there is no sense in creating anything else and we may as well retire this project."

**Outcome**: Enable Qwen AI to create 3, 4, or 5+ sided parametric panels with proper variable systems via natural language commands.

---

## Current Tool Limitations

### `hicad_create_panel` (Implemented Session 27-29)

**Location**: `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs` (lines 609-760)

**What It Does**:
- ✅ Creates rectangular base sheet via `BaseSheetCreator2`
- ✅ Attaches flanges to 4 edges via `AttachFlange2`
- ✅ Supports custom flange lengths per edge
- ✅ Bend radius = 2×thickness (proper sheet metal practice)
- ✅ Returns panel_id + dimensions + validation

**Critical Gaps**:
- ❌ **No HCM variable creation** (i_x*, i_y*, i_nr)
- ❌ **No parametric formula support** (e.g., `i_nr>3?i_x3:i_x0`)
- ❌ **No auxiliary axes creation** (coordinate reference frame)
- ❌ **No Smart Dimensioning constraints** (corner-to-axis links)
- ❌ **Only 4-sided panels** (cannot handle 3, 5+ corners)
- ❌ **No Fitting Coordinate System** definition
- ❌ **Creates sketch internally** (cannot work with pre-existing sketches)

**Verdict**: Suitable for simple rectangular panels only. INSUFFICIENT for parametric Super Panels.

---

## Required Parametric Panel Workflow

### From: `super-panel-abbreviated.txt` (IMPERIAL Training Pages 92-99)

**Phase 1: Sketch & Constraints (The Scaffold)**

1. Create sketch on XY plane
2. Draw auxiliary axes (vertical + horizontal from origin)
3. Mark axes as auxiliary geometry (dashed lines)
4. Fix axes position (never move)
5. Draw 5-sided polygon (pentagon)
6. Apply Smart Dimensioning constraints:
   - Constrain each corner to vertical axis → creates `i_x0-i_x4` variables
   - Constrain each corner to horizontal axis → creates `i_y0-i_y4` variables
7. Set anchor: `i_x0=0`, `i_y0=0` (bottom-left corner)

**Phase 2: The i_nr Variable (Conditional Logic)**

1. Create `i_nr` variable (corner count, default=5)
2. Apply conditional formulas to extra corners:
   - 4th corner: `i_nr>3?i_x3:i_x0` (snap to origin if ≤3 corners)
   - 5th corner: `i_nr>4?i_x4:i_x0` (snap to origin if ≤4 corners)
3. Result: Changing `i_nr` dynamically reshapes panel (5→4→3 corners)

**Phase 3: Creation & Fitting CS**

1. Create sheet from sketch: `Sheet Metal → Sheet from sketch`
2. Set thickness and material
3. Define Fitting Coordinate System for grid alignment

**Phase 4: Flange Attachment**

1. Attach flanges to each edge independently
2. Support parametric formulas for flange lengths (optional)

**Current Tool Cannot Execute This Workflow** → New tools required.

---

## Tools to Implement (3 Required)

### Tool 1: `hicad_set_hcm_variable` ⚡ CRITICAL (P0)

**Purpose**: Create or update HCM constraint variables programmatically.

**Parameters**:
- `name` (string, required): Variable name (e.g., "i_nr", "i_x0", "i_y3")
- `value` (string or number, required): Variable value or formula
  - Examples: `4` (number), `"i_nr>3?i_x3:i_x0"` (conditional formula)
- `comment` (string, optional): Variable description
- `part_id` (string, optional): Target part (default: active part)

**API Research Required**:
- HCM variable storage location (likely `Part.Variables` collection or sketch-level property)
- Variable creation method (constructor or factory pattern)
- Formula syntax validation (HiCAD-specific ternary operator support)
- Scope: part-level vs sketch-level variables

**Example Usage**:
```python
# Set corner count
hicad_set_hcm_variable("i_nr", 4, "Number of corners")

# Set coordinate variable
hicad_set_hcm_variable("i_x0", 0, "X coordinate of corner 0")

# Set conditional formula
hicad_set_hcm_variable("i_x3", "i_nr>3?i_x3:i_x0", "4th corner X logic")
```

**Success Criteria**:
- Variable appears in HiCAD Part Variables dialog
- Formula evaluates correctly (changing i_nr updates dependent variables)
- Variable persists after document save/reload

**Test Cases**:
1. Create numeric variable: `i_nr=4`
2. Create coordinate variable: `i_x1=1000`
3. Create formula variable: `i_nr>3?i_x3:i_x0`
4. Update existing variable value
5. Error handling: invalid formula syntax

---

### Tool 2: `hicad_apply_hcm_constraint` ⚡ CRITICAL (P0)

**Purpose**: Apply geometric constraints between sketch entities (Smart Dimensioning).

**Parameters**:
- `constraint_type` (string, required): Type of constraint
  - Options: `"distance_x"`, `"distance_y"`, `"distance_absolute"`, `"coincident"`, `"fix"`
- `entity1_id` (string, required): First entity ID (e.g., "Point_3")
- `entity2_id` (string, required): Second entity ID (e.g., "Aux_Line_Vertical")
- `value` (string or number, optional): Dimension value or variable name
  - Examples: `100` (fixed distance), `"i_x3"` (variable), `"i_nr>3?i_x3:i_x0"` (formula)
- `sketch_id` (string, optional): Target sketch (default: active sketch)

**API Research Required**:
- Sketch entity enumeration (how to find "Point_3", "Aux_Line_Vertical")
- HCM constraint engine API (`ConstraintManager`, `SmartDimensioning`, or similar)
- Constraint creation methods (constructor or factory pattern)
- Entity ID resolution (string name → object reference)
- Constraint naming (how to associate constraint with variable name)

**Example Usage**:
```python
# Constrain point 0 to vertical axis (X distance) → creates i_x0 variable
hicad_apply_hcm_constraint(
    constraint_type="distance_x",
    entity1_id="Point_0",
    entity2_id="Aux_Line_Vertical",
    value="i_x0"
)

# Constrain point 3 with conditional formula
hicad_apply_hcm_constraint(
    constraint_type="distance_x",
    entity1_id="Point_3",
    entity2_id="Aux_Line_Vertical",
    value="i_nr>3?i_x3:i_x0"
)

# Fix auxiliary line position
hicad_apply_hcm_constraint(
    constraint_type="fix",
    entity1_id="Aux_Line_Vertical",
    entity2_id=None
)
```

**Success Criteria**:
- Constraint appears in HiCAD sketch (dimension line visible)
- Variable created/linked to constraint
- Sketch turns "green" (fully constrained) when all constraints applied
- Changing variable value updates geometry in real-time

**Test Cases**:
1. Apply distance_x constraint between point and vertical axis
2. Apply distance_y constraint between point and horizontal axis
3. Apply fix constraint to auxiliary line
4. Apply constraint with formula value
5. Error handling: invalid entity ID, constraint type

---

### Tool 3: `hicad_attach_flange` 🔥 HIGH PRIORITY (P1)

**Purpose**: Attach flange to selected edge of existing part (standalone operation).

**Parameters**:
- `part_id` (string, required): Target part ID
- `edge_id` (string or int, required): Edge identifier
  - Options: Edge index (0-3 for rectangular sheet) or edge object ID
- `length` (string or number, required): Flange length in mm
  - Examples: `25.4` (fixed), `"flange_length"` (variable), `"connection_top=0?1.6:top_length"` (formula)
- `angle` (string or number, required): Bend angle in degrees
  - Examples: `90` (fixed), `"flange_angle"` (variable), `"connection_top=0?90:top_angle"` (formula)
- `bend_radius` (number, optional): Bend radius in mm (default: 2×thickness)
- `fitting_mode` (string, optional): Flange fitting mode
  - Default: `"Shorten, outer"` (maintains overall panel dimension)

**API Research Required**:
- Edge enumeration method (how to list/select edges from part)
- `AttachFlange2` formula parameter support (can length/angle accept formulas?)
- Edge ID resolution (string/int → edge object reference)
- Formula parsing and validation

**Example Usage**:
```python
# Simple flange attachment (fixed values)
hicad_attach_flange(
    part_id="987654321",
    edge_id=0,  # Bottom edge
    length=25.4,
    angle=90
)

# Flange with parametric formula
hicad_attach_flange(
    part_id="987654321",
    edge_id=2,  # Top edge
    length="connection_top=0?1.6:top_length",
    angle="connection_top=0?90:top_angle"
)
```

**Success Criteria**:
- Flange attaches to specified edge only (not all edges)
- Formula-based lengths/angles evaluate correctly
- Can attach flanges to non-panel parts (user requirement: "during other HiCAD operations")

**Test Cases**:
1. Attach flange to edge 0 (bottom) with fixed length/angle
2. Attach flange with variable length (`flange_length`)
3. Attach flange with formula (`connection_top=0?1.6:top_length`)
4. Attach flange to non-rectangular part (5-sided panel)
5. Error handling: invalid part_id, edge_id

**Note**: This extracts and enhances flange logic from current `CreatePanel` method (lines 696-728).

---

## Implementation Roadmap

### Session 37 (Current) - Phase 3 Completion

**Objectives**:
1. ✅ Deploy feature tree DLL to HiCAD
2. ✅ Live test current `hicad_create_panel` (validate bend radius fix)
3. ✅ Verify feature tree tools operational
4. ⚠️ Address coverage gap (79% → 85% target)
5. ✅ Confirm current panel tool limitations via live testing

**Deliverables**:
- Feature tree tools deployed and validated
- Infrastructure stable (RAG, MCP, sidecar)
- Gap analysis documented (this plan)

---

### Task 2.6 - Parametric Panel Core (Session 38-39)

**Assigned To**: Codex GPT-5.2

**Reason for Codex**:
- Complex API research required (HCM variable API, constraint API)
- Multi-file changes (C# sidecar + Python wrappers + tests)
- Deep logic for formula parsing and validation
- Previous success with feature tree implementation (Session 34)

**Phase 1: API Research (1-2 hours)**

**CRITICAL**: Start by searching `docs/research/HicadCommunity/` for existing API examples.

1. **HCM Variable API**:
   - **First**: Search HicadCommunity repo for variable examples:
     ```bash
     Grep pattern="Variable" path="docs/research/HicadCommunity" type="cs"
     ```
   - Load HiCAD API DLLs: `ISD.Scripting`, `ISD.CAD.Contexts`, `ISD.CAD.Data`
   - Search for variable-related classes: `VariableManager`, `Variable`, `Part.Variables`
   - Test variable creation via C# prototype
   - Document API methods and properties

2. **HCM Constraint API**:
   - **First**: Search HicadCommunity repo for constraint/Smart* examples:
     ```bash
     Grep pattern="(Constraint|Smart)" path="docs/research/HicadCommunity" type="cs"
     ```
   - Search for constraint classes: `ConstraintManager`, `SmartDimensioning`, `Constraint`
   - Identify sketch entity access methods
   - Test constraint creation via C# prototype
   - Document entity resolution logic

3. **Edge Enumeration & Flange Formulas**:
   - **First**: Search HicadCommunity for edge/flange examples
   - Review `AttachFlange2` constructor signatures
   - Test formula parameters (does it accept strings or only numbers?)
   - Document edge selection methods

**Phase 2: C# Sidecar Implementation (2-3 hours)**

**File**: `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs`

1. **Add Tool Handlers**:
   ```csharp
   if (toolName == "hicad_set_hcm_variable")
       return SetHcmVariable(args, context);
   if (toolName == "hicad_apply_hcm_constraint")
       return ApplyHcmConstraint(args, context);
   if (toolName == "hicad_attach_flange")
       return AttachFlange(args, context);
   ```

2. **Implement `SetHcmVariable` Method**:
   - Parse name, value, comment from args
   - Resolve target part (default: active part)
   - Access Part.Variables collection
   - Create or update variable
   - Return success + variable details

3. **Implement `ApplyHcmConstraint` Method**:
   - Parse constraint_type, entity IDs, value from args
   - Resolve sketch entities by ID (search sketch geometry collection)
   - Create constraint via HCM API
   - Link constraint to variable name
   - Return success + constraint details

4. **Implement `AttachFlange` Method**:
   - Extract flange logic from CreatePanel (lines 696-728)
   - Parse part_id, edge_id, length, angle from args
   - Resolve part and edge by ID
   - Support formula parsing for length/angle
   - Create AttachFlange2 modifier
   - Apply to part
   - Return success + flange details

5. **Recompile DLL**:
   ```bash
   cd hicad_mcp_server/prototypes/sidecar_addin
   compile.bat
   ```

**Phase 3: Python MCP Wrappers (1-2 hours)**

**File**: `hicad_mcp_server/tools/geometry_tools.py` (or new `parametric_tools.py`)

1. **Implement Python Functions**:
   ```python
   def hicad_set_hcm_variable(name: str, value: Union[str, float],
                               comment: Optional[str] = None) -> Dict[str, Any]:
       """Create or update HCM variable."""
       sidecar_result = _maybe_sidecar_result(
           "hicad_set_hcm_variable",
           {"name": name, "value": value, "comment": comment}
       )
       # ... error handling and response formatting

   def hicad_apply_hcm_constraint(constraint_type: str, entity1_id: str,
                                   entity2_id: Optional[str] = None,
                                   value: Optional[Union[str, float]] = None) -> Dict[str, Any]:
       """Apply HCM constraint between entities."""
       # ... implementation

   def hicad_attach_flange(part_id: str, edge_id: Union[int, str],
                           length: Union[float, str], angle: Union[float, str],
                           bend_radius: Optional[float] = None) -> Dict[str, Any]:
       """Attach flange to part edge."""
       # ... implementation
   ```

2. **Register Tools with FastMCP**:
   ```python
   def register_parametric_tools(mcp: FastMCP, connection_manager: HiCADConnectionManager):
       mcp.tool(name="hicad_set_hcm_variable",
                description="Create or update HCM constraint variable")(hicad_set_hcm_variable)
       mcp.tool(name="hicad_apply_hcm_constraint",
                description="Apply geometric constraint between sketch entities")(hicad_apply_hcm_constraint)
       mcp.tool(name="hicad_attach_flange",
                description="Attach flange to selected edge of part")(hicad_attach_flange)
   ```

**Phase 4: Testing (2-3 hours)**

**File**: `tests/unit/test_parametric_tools_unit.py` (new)

1. **Unit Tests** (≥20 tests):
   - Parameter validation (missing required, invalid types)
   - Variable creation (numeric, formula, update existing)
   - Constraint application (distance_x, distance_y, fix)
   - Flange attachment (fixed values, formulas)
   - Error handling (invalid IDs, malformed formulas)

2. **Integration Test** (live HiCAD required):
   **File**: `tests/integration/test_super_panel_workflow.py` (new)

   **Test Scenario**: Create 5-sided Super Panel via API
   ```python
   def test_create_super_panel_with_variables():
       # Step 1: Create sketch with auxiliary axes (manual in HiCAD for now)
       # Step 2: Apply constraints to corners
       for i in range(5):
           hicad_apply_hcm_constraint(
               "distance_x", f"Point_{i}", "Aux_Line_Vertical", f"i_x{i}"
           )
           hicad_apply_hcm_constraint(
               "distance_y", f"Point_{i}", "Aux_Line_Horizontal", f"i_y{i}"
           )

       # Step 3: Set anchor point
       hicad_set_hcm_variable("i_x0", 0)
       hicad_set_hcm_variable("i_y0", 0)

       # Step 4: Set corner count variable
       hicad_set_hcm_variable("i_nr", 5)

       # Step 5: Apply conditional formulas
       hicad_set_hcm_variable("i_x3", "i_nr>3?i_x3:i_x0")
       hicad_set_hcm_variable("i_x4", "i_nr>4?i_x4:i_x0")

       # Step 6: Create sheet from sketch (manual or via new tool)
       # Step 7: Attach flanges
       for edge_id in range(5):
           hicad_attach_flange(panel_id, edge_id, 25.4, 90)

       # Validation: Verify variables exist in HiCAD
       # Validation: Change i_nr=4, verify 5th corner snaps to origin
   ```

3. **Coverage Target**: ≥85% overall

**Phase 5: Documentation (1 hour)**

1. **Update Tool Specifications**:
   **File**: `docs/reference/tool_specifications.md`
   - Add 3 new tool specs with parameters, examples, error cases

2. **Update System Prompt**:
   **File**: `qwen_agent_config/system_prompt.txt`
   - Add Super Panel creation example using new tools
   - Update tool count: 14 → 17

3. **Create Super Panel Example**:
   **File**: `examples/python/super_panel_creation.py`
   - Complete workflow script from sketch to finished panel

4. **Task Completion Report**:
   **File**: `docs/task_completion_reports/task_2.6_parametric_panel_completion.md`
   - API discoveries
   - Implementation details
   - Test results
   - Known limitations

**Total Estimated Time**: 8-12 hours (1-2 sessions)

---

### Task 2.7 - Secondary Tools (Session 40+)

**Condition**: Only proceed if Task 2.6 succeeds and user confirms parametric panels work.

**Tools to Implement** (P2-P3):
1. `hicad_create_sheet_from_sketch` - Create sheet from pre-existing sketch
2. `hicad_insert_catalogue_part` - Insert standard profiles from catalog
3. `hicad_sheet_create_development` - Generate flat patterns for CNC cutting

**Assigned To**: TBD (based on complexity)

---

## Success Criteria

### Task 2.6 Success Metrics

**Technical**:
- [ ] All 3 tools operational via MCP
- [ ] HCM variables created and visible in HiCAD Part Variables dialog
- [ ] Constraints applied and sketch turns "green" (fully constrained)
- [ ] Conditional formulas evaluate correctly (changing i_nr reshapes panel)
- [ ] Flanges attachable to any edge independently
- [ ] ≥85% code coverage maintained
- [ ] All unit tests passing (≥20 new tests)
- [ ] Integration test creates valid Super Panel

**User Experience**:
- [ ] Qwen AI can create 5-sided Super Panel via natural language
- [ ] AI correctly invokes all 3 tools in proper sequence
- [ ] Panel variables editable in HiCAD after creation
- [ ] Panel adapts to i_nr changes (5→4→3 corners)
- [ ] Flanges appear correctly bent (90° default)

**Project Viability** (User's Critical Requirement):
- [ ] "Good parametric panel with flanges and all necessary variables" achieved
- [ ] User can manually fine-tune panel after AI creation
- [ ] Workflow matches IMPERIAL training manual (pages 92-99)

---

## Risk Mitigation

### Risk 1: HCM Variable API Undocumented

**Probability**: Medium
**Impact**: HIGH (blocks Tool 1 & 2)

**Mitigation**:
1. **Search `docs/research/HicadCommunity/` first** - RickdeM's proven working code
2. Use reflection to discover API methods at runtime
3. Fallback: Manual variable creation guide (user creates, AI references)
4. Contact ISD Group support if API truly inaccessible

### Risk 2: Constraint API Unstable

**Probability**: Medium
**Impact**: HIGH (blocks Tool 2)

**Mitigation**:
1. Test on simple sketch first (rectangle, 4 points)
2. Incremental constraint application (add 1, test, add next)
3. Fallback: Provide step-by-step manual guide for constraints
4. Document workaround: User applies constraints, AI sets variable values

### Risk 3: Formula Syntax Incompatibility

**Probability**: Low-Medium
**Impact**: MEDIUM (conditional logic fails)

**Mitigation**:
1. Research HiCAD formula syntax documentation
2. Test simple formulas first (`i_x1+10`, `i_nr*2`)
3. Test ternary operator: `condition?true_value:false_value`
4. Fallback: Use simpler variable references without conditionals
5. Document formula limitations if found

### Risk 4: Budget Overrun

**Probability**: Low
**Impact**: MEDIUM (incomplete implementation)

**Mitigation**:
1. Time-box API research (max 2 hours)
2. If API blocked, create manual workflow guide instead
3. Prioritize Tool 1 (variables) > Tool 2 (constraints) > Tool 3 (flange)
4. Deliver partial solution if necessary (Tool 1 + 3 without Tool 2)

---

## Deliverables Checklist

**Code**:
- [ ] `McpSidecarScript.cs` - 3 new tool methods (SetHcmVariable, ApplyHcmConstraint, AttachFlange)
- [ ] `geometry_tools.py` or `parametric_tools.py` - 3 Python MCP wrappers
- [ ] `tests/unit/test_parametric_tools_unit.py` - ≥20 unit tests
- [ ] `tests/integration/test_super_panel_workflow.py` - End-to-end integration test
- [ ] `compile.bat` - Updated if new DLL references needed

**Documentation**:
- [ ] `docs/reference/tool_specifications.md` - 3 new tool specs
- [ ] `qwen_agent_config/system_prompt.txt` - Super Panel example added
- [ ] `examples/python/super_panel_creation.py` - Reference implementation
- [ ] `docs/task_completion_reports/task_2.6_parametric_panel_completion.md` - Full report

**Validation**:
- [ ] DLL compiled and deployed to `C:\HiCAD\Script\Utilities\`
- [ ] All tests passing (pytest)
- [ ] Coverage ≥85% (pytest-cov)
- [ ] Live HiCAD test: Create Super Panel via Gradio UI
- [ ] User validation: Panel meets requirements

---

## Reference Materials

**Primary Sources**:
- `super-panel-abbreviated.txt` - Manual workflow procedure
- IMPERIAL Element Installation English Training book 2024 rev 0.PDF (pages 92-99)
- `docs/guides/super_panel_creation_guide.md` - Current documentation

**Existing Implementations**:
- `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs` - CreatePanel method (lines 609-760)
- `hicad_mcp_server/tools/geometry_tools.py` - hicad_create_panel wrapper
- `tests/unit/test_geometry_tools_unit.py` - Panel tests (lines 400+)

**API References**:
- **HicadCommunity repository**: `docs/research/HicadCommunity/` (RickdeM's proven API examples)
  - Key files: `DataExtenions.cs`, `SmartCatalog.cs`, `SmartPath.cs`, `SmartSelection.cs`
  - Use Grep/Read to search for variable/constraint patterns
- HiCAD API documentation (if available)
- `docs/research/hicad_api_discovery.md` - Previous API research

---

## User Requirements Summary

**Confirmed Needs**:
1. ✅ Parametric formulas ARE required (not optional)
2. ✅ Standalone flange tool IS needed (outside panel workflow)
3. ✅ Variables must be programmatically creatable
4. ✅ Manual variable adjustment supported after creation
5. ✅ Workflow must match IMPERIAL training manual
6. ✅ 3, 4, 5+ corner panels required (not just 4)

**Deferred Until Panels Work**:
- Catalog part insertion
- Flat pattern generation
- Mounting holes tool

**Out of Scope**:
- HELiOS PDM integration (user does not use)
- Feature tree visualization (external concern)

**Critical Success Statement**:
> "If we cannot create a good parametric panel with flanges and all of the necessary variables, there is no sense in creating anything else and we may as well retire this project."

---

## Next Steps (Session 38)

1. **Close HiCAD** (if DLL deployment needed)
2. **Deploy Feature Tree DLL** (Task 2.5.1 completion)
3. **Live Test Current Panel Tool** (validate limitations)
4. **Launch Task 2.6**:
   - Create delegation document for Codex GPT-5.2
   - Include this plan, super-panel-abbreviated.txt, API research targets
   - Set success criteria and time-box limits
5. **Codex Implementation** (Session 38-39)
6. **User Validation** (Session 40)

---

**END OF PLAN** | Status: APPROVED | Ready for Task 2.6 Launch
