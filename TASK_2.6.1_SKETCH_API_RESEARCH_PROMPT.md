# DEEP RESEARCH TASK 2.6.1: HiCAD Sketch & Constraint API Discovery

**Priority**: 🔴 CRITICAL - Project viability depends on this research
**Time Budget**: 4-6 hours maximum
**Recommended AI**: Codex GPT-5.2 (primary), Gemini 3 Pro (secondary validation), GLM-4.7 (tertiary if needed)

---

## MISSION STATEMENT

**Discover if HiCAD's .NET API exposes methods to programmatically**:
1. Create 2D sketches on construction planes (XY, XZ, YZ)
2. Draw geometry within sketches (lines, polygons, arcs)
3. Mark sketch geometry as "auxiliary" (construction/reference lines)
4. Apply HCM (constraint) relationships between sketch entities
5. Create or auto-generate Smart Dimensioning constraints

**If any of these are possible**, document the exact API calls, parameters, and provide working C# prototype code.

**If impossible**, provide definitive evidence explaining why (missing namespaces, sealed classes, internal-only methods, etc.).

---

## CONTEXT: Why This Matters

The HiCAD AI Assistant needs to create parametric "Super Panels" (3, 4, 5+ sided sheet metal panels with variable-driven geometry). The IMPERIAL training manual workflow (pages 92-99) requires:

1. **Sketch Creation**: Start sketch on XY plane
2. **Auxiliary Axes**: Draw vertical + horizontal reference lines from origin, mark as auxiliary
3. **Polygon Drawing**: Draw N-sided closed shape (pentagon example)
4. **Smart Dimensioning**: Constrain each corner to auxiliary axes → creates `i_x0-i_x4`, `i_y0-i_y4` variables
5. **Conditional Formulas**: Set formulas like `i_x3 = i_nr>3?i_x3:i_x0` (already works via `VariableSet`)
6. **Sheet Creation**: Convert sketch to sheet metal part (research needed)
7. **Flange Attachment**: Attach flanges to edges (already works via `AttachFlange2`)

**Current Blocker**: Steps 1-4 cannot be automated because sketch/constraint APIs are unknown or unexposed.

---

## CRITICAL LEADS (Start Here!)

### Lead 1: `SmartPath.CreateSketch()` Method ⭐⭐⭐⭐⭐

**File**: `docs/research/HicadCommunity/SmartPath.cs` (lines 111-113)

```csharp
public Sketch CreateSketch(AssemblyNode aParent) => Path.CreateSketch(aParent);
public Sketch CreateSketch() => Path.CreateSketch();
```

**Analysis Required**:
- What is `Path`? (Likely `ISD.CAD.Data.Path2D` or similar)
- What does `CreateSketch()` return? (Type: `ISD.CAD.Data.Sketch`?)
- How do you populate a `Path2D` before creating a sketch?
- Can you draw lines directly in `Sketch` after creation?

**Action**:
1. Read entire `SmartPath.cs` file
2. Trace `Path.CreateSketch()` to its source API (likely in `ISD.CAD.Data.dll` or `ISD.CAD.Base.dll`)
3. Search for `Sketch` class definition in HiCAD API DLLs
4. Look for methods like `Sketch.AddLine()`, `Sketch.AddGeometry()`, `Sketch.Entities`

---

### Lead 2: `Sketch.CreateAutoDimensions()` Mentioned in Code ⭐⭐⭐⭐

**File**: `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs` (line 919)

```csharp
throw new NotSupportedException(
    "Explicit HCM constraint creation is not exposed via the HiCAD API in this build. "
    + "Apply constraints manually in HiCAD or use Sketch.CreateAutoDimensions for automatic constraints.");
```

**Analysis Required**:
- Does `Sketch.CreateAutoDimensions()` actually exist?
- If yes, what does it do? (Auto-constrain sketch fully? Create dimension variables?)
- What are its parameters? (None? Configuration object?)
- Can it create the specific `i_x0-i_x4`, `i_y0-i_y4` pattern we need?

