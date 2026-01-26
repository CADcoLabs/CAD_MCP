# Session 40: Pre-Ask Mode Panel Creation - Implementation Plan

## 📋 Quick Reference for Session 41+

### The Problem
Panel creation fails with 3 critical errors:
1. ❌ "Edge is not adjacent to cover surface" - hardcoded edge indices (0,1,2,3) fail
2. ❌ "Sheet is not semi-finished product" - missing catalog material support
3. ❌ No user control - can't select material or flange placement

### The Solution
Implement Pre-Ask Mode with 3 phases:
- **Phase 1**: Geometric edge filtering (CRITICAL)
- **Phase 2**: Catalog material support (HIGH)
- **Phase 3**: Pre-Ask UI (MEDIUM)

---

## 🔧 PHASE 1: GEOMETRIC EDGE FILTERING (SESSION 41)

### File: `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs`

#### Step 1: Replace hardcoded indices (Lines 738-741)
```csharp
// OLD (BREAKS):
new { Name = "bottom", Length = bottomFlange, EdgeIndex = 0 },
new { Name = "right", Length = rightFlange, EdgeIndex = 1 },
new { Name = "top", Length = topFlange, EdgeIndex = 2 },
new { Name = "left", Length = leftFlange, EdgeIndex = 3 }

// NEW (WORKS):
new { Name = "bottom", Length = bottomFlange, Position = "bottom" },
new { Name = "right", Length = rightFlange, Position = "right" },
new { Name = "top", Length = topFlange, Position = "top" },
new { Name = "left", Length = leftFlange, Position = "left" }
```

#### Step 2: Add new method (Insert around line 950)
```csharp
private static Dictionary<string, ISD.CAD.Data.Edge> IdentifyEdgesByGeometry(
    ISD.CAD.Data.Part panel)
{
    var bbox = panel.BoundingBox;
    var edgeMap = new Dictionary<string, ISD.CAD.Data.Edge>();
    var tolerance = 0.01;

    var edges = new ArrayList();
    panel.GetEdges(edges);

    foreach (var edgeObj in edges)
    {
        var edge = edgeObj as ISD.CAD.Data.Edge;
        if (edge == null) continue;

        var startPt = edge.StartPoint;
        var endPt = edge.EndPoint;
        var midX = (startPt.X + endPt.X) / 2.0;
        var midY = (startPt.Y + endPt.Y) / 2.0;
        var midZ = (startPt.Z + endPt.Z) / 2.0;

        // Check if on cover surface (Z = minZ)
        if (Math.Abs(midZ - bbox.Min.Z) > tolerance) continue;

        // Classify by geometric position
        if (Math.Abs(midY - bbox.Min.Y) < tolerance)
            edgeMap["bottom"] = edge;
        else if (Math.Abs(midY - bbox.Max.Y) < tolerance)
            edgeMap["top"] = edge;
        else if (Math.Abs(midX - bbox.Min.X) < tolerance)
            edgeMap["left"] = edge;
        else if (Math.Abs(midX - bbox.Max.X) < tolerance)
            edgeMap["right"] = edge;
    }

    WriteLog(string.Format("IdentifyEdgesByGeometry: Found {0} edges", edgeMap.Count));
    return edgeMap;
}
```

#### Step 3: Update AttachFlangesWithFormulas (Lines 970-1040)
Replace the method body to use edge map instead of hardcoded indices:
```csharp
private static Dictionary<string, object> AttachFlangesWithFormulas(
    ISD.CAD.Data.Part panel,
    double thickness,
    IEnumerable<dynamic> flangeConfigs)
{
    var flangesApplied = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);

    // Use geometric filtering
    var edgeMap = IdentifyEdgesByGeometry(panel);

    foreach (var flangeConfig in flangeConfigs)
    {
        var length = (double)flangeConfig.Length;
        var position = (string)flangeConfig.Position;  // Use position, not EdgeIndex
        var name = (string)flangeConfig.Name;

        if (length <= 0) continue;

        ISD.CAD.Data.Edge edge;
        if (!edgeMap.TryGetValue(position, out edge))
        {
            WriteLog(string.Format("AttachFlangesWithFormulas: Could not find {0} edge", position));
            continue;
        }

        try
        {
            var bendRadius = new ISD.BaseTypes.Radius(thickness * 2.0);
            var flangeModifier = new AttachFlange2(
                edge, bendRadius, 90.0, new Extent(length), null,
                AttachFlange2.LengthParam.LengthMode.DirectExternal,
                AttachFlange2.FittingModeParam.FittingMode.ShorteningExternal);

            panel.Apply(flangeModifier);
            flangesApplied[name] = length;
            WriteLog(string.Format("AttachFlangesWithFormulas: Applied {0} flange", name));
        }
        catch (Exception ex)
        {
            WriteLog(string.Format("AttachFlangesWithFormulas: Failed for {0}: {1}", name, ex.Message));
        }
    }

    return flangesApplied;
}
```

### Testing Phase 1
```bash
1. Compile: cd hicad_mcp_server\prototypes\sidecar_addin && compile.bat
2. Deploy: copy McpSidecarScript.dll C:\HiCAD\Script\Utilities\
3. Restart HiCAD
4. Start Gradio: demo_run.cmd
5. Test: "Create a 100×50mm panel with 25mm flange on top only"
6. Verify: Flange appears on TOP edge (no "not adjacent" error)
7. Repeat with different dimensions (5+ tests)
```

**Success Criteria**: Zero "edge is not adjacent to cover surface" errors across all tests

---

## 📚 PHASE 2: CATALOG SUPPORT (SESSION 42)

### Files to Modify
1. `McpSidecarScript.cs`: Add QueryCatalog() + modify CreatePanel()
2. `geometry_tools.py`: Add hicad_query_catalog() wrapper + update hicad_create_panel()

### Key Changes
- Add command handler for "query_catalog" (line 155-170)
- Implement QueryCatalog() method using ISD.CAD.PartSrv.PartSrv
- Modify CreatePanel to accept standard_id/item_id parameters
- Use StandardItem(standard_id, item_id) instead of raw thickness

---

## 💬 PHASE 3: PRE-ASK UI (SESSION 43)

### File: `qwen_agent_config/custom_web_ui.py`

### Key Changes
- Add pre-ask detection in agent_run() (line 1128)
- Implement material selector dialog
- Implement edge selector dialog
- Store user choices and pass to CreatePanel

---

## 📖 Full Documentation

**Complete Plan**: `C:\Users\barrya\.claude\plans\lexical-mapping-toast.md`
- Architecture overview
- All 3 phases in detail
- Testing strategy
- Risk mitigation

---

## ✅ Current Status

| Phase | Status | Start | Target |
|-------|--------|-------|--------|
| Planning | ✅ COMPLETE | Session 40 | - |
| **Phase 1** | ⏳ READY | Session 41 | 1 day |
| Phase 2 | 📋 PLANNED | Session 42 | 1 day |
| Phase 3 | 📋 PLANNED | Session 43 | 1 day |

**Next Immediate Action** (Session 41):
1. Open McpSidecarScript.cs
2. Replace hardcoded EdgeIndex with Position parameter (lines 738-741)
3. Add IdentifyEdgesByGeometry() method (insert ~line 950)
4. Update AttachFlangesWithFormulas() to use edge map (lines 970-1040)
5. Compile, deploy, test
