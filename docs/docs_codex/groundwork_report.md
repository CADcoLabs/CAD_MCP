# HiCAD MCP Server Groundwork Report

## Phase 1: API Discovery
- **Community repo:** `RickdeM/HicadCommunity` (root namespace `RDM.HicadCommunity`) built for .NET Framework 4.8 with HiCAD/ISD DLLs (`HiCAD.Data.dll`, `HiCAD.Interface.dll`, `ISD.CAD.*`, `ISD.Core.API.dll`, `ISD.Scripting.dll`). Source: `temp_HicadCommunity/RDM.HicadCommunity.csproj`.
- **Context acquisition:** Extensions rely on `ScriptBase.BaseContext as UnconstrainedContext` (e.g., `DataExtenions.cs`, `SmartSelection.cs`), meaning code expects to run inside HiCAD’s scripting host, not via `Marshal.GetActiveObject`/COM.
- **Assemblies needed:** hiCAD install provides the referenced DLLs under `HiCAD\\exe` and `HiCAD\\exe\\API` (noted in README). No external NuGet dependencies.
- **API style:** Managed .NET API (namespaces `ISD.*`, `HiCAD.*`); no COM interop usage in the repo. Methods toggle UI/messages via `context.Configuration` (e.g., `UIActivate`, `RedrawDeactivate`), implying interaction with a live GUI session.
- **Headless signal:** No headless/bootstrap API found; helpers manipulate the active scene slots of a running HiCAD instance, suggesting GUI-required (though UI/messages/redraw can be suppressed for automation).

## Phase 2: Data Structure Analysis
- **Product structure traversal:** `Node.GetProductStructure(this Node root)` walks BOM-relevant nodes recursively and orders them (`DataExtenions.cs`).
- **Reading/writing attributes:** `AttributeSet.SetObjectValue(...)` and helpers like `GetMaterialName`, `GetStandardItem`, `GetActiveSheetMetalNode` show how custom/system attributes are accessed via `AttributeSet` (`DataExtenions.cs`, `DataExtenions.Context.cs`).
- **Context-scoped operations:** Many helpers rely on `UnconstrainedContext` and `Scene/SceneSlot` (`OpenNewSlot`, `CloseAllDrawings`), showing the navigation model for assemblies/parts.
- **Beam creation samples:** None found in the community repo; only a constant `BeamRotationForNcxExport` in `SystemAttributes.cs`. Expect beam creation to live in HiCAD’s steel/creators namespaces (`ISD.CAD.Creators`, `ISD.CAD.SteelConstruction`), which are referenced but not exercised here.
- **Beam creation (from installed API docs extracted to `docs_codex/HiCAD_API`):** Steel API surfaces `ISD.CAD.Steel` types such as `BeamParameter`, `LinearBeamParameter(Extent | Vector3D, NormVector3D)`, `BeamSweepCreator` (set `SweepLine`), `MultiPartBeamFromSketchCreator` (construct from sketch or `OrientedExtent`), `BeamInfo`, `BeamPlanes`, `BeamVectors`, and `SketchProfile` (designation/material/figure). These point to a workflow of (1) build a path or extent, (2) select a profile/material via `SketchProfile`/`StandardSelectionDialog`, (3) feed a `BeamParameter`/`LinearBeamParameter` into a creator, and (4) execute to place a `Beam` node in the active scene.
- **Top classes to reflect first (for schema/vectors):**
  1. `ISD.CAD.Contexts.UnconstrainedContext` (entry point: scenes, configuration, version, product paths).
  2. `ISD.CAD.Contexts.Scene` / `SceneSlot` (loading, activation, saving, traversal).
  3. `ISD.CAD.Data.Node` (assemblies/parts, types, references, properties, feature protocol).
  4. `ISD.CAD.Data.AttributeSet` and `RDM.HicadCommunity.SystemAttributes` (system/custom attributes, BOM flags, materials).
  5. `ISD.CAD.Creators` + `ISD.CAD.SheetMetal/PartSrv` classes (feature creation like beams, holes, sheet metal operations; not present in repo but in referenced DLLs).

## Phase 3: Output Synthesis
- **Connection method:** The exposed API is managed .NET (ISD/HiCAD assemblies). Community code runs inside HiCAD’s scripting host via `ScriptBase.BaseContext`, with no COM bootstrap examples. For an external MCP server, prefer loading the HiCAD DLLs through a .NET runtime (`pythonnet` or C# host) and binding to HiCAD’s context/application objects. COM (`comtypes`) is not evidenced as the primary integration path.
- **C# boilerplate (Hello World / version read):**
  ```csharp
  using System;
  using ISD.CAD.Contexts;
  using ISD.Scripting;

  public class Hello
  {
      public static void Run()
      {
          // Runs inside HiCAD scripting; BaseContext is supplied by HiCAD.
          var ctx = ScriptBase.BaseContext as UnconstrainedContext;
          if (ctx == null)
          {
              Console.WriteLine("No HiCAD context available.");
              return;
          }

          Console.WriteLine($"HiCAD version: {ctx.Version}");
      }
  }
  ```
  (If hosting externally, initialize HiCAD and obtain the application/context via the HiCAD API entry points in `ISD.CAD.Interface` or scripting bootstrap before invoking similar logic.)

## New findings from installed HiCAD docs
- `docs_codex/HiCAD_API` contains decompiled `HiCAD API.chm` (v30.2.2). Beam-related creation is under `ISD.CAD.Steel`: `LinearBeamParameter`, `BeamSweepCreator`, `MultiPartBeamFromSketchCreator`, `BeamParameter`, `SketchProfile`, `BeamInfo` and joint helpers (`BeamJointParameters`).
- Context/bootstrap: `ISD.CAD.Contexts.UnconstrainedContext` constructor takes `(string version, string application, Version contextVersion)`; docs note `ScriptContext` “should be created by a factory residing in the main application,” and `ISD.Scripting.ScriptBase.InitContext(ScriptContext ctx)` pushes it onto the scripting stack. This implies an external host must either (a) let HiCAD start and supply a `ScriptContext`, or (b) instantiate the context via the same factory used by HiCAD (not exposed in the community repo).
- Beam creation sketch (from API signatures): build a path/extent (`Extent`, `OrientedExtent`, or `IPathInterface`), define profile/material via `SketchProfile`/`StandardSelectionDialog.SelectMaterial`, configure a `LinearBeamParameter` (constructor overloads accept path vectors), then hand it to a creator such as `BeamSweepCreator` (`SweepLine` property) or `MultiPartBeamFromSketchCreator` for execution inside the active `UnconstrainedContext`.