**Action**:
1. Search for `CreateAutoDimensions` in all C# files in the project
2. Use reflection to check if `ISD.CAD.Data.Sketch` class has this method
3. If found, test it on a simple rectangular sketch
4. If not found, determine if this was a mistake or refers to a different API

---

### Lead 3: HicadCommunity `WalkingPath.cs` Sketch Reference ⭐⭐⭐

**File**: `docs/research/HicadCommunity/WalkingPath.cs` (line 35)

```csharp
public CompositeEdgeImpl Sketch
```

**Analysis Required**:
- What is `CompositeEdgeImpl`?
- Is this a sketch or just geometry within a sketch?
- How does RickdeM use this property?

**Action**:
1. Read entire `WalkingPath.cs` file
2. Search for how `Sketch` property is populated/used
3. Look for patterns of sketch creation in RickdeM's code

---

### Lead 4: Existing Panel Creation Code ⭐⭐⭐

**File**: `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs` (lines 609-760, `CreatePanel` method)

**Current Implementation**:
- Uses `BaseSheetCreator2` to create rectangular sheet directly (NO sketch involved)
- This proves we can create sheet metal parts, but via "direct" approach, not sketch-based

**Analysis Required**:
- Is there a `BaseSheetCreator` (version 1) that uses sketches?
- Search for `SheetFromSketch`, `BaseSheetFromProfile`, or similar creators
- Can we reverse-engineer how HiCAD UI creates sheets from sketches?

**Action**:
1. Search HiCAD API DLLs for `SheetFromSketch` or `CreateSheetFromSketch`
2. Check if `BaseSheetCreator2` has alternate constructor that accepts `Sketch` parameter
3. Look for namespace `ISD.CAD.SheetMetal` for sketch-based sheet creation

---

### Lead 5: Variable System Already Works ✅

**File**: `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs` (lines 812-883, `SetHcmVariable` method)

**Current Implementation**:
```csharp
var variableSet = part.GetVariables(false);
var expressionSet = part.GetVariables(true) as VariableExpressionSet;

// Creates numeric variables
var newVar = new Variable(name, value);
variableSet.Add(newVar);

// Creates formula variables
expressionSet.SetExpression(name, valueStr);
```

**This Already Works!** Variables can be created, formulas can be set.

**Missing Piece**: These variables need to be **linked to constraint dimensions** in a sketch. That's what Smart Dimensioning does in the UI.

**Analysis Required**:
- Can we create a `Constraint` object that references a variable by name?
- Is there a `Dimension` class that links geometry to variables?
- Can we create dimensions programmatically after sketch is drawn?

**Action**:
1. Search for `Constraint`, `Dimension`, `ConstraintManager` classes in API
2. Look for methods like `Sketch.AddConstraint()`, `Sketch.Dimensions.Add()`
3. Check if `Variable` objects can be passed to constraint constructors

---

## RESEARCH METHODOLOGY

### Phase 1: File-Level Search (1 hour)

**Search all C# files in**:
- `docs/research/HicadCommunity/*.cs`
- `hicad_mcp_server/prototypes/sidecar_addin/*.cs`

**Use Grep patterns** (run these searches):

```bash
# Sketch creation
Grep pattern="(CreateSketch|NewSketch|Sketch\()" path="docs/research/HicadCommunity" type="cs"

# Line drawing
Grep pattern="(AddLine|DrawLine|Line2D|CreateLine)" path="docs/research/HicadCommunity" type="cs"

# Auxiliary geometry
Grep pattern="(Auxiliary|Construction|Reference|Helper)" path="docs/research/HicadCommunity" type="cs"

# Constraints
Grep pattern="(Constraint|Dimension|SmartDimension|AutoDimension)" path="docs/research/HicadCommunity" type="cs"

# Sheet from sketch
Grep pattern="(SheetFromSketch|BaseSheet|SheetCreator)" path="docs/research/HicadCommunity" type="cs"
```

