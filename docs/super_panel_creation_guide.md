# Super Panel Creation – Complete Step-by-Step Guide

**Version**: 1.0
**Date**: 2026-01-21
**Purpose**: Comprehensive procedure for creating advanced parametric panels with full flange configurations, variable control, and assembly integration
**Reference**: IMPERIAL Element Installation English Training Book 2024 (Pages 92-99)
**Tool**: `hicad_create_panel` MCP tool via Qwen-Agent chat or direct sidecar invocation

---

## Table of Contents

1. [Conceptual Overview](#conceptual-overview)
2. [Prerequisites & Environment Setup](#prerequisites--environment-setup)
3. [Quick Start: Basic Super Panel](#quick-start-basic-super-panel)
4. [Step-by-Step Procedure (Manual Workflow)](#step-by-step-procedure-manual-workflow)
5. [Advanced Configurations](#advanced-configurations)
6. [Real-World Examples](#real-world-examples)
7. [Variable-Based Design](#variable-based-design)
8. [Multi-Panel Assemblies](#multi-panel-assemblies)
9. [Validation & Quality Checks](#validation--quality-checks)
10. [Troubleshooting & Recovery](#troubleshooting--recovery)
11. [Using the MCP Tool](#using-the-mcp-tool)

---

## Conceptual Overview

### What is a "Super Panel"?

A **Super Panel** is a production-ready, parametrically-driven sheet metal panel that:

- Has a **rectangular base sheet** with configurable dimensions (width × height × thickness)
- Includes **four flanges** (top, bottom, left, right) with independent lengths
- Uses **parametric variables** (`i_x*`, `i_y*`, `i_nr`, `flange_length`) for downstream editing
- Integrates into **larger assemblies** without attachment failures
- Supports **rapid variations** through parameter changes
- Follows **IMPERIAL Element Installation training** standards (pages 92-99)
- Uses **proper sheet metal operations** (NOT sweeps or extrusions)

### Key Characteristics

| Aspect | Description |
|--------|-------------|
| **Base Shape** | Rectangular sheet (width × height) |
| **Flanges** | 0–4 per panel, configurable per edge |
| **Flange Angle** | 90° (default), adjustable in advanced mode |
| **Thickness** | Uniform sheet thickness (typically 0.8–3mm) |
| **Bend Radius** | Auto-calculated per material (typically thickness/2) |
| **Corner Relief** | Rectangular or round, auto-sized |
| **Parameters** | `i_x0-i_x3`, `i_y0-i_y3` (coordinates), `i_nr` (corner count), `flange_length` |
| **Assembly** | Auto-attaches to Main Assembly |
| **Units** | Metric (mm) or Imperial (inches), conversion handled by tool |

---

## Prerequisites & Environment Setup

### Software Environment

```
HiCAD:
  ✓ Version 2025 installed
  ✓ Sidecar DLL deployed: C:\HiCAD\Script\Utilities\McpSidecarScript.dll
  ✓ Document with Main Assembly open and writable

Qwen-Agent:
  ✓ Running via: python qwen_agent_config/run_web_ui.py
  ✓ LLM endpoint reachable (http://localhost:1234/v1)
  ✓ MCP tools loaded and verified
  ✓ RAG database indexed

Python/Sidecar:
  ✓ HICAD_SIDECAR_MODE=force (or auto) in .env
  ✓ Named pipe: \\.\pipe\hicad_mcp_sidecar reachable
```

### Verification Checklist

Run these commands to confirm environment readiness:

```bash
# 1. Verify sidecar pipe connectivity
python -m hicad_mcp_server.sidecar.diagnostics --ping
# Expected: "pong" + connection details

# 2. Verify main assembly is active
python -m hicad_mcp_server.sidecar.diagnostics --tool hicad_query_parts
# Expected: count > 0 or "hasMainAssembly=True"

# 3. Check MCP tool availability
curl -s http://localhost:1234/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"qwen3-7b","messages":[{"role":"user","content":"list available tools"}]}' | jq .
# Expected: hicad_create_panel in tool list
```

---

## Quick Start: Basic Super Panel

### Scenario: Create a Standard Panel (1000mm × 500mm, 1" flanges)

#### Option A: Via Qwen Chat (Recommended)

1. Open Gradio UI: `http://localhost:7860`
2. Ensure HiCAD is open with a Main Assembly
3. Type in chat:
   ```
   Create a sheet metal panel 1000mm wide, 500mm tall, 3mm thick,
   with 1-inch flanges on all four sides
   ```
4. Qwen will invoke `hicad_create_panel` with parameters:
   ```json
   {
     "width": 1000,
     "height": 500,
     "thickness": 3,
     "flanges": {
       "top": 25.4,
       "bottom": 25.4,
       "left": 25.4,
       "right": 25.4
     },
     "position": [0, 0, 0],
     "name": "Panel_1000x500"
   }
   ```
5. HiCAD Feature Tree updates; panel appears under Main Assembly

#### Option B: Direct Sidecar Invocation (For Testing)

```bash
python -m hicad_mcp_server.sidecar.diagnostics \
  --tool hicad_create_panel \
  --args '{
    "width": 1000,
    "height": 500,
    "thickness": 3,
    "flanges": {
      "top": 25.4,
      "bottom": 25.4,
      "left": 25.4,
      "right": 25.4
    }
  }'
```

#### Option C: Python Script Invocation

```python
from hicad_mcp_server.tools.geometry_tools import hicad_create_panel

response = hicad_create_panel(
    width=1000,
    height=500,
    thickness=3,
    flanges={
        "top": 25.4,
        "bottom": 25.4,
        "left": 25.4,
        "right": 25.4
    },
    position=[0, 0, 0],
    name="StandardPanel"
)

print(f"Panel ID: {response['result']['panel_id']}")
print(f"Variables: {response['result']['variables']}")
```

#### Expected Result

```
✓ Panel created in HiCAD Feature Tree
✓ Visible in 3D viewport with flanges
✓ Variables accessible: i_l=1000, i_h=500, flange_length=25.4
✓ Attached to Main Assembly
```

---

## Step-by-Step Procedure (Manual Workflow)

### For Advanced Users Who Want to Understand Each Step

If you prefer to build a panel manually in HiCAD (without using the MCP tool), follow this procedure:

### Step 1: Prepare the Document

```
In HiCAD:
1. Open a document with a Main Assembly
2. Ensure working plane is XY (horizontal)
3. Set units to mm (metric) or confirm inch-to-mm conversion
4. Right-click Main Assembly → New Part → Sheet Metal
```

### Step 2: Create Auxiliary Axes (Reference Frame)

**CRITICAL**: This step establishes the coordinate reference for all variables.

```
In HiCAD Sketch:
1. Start New Sketch on XY plane
2. Draw two lines from origin (0,0):
   - Vertical line: (0,0) → (0,100) - becomes Y-axis reference
   - Horizontal line: (0,0) → (100,0) - becomes X-axis reference
3. Mark as auxiliary geometry:
   Menu: Sketch > Tools > Sort GE > set as Auxiliary (dashed lines)
4. Fix position:
   Menu: Sketch > HCM > Fix (apply to BOTH lines)
```

**Result**: Two fixed dashed lines that never move. All corner coordinates will be measured relative to these axes.

### Step 3: Draw Rectangle with Coordinate Variables

```
1. Draw 4-point closed polygon (rectangle):
   - Point 0: near origin
   - Point 1: to the right
   - Point 2: upper right
   - Point 3: upper left
   - Close back to Point 0

2. Apply coordinate constraints with Smart Dimensioning:
   Menu: Sketch > HCM > Smart dimensioning

   For EACH corner point:
   a. Click point, click vertical auxiliary line → creates X distance
      - Name variable: i_x0 (for point 0), i_x1, i_x2, i_x3
   b. Click point, click horizontal auxiliary line → creates Y distance
      - Name variable: i_y0 (for point 0), i_y1, i_y2, i_y3

3. Set anchor point:
   In Part Variables dialog:
   - i_x0 = 0
   - i_y0 = 0
   (This locks corner 0 to the origin)

4. Set rectangle dimensions:
   - i_x1 = 1000, i_y1 = 0     (1000mm right of origin)
   - i_x2 = 1000, i_y2 = 500   (1000mm right, 500mm up)
   - i_x3 = 0, i_y3 = 500      (500mm up from origin)

5. Create i_nr variable:
   - Add variable: i_nr = 4 (Type: Number)
   - For rectangles, i_nr stays at 4
   - This enables future polygon adaptation
```

**Result**: Rectangle with 8 coordinate variables + 1 corner count variable. All geometry is now parametrically controlled.

### Step 4: Create Sheet from Sketch

```
In Sheet Metal workbench:
1. Select the sketch from Feature Tree
2. Menu: Sheet Metal → Sheet from sketch → New Sheet Metal Part
3. Set thickness: 3mm
4. Confirm material (steel, aluminum, etc.)
5. Click Create
   → Base rectangular sheet now visible in 3D view
```

### Step 5: Attach Flanges to Each Edge

**For each of the four edges (bottom, right, top, left):**

```
Menu: Sheet Metal → Flanges to surface → Attach Flange
1. Select edge (e.g., bottom edge of the base rectangle)
2. In Attach Flange dialog:
   - Flange length: 25.4mm (1 inch)
   - Flange angle: 90°
   - Bend radius: 1.5mm (or 1.5 × thickness)
   - Corner relief: Rectangular, size = 2mm
3. Click OK
   → Flange appears bent down (or up, depending on direction)
4. Repeat for right, top, and left edges
5. After all four flanges: Model should show box-like shape
```

**Note**: Variables were already created in Step 3 during sketch phase. The coordinate variables (i_x*, i_y*) are now linked to the corner positions, and i_nr controls the corner count.

### Step 6: Verify and Validate

```
1. In 3D view:
   - Measure panel: width × height × flange depth
   - Confirm flanges are perpendicular (90°)
   - Check corners for overlaps or gaps
2. In Feature Tree:
   - Panel should be child of Main Assembly
   - All features should have checkmarks (no errors)
3. In Properties:
   - Confirm material and thickness
   - Verify variables visible in Variables dialog
4. Save document
```

### Step 7: Define Fitting Coordinate System (Manual)

**Required for Element Installation grid alignment.**

```
In HiCAD:
1. Activate the Sheet Metal Main Part
2. Menu: Drawing > Others > World CS > Define Fitting CS
3. Set:
   - Origin: Absolute (A) 0 0 0
   - X-Axis: Relative (R) 20 0 0
   - Y-Axis: Relative (R) 0 20 0
4. Click OK
```

**Note**: This is a manual step. The MCP tool does not automate Fitting CS.

### Step 8: Test Parametric Control

```
To verify variables work:
1. Right-click part → Edit variables
2. Change i_x1 from 1000 to 1200
3. Regenerate (F5)
   → Width should increase; flanges should adjust
4. Change i_y2 from 500 to 600
5. Regenerate
   → Height should increase
6. Change back to original values
7. Regenerate
   → Should return to standard dimensions
```

---

## Advanced Configurations

### Configuration 1: Asymmetric Flanges

Create a panel with different flange lengths per edge:

```bash
python -m hicad_mcp_server.sidecar.diagnostics \
  --tool hicad_create_panel \
  --args '{
    "width": 1000,
    "height": 500,
    "thickness": 2.5,
    "flanges": {
      "top": 50,
      "bottom": 50,
      "left": 25.4,
      "right": 25.4
    },
    "name": "AsymmetricPanel"
  }'
```

**Use Case**: Edge panel where top/bottom face outward, sides fold inward

---

### Configuration 2: Three-Sided Flanges

Create a panel with no top flange (open edge):

```bash
python -m hicad_mcp_server.sidecar.diagnostics \
  --tool hicad_create_panel \
  --args '{
    "width": 800,
    "height": 400,
    "thickness": 1.5,
    "flanges": {
      "top": 0,
      "bottom": 30,
      "left": 30,
      "right": 30
    },
    "name": "OpenTopPanel"
  }'
```

**Use Case**: Container or tray that opens from top

---

### Configuration 3: Deep Flanges (Box-Like)

Create a tall panel with deep flanges (forms a box):

```bash
python -m hicad_mcp_server.sidecar.diagnostics \
  --tool hicad_create_panel \
  --args '{
    "width": 600,
    "height": 400,
    "thickness": 1.2,
    "flanges": {
      "top": 100,
      "bottom": 100,
      "left": 100,
      "right": 100
    },
    "name": "BoxPanel"
  }'
```

**Use Case**: Enclosed box, cabinet, or enclosure base

---

### Configuration 4: Minimal Flanges (Lip Edge)

Create a panel with small flanges (decorative or stiffening):

```bash
python -m hicad_mcp_server.sidecar.diagnostics \
  --tool hicad_create_panel \
  --args '{
    "width": 1200,
    "height": 600,
    "thickness": 3,
    "flanges": {
      "top": 10,
      "bottom": 10,
      "left": 10,
      "right": 10
    },
    "name": "LipPanel"
  }'
```

**Use Case**: Stiffening rim on large flat panel

---

## Real-World Examples

### Example 1: IMPERIAL Standard Panel (From Tutorial)

Based on IMPERIAL Element Installation pages 92-99:

```
Requirements:
- Width: 320mm (IMPERIAL standard)
- Height: 240mm (IMPERIAL standard)
- Thickness: 2mm (standard sheet metal)
- Flanges: 50mm on all sides (typical for assembly panels)
```

**Chat Command:**
```
Create a standard IMPERIAL installation panel:
320mm wide, 240mm tall, 2mm thick, with 50mm flanges on all four sides
```

**Expected Result:**
```json
{
  "panel_id": "ABC123",
  "dimensions": {
    "width": 320.0,
    "height": 240.0,
    "thickness": 2.0
  },
  "flanges": {
    "top": 50.0,
    "bottom": 50.0,
    "left": 50.0,
    "right": 50.0
  },
  "variables": {
    "i_x0": 0.0, "i_y0": 0.0,
    "i_x1": 320.0, "i_y1": 0.0,
    "i_x2": 320.0, "i_y2": 240.0,
    "i_x3": 0.0, "i_y3": 240.0,
    "i_nr": 4,
    "flange_length": 50.0
  }
}
```

---

### Example 2: Customizable Panel with Variables

Requirements from production spec:
- Create panel for parametric update later
- Base dimensions: 1000 × 800mm
- Thickness: 3mm
- Flanges: 30mm (1.2 inches)

**Chat Command:**
```
Create a production panel template:
1000mm × 800mm, 3mm thick, with 30mm parametric flanges
I need to be able to change dimensions later via variables
```

**Expected Result:**
```json
{
  "variables": {
    "i_x0": 0.0, "i_y0": 0.0,
    "i_x1": 1000.0, "i_y1": 0.0,
    "i_x2": 1000.0, "i_y2": 800.0,
    "i_x3": 0.0, "i_y3": 800.0,
    "i_nr": 4,
    "flange_length": 30.0
  },
  "message": "Panel ready for parametric updates"
}
```

**Later, to modify:**
```
Right-click panel in HiCAD → Edit variables
Change i_x1 and i_x2 to 1200mm (increases width)
Change i_y2 and i_y3 to 900mm (increases height)
Regenerate → All dimensions and flanges update automatically
```

---

### Example 3: Enclosure Box Assembly (3 Panels)

Requirements:
- Create three panels: Bottom, Front, Back
- All 1000mm wide, different heights
- All have flanges for assembly

**Chat Command:**
```
I need to create three sheet metal panels for an enclosure:
1. Bottom panel: 1000mm × 800mm, 2mm thick, 30mm flanges
2. Front panel: 1000mm × 600mm, 2mm thick, 30mm flanges
3. Back panel: 1000mm × 600mm, 2mm thick, 30mm flanges
Create all three with matching variable structure
```

**Expected Result:**
Three panels created under Main Assembly, each with:
```
Variables:
  i_x1 = i_x2 = 1000mm (width)
  i_y2 = i_y3 = 600mm or 800mm (height varies by panel)
  i_nr = 4 (rectangle)
  flange_length = 30mm
```

---

## Variable-Based Design

### What Are Parametric Variables?

Parametric variables (`i_x*`, `i_y*`, `i_nr`, `flange_length`) are **named parameters** linked to panel corner coordinates. Changing a variable automatically recalculates the entire geometry.

### Editing Variables

#### Method 1: Via HiCAD UI

```
1. In Feature Tree, right-click panel part
2. Select Properties → Variables
3. Edit i_x*, i_y*, flange_length values
4. Click OK
5. Press F5 (Regenerate)
   → Panel updates instantly
```

#### Method 2: Via Qwen Chat (Future Enhancement)

```
Chat: "Update the panel width to 1200mm"
Qwen invokes hicad_set_variable(panel_id, "i_x1", 1200) and hicad_set_variable(panel_id, "i_x2", 1200)
Result: Panel width updates (right-side corners move)
```

### Variable Design Patterns

#### Pattern 1: Coordinate-Based Dimensions

```
Corner coordinates:
  i_x0 = 0,    i_y0 = 0    (origin)
  i_x1 = 1000, i_y1 = 0    (right edge)
  i_x2 = 1000, i_y2 = 500  (upper right)
  i_x3 = 0,    i_y3 = 500  (upper left)
flange_length = 25.4 (flanges)

Calculated dimensions:
  Width = i_x1 - i_x0 = 1000mm
  Height = i_y2 - i_y0 = 500mm
Total outer width = Width + 2×flange_length = 1000 + 50.8 = 1050.8mm
Total outer height = Height + 2×flange_length = 500 + 50.8 = 550.8mm
```

#### Pattern 2: Proportional Scaling

```
Base width driver: i_x1 = 1000
Other coordinates derived:
  i_x2 = i_x1         (right edge matches)
  i_y2 = 0.5×i_x1     (height = 50% of width)
  i_y3 = i_y2         (top edge matches)
flange_length = 0.1×i_x1 (flanges scale with size)

Effect: All dimensions scale proportionally when i_x1 changes
```

#### Pattern 3: Material-Based Thickness

```
thickness = 2.0mm (standard)
flange_length = 3×thickness = 6mm (flange scales with sheet thickness)

Effect: Thicker material automatically gets proportionally larger flanges
```

---

## Multi-Panel Assemblies

### Assembly Strategy: Bottom-Up

Create individual panels, then assemble them into a larger structure.

### Step 1: Create Individual Panels

```bash
# Panel 1: Bottom (1000 × 800)
python -m hicad_mcp_server.sidecar.diagnostics \
  --tool hicad_create_panel \
  --args '{
    "width": 1000,
    "height": 800,
    "thickness": 2,
    "flanges": {"top": 0, "bottom": 30, "left": 30, "right": 30},
    "position": [0, 0, 0],
    "name": "Bottom"
  }'

# Panel 2: Front (1000 × 600)
python -m hicad_mcp_server.sidecar.diagnostics \
  --tool hicad_create_panel \
  --args '{
    "width": 1000,
    "height": 600,
    "thickness": 2,
    "flanges": {"top": 30, "bottom": 0, "left": 30, "right": 30},
    "position": [0, 0, 30],
    "name": "Front"
  }'

# Panel 3: Back (1000 × 600)
python -m hicad_mcp_server.sidecar.diagnostics \
  --tool hicad_create_panel \
  --args '{
    "width": 1000,
    "height": 600,
    "thickness": 2,
    "flanges": {"top": 30, "bottom": 0, "left": 30, "right": 30},
    "position": [0, 0, 830],
    "name": "Back"
  }'
```

### Step 2: Verify Assembly Structure

```bash
python -m hicad_mcp_server.sidecar.diagnostics \
  --tool hicad_query_parts
```

**Expected Output:**
```json
{
  "parts": [
    {"id": "root", "name": "MainAssembly", "type": "Assembly"},
    {"id": "p1", "name": "Bottom", "type": "Part"},
    {"id": "p2", "name": "Front", "type": "Part"},
    {"id": "p3", "name": "Back", "type": "Part"}
  ],
  "count": 4
}
```

### Step 3: Manual Assembly Welding (In HiCAD)

```
In HiCAD:
1. Switch to Assembly workbench
2. Select Bottom panel flange edge
3. Menu: Assembly → Attach → Weld
4. Select Front panel bottom edge
5. Confirm weld constraint
   → Front panel now locked to Bottom
6. Repeat for Back panel
7. Regenerate (F5)
   → Enclosure box now formed
```

---

## Validation & Quality Checks

### Automated Checks (Via Sidecar)

```bash
# 1. Check panel exists in assembly
python -m hicad_mcp_server.sidecar.diagnostics \
  --tool hicad_traverse_assembly

# Expected: Panel appears in tree under Main Assembly

# 2. Verify panel dimensions
python -m hicad_mcp_server.sidecar.diagnostics \
  --tool hicad_get_part_properties \
  --args '{"part_id": "<panel_id>"}'

# Expected: dimensions match creation parameters

# 3. Check for Feature Tree errors
# In HiCAD Feature Tree, all panel features should have checkmarks (✓)
# No red X marks or warnings
```

### Manual Checks (In HiCAD)

| Check | Action | Expected |
|-------|--------|----------|
| **Visual** | 3D view shows panel with flanges | Box-like shape with four flanges |
| **Dimensions** | Measure width, height, flange length | Match creation parameters ±0.1mm |
| **Perpendicularity** | Flanges should be 90° to base | No tilt or angle |
| **Assembly** | Right-click panel → Properties | Shows as child of Main Assembly |
| **Variables** | Right-click part → Edit variables | `i_x*`, `i_y*`, `i_nr`, `flange_length` visible |
| **Regeneration** | Press F5 | No errors, model updates smoothly |
| **Corner Gaps** | Visual inspection | Flanges meet at corners, no gaps |

### Quality Metrics

| Metric | Target | Check Command |
|--------|--------|----------------|
| **Tool success rate** | ≥95% | Run 10 panel creations, count successes |
| **Assembly attachment** | 100% | Run `hicad_query_parts`, verify panel is child |
| **Parametric response** | <1s | Change variable, measure regeneration time |
| **Feature Tree errors** | 0 | Inspect Feature Tree visually |

---

## Troubleshooting & Recovery

### Issue 1: Panel Not Appearing in 3D View

**Symptom**: Tool returns success, but HiCAD 3D view is empty.

**Diagnosis**:
```bash
python -m hicad_mcp_server.sidecar.diagnostics \
  --tool hicad_query_parts
# Check if panel_id is in results
```

**Solutions** (in priority order):
1. **Regenerate model** (HiCAD): Press F5
2. **Check Main Assembly**: Ensure document has a Main Assembly
3. **Verify sidecar connectivity**:
   ```bash
   python -m hicad_mcp_server.sidecar.diagnostics --ping
   ```
4. **Check HiCAD log** (Windows):
   ```
   Event Viewer → Windows Logs → Application
   Look for HiCAD errors
   ```
5. **Restart HiCAD** and retry

**Prevention**: Always run `hicad_query_parts` immediately after panel creation to verify attachment.

---

### Issue 2: Flanges Not Visible or Missing

**Symptom**: Panel created but flanges are not showing in 3D view or are too small.

**Diagnosis**:
```
In HiCAD Feature Tree:
- Expand panel part
- Should see: BaseSheet, Flange_Top, Flange_Bottom, Flange_Left, Flange_Right
- If any are missing or marked with red X, there's an error
```

**Solutions**:
1. **Check flange parameters**: Flange length should be >0 and <width/height
   ```
   Valid: flange_length = 25.4 for a 1000mm panel
   Invalid: flange_length = 5000 (exceeds panel width)
   ```
2. **Verify thickness**: Thickness should be positive and realistic
   ```
   Valid: 0.8mm to 5mm
   Invalid: 0.1mm (too thin), 100mm (too thick)
   ```
3. **Check for Feature Tree errors**: Hover over features to see error messages
4. **Manually edit flange dimensions**:
   ```
   Right-click Flange_Top → Edit feature
   Change length value, ensure it's positive
   Click OK, regenerate
   ```

---

### Issue 3: Assembly Attachment Failed

**Symptom**: Panel created but not under Main Assembly; appears as orphan.

**Diagnosis**:
```bash
python -m hicad_mcp_server.sidecar.diagnostics \
  --tool hicad_traverse_assembly

# Panel should appear as child of MainAssembly
# If it's missing or at root level, attachment failed
```

**Solutions** (in priority order):
1. **Manual attachment**:
   ```
   In Feature Tree:
   - Right-click orphan panel
   - Select "Attach to Main Assembly"
   - Confirm dialog
   ```
2. **Check Main Assembly existence**:
   ```bash
   python -m hicad_mcp_server.sidecar.diagnostics --tool hicad_query_parts
   # Should show at least one assembly node
   ```
3. **Recreate panel** after ensuring Main Assembly is active:
   ```
   In HiCAD:
   - Click on Main Assembly in Feature Tree
   - Then run panel creation tool
   ```
4. **Check sidecar logs**:
   ```bash
   cat hicad_mcp_server/sidecar/latest.log | grep -i attach
   # Look for error messages
   ```

---

### Issue 4: Variables Not Updating Geometry

**Symptom**: Change variable value, regenerate, but geometry doesn't change.

**Diagnosis**:
```
In HiCAD:
1. Right-click panel → Edit variables
2. Note current value of i_x1
3. Change i_x1 to a clearly different value (e.g., 1000 → 1200)
4. Change i_x2 to match (e.g., 1200)
5. Click OK
6. Press F5 (Regenerate)
7. Measure panel width in 3D view
```

**Solutions**:
1. **Check variable linkage**:
   ```
   Right-click panel → Edit features → Select Sketch
   Check if corner coordinates are linked to i_x*/i_y* variables
   Each corner point should have constraints to auxiliary axes
   If not linked, re-apply Smart Dimensioning constraints
   Regenerate
   ```
2. **Check flange dimensions**:
   ```
   Each flange should have length dimension linked to flange_length variable
   If not, manually link as above
   ```
3. **Verify variable scope**:
   ```
   Variables should be Part-level (not Feature-level)
   Right-click panel → Properties → Variables
   Confirm variables exist at part level
   ```
4. **Rebuild references**:
   ```
   Right-click panel part → Rebuild
   This recalculates all feature dependencies
   ```

---

### Issue 5: Sidecar Communication Timeout

**Symptom**: Tool call hangs or returns timeout error.

**Diagnosis**:
```bash
# Check sidecar responsiveness
python -m hicad_mcp_server.sidecar.diagnostics --ping
# Should return "pong" within 2 seconds
```

**Solutions**:
1. **Ensure HiCAD is running**: Sidecar DLL requires HiCAD UI thread
2. **Check pipe status**:
   ```
   Windows: net pipe
   Look for \\.\pipe\hicad_mcp_sidecar
   ```
3. **Restart sidecar**:
   ```
   In HiCAD: Close document, close HiCAD
   Restart HiCAD, open document
   Retry panel creation
   ```
4. **Check for pipe contention**:
   ```
   Multiple HiCAD instances can cause "All pipe instances busy"
   Close other HiCAD windows
   Retry
   ```
5. **Increase timeout** (temporary):
   ```python
   # In hicad_mcp_server/sidecar/client.py:
   TIMEOUT = 30000  # 30 seconds (was 10000)
   # Recompile, retry
   ```

---

## Using the MCP Tool

### Tool Specification

```
Name: hicad_create_panel
Type: Geometry Creation (Sheet Metal)
Category: Creation
```

**Important Note on Variable System**: The MCP tool accepts `width` and `height` parameters for simplicity, but internally creates the IMPERIAL coordinate-based variable system (`i_x0-i_x3`, `i_y0-i_y3`, `i_nr=4`). This abstraction makes the tool easier to use while ensuring panels are compatible with Element Installation workflows.

### Parameters

| Parameter | Type | Required | Description | Example |
|-----------|------|----------|-------------|---------|
| `width` | float | Yes | Panel width in mm | 1000 |
| `height` | float | Yes | Panel height in mm | 500 |
| `thickness` | float | Yes | Sheet thickness in mm | 3.0 |
| `flanges` | object | No | Flange config per edge | `{"top": 25.4, ...}` |
| `position` | list[float] | No | [x, y, z] placement | [0, 0, 0] |
| `name` | string | No | Part name for catalogue | "StandardPanel" |

### Return Values

```json
{
  "success": true,
  "result": {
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
    "variables": {
      "i_x0": 0.0, "i_y0": 0.0,
      "i_x1": 1000.0, "i_y1": 0.0,
      "i_x2": 1000.0, "i_y2": 500.0,
      "i_x3": 0.0, "i_y3": 500.0,
      "i_nr": 4,
      "flange_length": 25.4
    },
    "message": "Successfully created sheet metal panel with flanges"
  },
  "error": null
}
```

### Error Handling

| Error Code | Meaning | Recovery |
|-----------|---------|----------|
| `invalid_dimensions` | Width/height/thickness not positive | Check parameters are > 0 |
| `invalid_flange_length` | Flange > 50% of dimension | Reduce flange length |
| `sheet_metal_api_init_failed` | HiCAD sheet metal not initialized | Ensure HiCAD is running |
| `edge_selection_failed` | Cannot select panel edges for flanges | Check base sheet creation |
| `attachment_failed` | Panel not attached to assembly | Manually attach in HiCAD |
| `sidecar_timeout` | Pipe communication timeout | Restart sidecar/HiCAD |

---

## Appendix: Conversion Tables

### Imperial to Metric (Common Panel Sizes)

| Imperial | Metric (mm) |
|----------|------------|
| 0.5" | 12.7 |
| 1" | 25.4 |
| 1.5" | 38.1 |
| 2" | 50.8 |
| 3" | 76.2 |
| 4" | 101.6 |
| 6" | 152.4 |
| 8" | 203.2 |
| 10" | 254.0 |
| 12" | 304.8 |

### Sheet Metal Thickness Standards (Gauge)

| Gauge (US) | Steel (mm) | Aluminum (mm) |
|-----------|-----------|--------------|
| 20 | 0.8 | 0.8 |
| 18 | 1.2 | 1.0 |
| 16 | 1.5 | 1.3 |
| 14 | 2.0 | 1.6 |
| 12 | 2.7 | 2.1 |
| 10 | 3.4 | 2.6 |

### Recommended Bend Radius (for thickness T)

| Thickness | Bend Radius | Formula |
|-----------|------------|---------|
| 0.8mm | 1.2mm | 1.5T |
| 1.2mm | 1.8mm | 1.5T |
| 1.5mm | 2.3mm | 1.5T |
| 2.0mm | 3.0mm | 1.5T |
| 3.0mm | 4.5mm | 1.5T |

---

## Summary & Next Steps

### You Now Know How To:

✓ Create a basic super panel with 4 flanges
✓ Customize flange lengths per edge
✓ Use parametric variables for downstream editing
✓ Build multi-panel assemblies
✓ Validate panel quality
✓ Troubleshoot common issues

### Next Session Actions:

1. **Test with real panel creation**: Use Qwen chat to create a standard panel
2. **Verify variables work**: Edit `i_l` in HiCAD, confirm geometry updates
3. **Build multi-panel assembly**: Create 3-panel enclosure following Example 3
4. **Export panel**: Use `hicad_export_file` to save as STEP for downstream use
5. **Iterate on design**: Change dimensions, test regeneration performance

---

**End of Super Panel Creation Guide**
*For questions or updates, see `project_genesis.md` or contact the development team.*
