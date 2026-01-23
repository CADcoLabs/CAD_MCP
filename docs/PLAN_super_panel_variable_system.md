# Plan: Merge Panel Documentation with Proper Variable System

**Date**: 2026-01-21
**Status**: Ready for Execution
**Scope**: Documentation update + variable system alignment
**Executor**: Sonnet 4.5

---

## Objective

Update the panel creation guide to use the correct IMPERIAL variable system (`i_x`, `i_y`, `i_nr`) established during the sketch phase, enabling grid adaptation for Element Installation.

---

## Critical Rule (From User)

> "We must add system variables (i_x, i_y, i_nr) during the initial sketch phase. If these are missed, the panel cannot adapt to the grid for Element Installation."

This means:
- **Variables MUST be coordinate-based** (`i_x0`, `i_y0`, `i_x1`, `i_y1`, etc.)
- **Variables MUST be created during sketch phase** (not after sheet creation)
- **i_nr variable** enables corner count control (even for 4-sided panels, set i_nr=4)
- The current `i_l`, `i_h` approach in Haiku's guide is **incorrect** for IMPERIAL workflows

---

## User Decisions

| Question | Answer |
|----------|--------|
| Fitting CS automation | Manual steps (document procedure only) |
| Variable naming | **Must use i_x, i_y, i_nr** (IMPERIAL standard) |
| Catalog integration | Ignore for now; focus on panel + variables only |

---

## What Changes

### 1. Variable System Overhaul

**BEFORE** (Haiku's guide - incorrect):
```
Variables created AFTER sheet:
  i_l = 1000 (width)
  i_h = 500 (height)
  flange_length = 25.4
```

**AFTER** (IMPERIAL standard - correct):
```
Variables created DURING sketch phase:
  i_nr = 4 (corner count - set to 4 for rectangle)
  i_x0 = 0      i_y0 = 0      (corner 0 - origin)
  i_x1 = 1000   i_y1 = 0      (corner 1)
  i_x2 = 1000   i_y2 = 500    (corner 2)
  i_x3 = 0      i_y3 = 500    (corner 3)
```

### 2. Sketch Phase Must Include

From the human document:
1. **Create auxiliary axes** (fixed reference lines at origin)
2. **Draw polygon** (4 corners for rectangle)
3. **Apply coordinate constraints** linking each corner to auxiliary axes
4. **Name variables** during constraint creation (i_x0, i_y0, etc.)
5. **Set origin anchor** (i_x0=0, i_y0=0)

### 3. Documentation Sections to Rewrite

**File**: `docs/super_panel_creation_guide.md`

| Section | Change |
|---------|--------|
| "Conceptual Overview" | Update variable list from i_l/i_h to i_x*/i_y*/i_nr |
| "Step 2: Define Sketch" | Complete rewrite - add auxiliary axes, coordinate constraints |
| "Step 5: Define Parametric Variables" | Move to sketch phase; use i_x*/i_y* naming |
| "Variable-Based Design" | Update all examples to use coordinate variables |
| "MCP Tool" section | Document that tool parameters map to i_x*/i_y* internally |
| "Quick Start" examples | Update JSON to show coordinate-based approach |

### 4. New Section: Auxiliary Axes System

Insert after "Step 1: Prepare Document":

```markdown
### Step 2: Create Auxiliary Axes (Reference Frame)

CRITICAL: This step establishes the coordinate reference for all variables.

In HiCAD Sketch:
1. Start New Sketch on XY plane
2. Draw two lines from origin (0,0):
   - Vertical line: (0,0) → (0,100) - becomes Y-axis reference
   - Horizontal line: (0,0) → (100,0) - becomes X-axis reference
3. Mark as auxiliary geometry:
   Menu: Sketch > Tools > Sort GE > set as Auxiliary (dashed lines)
4. Fix position:
   Menu: Sketch > HCM > Fix (apply to BOTH lines)

Result: Two fixed dashed lines that never move. All corner coordinates
will be measured relative to these axes.
```

### 5. New Section: Coordinate Constraints with Variables

Insert after auxiliary axes:

```markdown
### Step 3: Draw Rectangle with Coordinate Variables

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

Result: Rectangle with 8 coordinate variables + 1 corner count variable.
All geometry is now parametrically controlled.
```

### 6. Fitting CS Section (Manual Documentation Only)

Insert after sheet creation:

```markdown
### Step 7: Define Fitting Coordinate System (Manual)

Required for Element Installation grid alignment.

In HiCAD:
1. Activate the Sheet Metal Main Part
2. Menu: Drawing > Others > World CS > Define Fitting CS
3. Set:
   - Origin: Absolute (A) 0 0 0
   - X-Axis: Relative (R) 20 0 0
   - Y-Axis: Relative (R) 0 20 0
4. Click OK

Note: This is a manual step. The MCP tool does not automate Fitting CS.
```

---

## Files to Modify

1. **`docs/super_panel_creation_guide.md`** - Major rewrite of variable system
2. **`qwen_agent_config/system_prompt.txt`** - Update examples to use i_x*/i_y*
3. **`SessionHandoff.md`** - Document Session 28 decisions

---

## Out of Scope (Deferred)

1. ~~Catalog integration~~ - User said ignore for now
2. ~~Sidecar automation of Fitting CS~~ - Manual steps only
3. ~~Polygon morphing implementation~~ - Document concept only; tool stays 4-sided

---

## MCP Tool Consideration

The current `hicad_create_panel` tool uses `width`/`height` parameters. Two options:

**Option A (Recommended)**: Keep tool API as-is (`width`, `height`), but document that internally it creates i_x*/i_y* variables. The tool abstracts the complexity.

**Option B**: Change tool API to accept `corners` array. More flexible but breaking change.

Recommend Option A for v1.0 - the guide will explain the underlying variable system for users who need manual control.

---

## Verification

1. **Read updated guide** - Confirm auxiliary axes + coordinate variable system is clear
2. **Manual test in HiCAD**:
   - Follow the new Step 2-3 procedure manually
   - Verify variables appear in Part Variables dialog
   - Change i_x1 from 1000 to 1200, regenerate, confirm width changes
3. **Confirm grid readiness**: Panel with i_x*/i_y* variables should be compatible with Element Installation workflows

---

## Summary

The key change is moving from "variables after creation" to "variables during sketch phase" using the IMPERIAL coordinate system (i_x, i_y, i_nr). This is a documentation rewrite, not a tool change—the MCP tool can continue using width/height parameters while the guide explains the underlying system for advanced users.

---

## Reference Documents

- **Source (Human/NotebookLM)**: `docs/super_panel_creation_human.txt`
- **Current Guide (Haiku)**: `docs/super_panel_creation_guide.md`
- **Differences Analysis**: `DIFFERENCES_PANEL_DOCUMENTATION.md`