**Read key files fully**:
- `SmartPath.cs`
- `SmartSelection.cs`
- `SmartCatalog.cs`
- `DataExtenions.cs` (especially sheet metal extensions)
- `WalkingPath.cs`

---

### Phase 2: API DLL Exploration via Reflection (2 hours)

**If file searches yield leads but not full answers**, use C# reflection to inspect HiCAD API DLLs directly.

**Create a prototype**: `api_explorer.cs`

```csharp
using System;
using System.Reflection;
using System.Linq;
using ISD.CAD.Data;
using ISD.CAD.Creators;
using ISD.CAD.Base;

public class ApiExplorer
{
    public static void Main()
    {
        // Load Sketch type
        var sketchType = typeof(Sketch);

        Console.WriteLine("=== Sketch Methods ===");
        foreach (var method in sketchType.GetMethods(BindingFlags.Public | BindingFlags.Instance))
        {
            Console.WriteLine($"{method.Name}: {method}");
        }

        Console.WriteLine("\n=== Sketch Properties ===");
        foreach (var prop in sketchType.GetProperties(BindingFlags.Public | BindingFlags.Instance))
        {
            Console.WriteLine($"{prop.Name}: {prop.PropertyType}");
        }

        // Search for constraint-related types
        var assembly = Assembly.LoadFrom(@"C:\HiCAD\exe\API\ISD.CAD.Data.dll");
        var constraintTypes = assembly.GetTypes()
            .Where(t => t.Name.Contains("Constraint") || t.Name.Contains("Dimension"))
            .ToList();

        Console.WriteLine("\n=== Constraint/Dimension Types Found ===");
        foreach (var type in constraintTypes)
        {
            Console.WriteLine($"{type.FullName}");
            foreach (var method in type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static))
            {
                Console.WriteLine($"  - {method.Name}");
            }
        }
    }
}
```

**Compile and run**:
```bash
csc /reference:C:/HiCAD/exe/API/ISD.CAD.Data.dll /reference:C:/HiCAD/exe/API/ISD.CAD.Creators.dll api_explorer.cs
api_explorer.exe > api_exploration_results.txt
```

**Look for**:
- `Sketch.CreateAutoDimensions()`
- `Sketch.AddLine()`, `Sketch.AddGeometry()`, `Sketch.Entities`
- `ConstraintManager`, `DimensionManager`
- `Sketch.ApplyConstraint()`, `Sketch.AddDimension()`

---

### Phase 3: Prototype & Test (1-2 hours)

**If promising APIs found**, create working prototype in `sketch_test.cs`:

```csharp
using System;
using ISD.Scripting;
using ISD.CAD.Data;
using ISD.CAD.Contexts;
using ISD.BaseTypes;
using ISD.Math;

public class SketchTest
{
    public static void TestSketchCreation(UnconstrainedContext context)
    {
        // Test Lead 1: Create sketch via Path2D
        var path = new Path2D();
        path.AddLine(new Point2D(0, 0), new Point2D(100, 0));
        path.AddLine(new Point2D(100, 0), new Point2D(100, 100));
        path.AddLine(new Point2D(100, 100), new Point2D(0, 100));
        path.AddLine(new Point2D(0, 100), new Point2D(0, 0));

        var sketch = path.CreateSketch(context.MainAssembly);
        Console.WriteLine($"Sketch created: {sketch != null}");

        // Test Lead 2: Auto dimensions?
        if (sketch != null && HasMethod(sketch, "CreateAutoDimensions"))
        {
            try
            {
                var method = sketch.GetType().GetMethod("CreateAutoDimensions");
                method.Invoke(sketch, null);
                Console.WriteLine("AutoDimensions applied!");
            }
            catch (Exception ex)
            {
                Console.WriteLine($"AutoDimensions failed: {ex.Message}");
            }
        }

        // Test Lead 5: Add constraints manually?
        // ... search for Constraint/Dimension APIs
    }

    private static bool HasMethod(object obj, string methodName)
    {
        return obj.GetType().GetMethod(methodName) != null;
    }
}
```

**Success Criteria**:
- Sketch appears in HiCAD after running prototype
- Can draw lines in sketch programmatically
- Can mark lines as auxiliary
- Can apply constraints OR auto-dimension

---

### Phase 4: Fallback - UI Automation Research (30 mins)

**If API blocked**, research alternative automation:

**Option A: COM Automation**
- Can we use `HiCAD.Application` COM object to send UI commands?
- Search for `Application.SendKeys()`, `Application.ExecuteCommand()`

**Option B: Windows UI Automation**
- Can Python libraries (`pywinauto`, `pyautogui`) click HiCAD menus?
- Would require screen coordinates (fragile but possible)

**Document pros/cons** of each approach.

---

## DELIVERABLES (MANDATORY)

### 1. Research Report: `docs/task_completion_reports/task_2.6.1_sketch_api_research.md`

**Must Include**:

```markdown
# Task 2.6.1 - Sketch & Constraint API Research

## Executive Summary
[Can we automate sketch creation? YES/NO/PARTIAL]
[Can we automate constraint creation? YES/NO/PARTIAL]

## API Discoveries

### Sketch Creation
- **API Found**: [Class.Method or NONE]
- **Location**: [DLL, namespace]
- **Parameters**: [...]
- **Example Code**: [C# snippet]
- **Limitations**: [if any]

### Line Drawing in Sketch
- **API Found**: [...]
- [Same structure as above]

### Auxiliary Geometry Marking
- **API Found**: [...]

### Constraint/Dimension Creation
- **API Found**: [...]

### Auto-Dimensioning
- **API Found**: [CreateAutoDimensions or NONE]
- **Behavior**: [What does it do?]

## Prototype Code
[Full working C# prototype that demonstrates APIs]

## Test Results
- Compiled: YES/NO
- Runs without errors: YES/NO
- Creates sketch in HiCAD: YES/NO
- Creates constraints: YES/NO

## Recommendations
- Can we achieve full automation (steps 1-6)? YES/NO
- If NO, what's the best hybrid approach?
- Alternative workflows to consider?

## Fallback Options
[If APIs not found, document UI automation feasibility]
```

---

### 2. Working Prototype Code (if APIs found)

**File**: `hicad_mcp_server/prototypes/sidecar_addin/sketch_creation_prototype.cs`

**Requirements**:
- Must compile against HiCAD API DLLs
- Must demonstrate sketch creation on XY plane
- Must show line drawing (rectangle minimum)
- Must attempt auxiliary marking and/or constraints
- Must include error handling and validation

---

### 3. Updated MCP Tools (if successful)

**If sketch APIs found**, implement:

**File**: `hicad_mcp_server/tools/sketch_tools.py` (new file)

```python
def hicad_create_sketch(plane: str = "XY", parent_id: Optional[str] = None) -> Dict[str, Any]:
    """Create a new 2D sketch on specified construction plane."""
    ...

def hicad_draw_line(start: List[float], end: List[float],
                    sketch_id: Optional[str] = None,
                    auxiliary: bool = False) -> Dict[str, Any]:
    """Draw a line in the active or specified sketch."""
    ...

def hicad_draw_polygon(points: List[List[float]],
                       sketch_id: Optional[str] = None,
                       closed: bool = True) -> Dict[str, Any]:
    """Draw a multi-point polygon in sketch."""
    ...

def hicad_auto_dimension_sketch(sketch_id: Optional[str] = None) -> Dict[str, Any]:
    """Apply automatic dimensioning/constraints to sketch."""
    ...
```

---

## SUCCESS CRITERIA

### 🎯 IDEAL OUTCOME (100% Automation Possible)

- ✅ Can create sketch on XY plane programmatically
- ✅ Can draw lines/polygons in sketch
- ✅ Can mark geometry as auxiliary
- ✅ Can create Smart Dimensioning constraints OR auto-dimension
- ✅ Variables automatically created (i_x0-i_x4, i_y0-i_y4)
- ✅ Working C# prototype demonstrates full workflow
- ✅ Can convert sketch to sheet metal part

**Result**: Implement new MCP tools, achieve full automation

---

### ⚠️ PARTIAL OUTCOME (Hybrid Workflow)

- ✅ Can create sketch programmatically
- ✅ Can draw geometry in sketch
- ❌ **Cannot** create constraints programmatically
- ⚠️ User must manually apply Smart Dimensioning in HiCAD UI

**Result**: AI automates sketch creation (steps 1-4), user does step 5, AI handles rest

---

### ❌ BLOCKED OUTCOME (Manual Sketch Required)

- ❌ No sketch creation API found
- ❌ No line drawing API in sketch context
- ❌ RickdeM's code uses pre-existing sketches only

**Result**: Accept hybrid workflow (user creates sketch manually, AI handles variables/flanges)

---

## TIME BUDGET & DECISION POINTS

| Phase | Time | Decision Point |
|-------|------|----------------|
| **Phase 1**: File Search | 1 hour | If clear APIs found → proceed to Phase 3 prototype |
| **Phase 2**: DLL Reflection | 2 hours | If no APIs found → proceed to Phase 4 fallback research |
| **Phase 3**: Prototype | 1-2 hours | If prototype fails → document why, recommend hybrid |
| **Phase 4**: Fallback | 30 mins | Document UI automation viability |
| **Report Writing** | 30 mins | Always required |

**Maximum Total Time**: 6 hours

**STOP CONDITION**: If after 4 hours no viable APIs found, write report explaining why full automation is impossible.

---

## QUESTIONS TO ANSWER

1. **Does `Sketch.CreateAutoDimensions()` exist?** (Yes/No + evidence)
2. **Can we create a sketch via `Path2D.CreateSketch()`?** (Yes/No + example)
3. **Can we draw lines in a sketch after creation?** (Yes/No + API method)
4. **Can we mark sketch geometry as auxiliary?** (Yes/No + property/method)
5. **Can we create constraints programmatically?** (Yes/No + class/method)
6. **Can we convert sketch to sheet metal part?** (Yes/No + API)
7. **If APIs blocked, why?** (Internal-only? Deprecated? Never existed?)
8. **Is UI automation a viable fallback?** (Yes/No + estimated effort)

---

## REFERENCE FILES (Read These)

**Primary Research Sources**:
- `docs/research/HicadCommunity/SmartPath.cs` (lines 111-113) ⭐⭐⭐⭐⭐
- `docs/research/HicadCommunity/DataExtenions.cs` (sheet metal extensions)
- `docs/research/HicadCommunity/WalkingPath.cs` (line 35)
- `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs` (existing tools)

**API DLLs to Inspect**:
- `C:\HiCAD\exe\API\ISD.CAD.Data.dll` (Sketch, Part, Variable classes)
- `C:\HiCAD\exe\API\ISD.CAD.Creators.dll` (Creation APIs)
- `C:\HiCAD\exe\API\ISD.CAD.Base.dll` (Base geometry)
- `C:\HiCAD\exe\API\ISD.CAD.Modifiers.dll` (Constraint modifiers?)

**Project Context**:
- `PARAMETRIC_PANEL_IMPLEMENTATION_PLAN.md` (overall plan)
- `super-panel-abbreviated.txt` (manual workflow we're trying to automate)
- `docs/reference/tool_specifications.md` (existing tools)

---

## FINAL NOTES

**This is the most critical research task in the entire project.**

If you find working sketch/constraint APIs:
- 🎉 Project becomes fully viable
- 🚀 Full automation achievable
- ✅ User's original vision realized

If you don't find them:
- 📊 We have clear data for decision-making
- 🔄 Hybrid workflow becomes official approach
- 📝 User can decide whether to continue or pivot

**Be exhaustive. Be methodical. Document everything.**

---

**END OF RESEARCH PROMPT**
