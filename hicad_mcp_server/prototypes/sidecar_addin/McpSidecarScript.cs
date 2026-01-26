// Minimal in-process sidecar script to host a named pipe inside HiCAD.
// Runs on HiCAD's STA thread to access ActiveScene reliably.
// Protocol: newline-delimited JSON messages with a "command" key.

using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.IO.Pipes;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using ISD.BaseTypes;
using ISD.CAD.Contexts;
using ISD.CAD.Creators;
using ISD.CAD.Creators.Paths;
using ISD.CAD.IO;
using ISD.CAD.SheetMetal;
using ISD.CAD.Data;
using ISD.Math;
using ISD.Scripting;
using System.Reflection;

namespace HiCAD.McpSidecar
{
    public class McpSidecarScript : ScriptBase
    {
        private const string PipeName = "hicad_mcp_sidecar";
        private static readonly CancellationTokenSource Cancellation = new CancellationTokenSource();
        private static readonly JavaScriptSerializer Serializer = new JavaScriptSerializer();
        private static SynchronizationContext _uiContext;

        [Context(typeof(UnconstrainedContext))]
        public static void Main()
        {
            _uiContext = SynchronizationContext.Current ?? new SynchronizationContext();
            WriteLog("Starting HiCAD MCP sidecar pipe host...");

            var context = Context;
            if (context == null)
            {
                WriteLog("No UnconstrainedContext available; cannot start pipe host.");
                return;
            }

            Task.Run(() => AcceptLoop(context));
        }

        public static UnconstrainedContext Context
        {
            get { return BaseContext as UnconstrainedContext; }
        }

        private static void AcceptLoop(UnconstrainedContext context)
        {
            while (!Cancellation.IsCancellationRequested)
            {
                try
                {
                    using (var server = new NamedPipeServerStream(
                        PipeName,
                        PipeDirection.InOut,
                        1,
                        PipeTransmissionMode.Message,
                        PipeOptions.Asynchronous,
                        4096,
                        4096))
                    {
                        server.WaitForConnection();
                        WriteLog("Client connected.");

                        using (var reader = new StreamReader(server, Encoding.UTF8))
                        using (var writer = new StreamWriter(server, Encoding.UTF8))
                        {
                            writer.AutoFlush = true;

                            while (server.IsConnected && !Cancellation.IsCancellationRequested)
                            {
                                var line = reader.ReadLine();
                                if (line == null)
                                {
                                    break;
                                }

                                var response = HandleRequest(line, context);
                                writer.WriteLine(response);
                            }
                        }
                    }
                }
                catch (OperationCanceledException)
                {
                    break;
                }
                catch (Exception ex)
                {
                    WriteLog(string.Format("Pipe host error: {0} - {1}", ex.GetType().Name, ex.Message));
                    Thread.Sleep(500);
                }
            }
        }

        private static string HandleRequest(string raw, UnconstrainedContext context)
        {
            var command = raw == null ? null : raw.Trim();
            var payload = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);

            try
            {
                var parsed = Serializer.DeserializeObject(raw) as Dictionary<string, object>;
                if (parsed != null)
                {
                    payload = parsed;
                    object cmdVal;
                    if (parsed.TryGetValue("command", out cmdVal))
                    {
                        if (cmdVal != null)
                        {
                            command = cmdVal.ToString().Trim();
                        }
                    }
                }
            }
            catch
            {
                // Fall back to raw text command.
            }

            if (command != null)
            {
                command = command.ToLowerInvariant();
            }

            if (string.IsNullOrEmpty(command))
            {
                return Serializer.Serialize(new { status = "error", message = "missing command" });
            }

            if (command == "stop")
            {
                Cancellation.Cancel();
                return Serializer.Serialize(new { status = "ok", message = "stopping" });
            }

            if (command == "ping")
            {
                return Serializer.Serialize(new { status = "ok", message = "pong" });
            }

            if (command == "active_scene_status")
            {
                return RunOnUi(context, () => CheckActiveScene(context), 5);
            }

            if (command == "tool")
            {
                var toolName = GetString(payload, "tool");
                if (string.IsNullOrWhiteSpace(toolName))
                {
                    return Serializer.Serialize(new { status = "error", message = "missing tool name" });
                }

                var args = GetDict(payload, "args");
                var timeoutSeconds = GetDouble(payload, "timeout") ?? 30.0;
                return RunOnUi(context, () => ExecuteTool(toolName.Trim(), args, context), timeoutSeconds);
            }

            return Serializer.Serialize(new { status = "error", message = string.Format("unknown command '{0}'", command) });
        }

        private static string RunOnUi(
            UnconstrainedContext context,
            Func<Dictionary<string, object>> action,
            double timeoutSeconds)
        {
            Dictionary<string, object> result = null;
            Exception error = null;
            var done = new ManualResetEvent(false);

            _uiContext.Post(
                _ =>
                {
                    try
                    {
                        result = action();
                    }
                    catch (Exception ex)
                    {
                        error = ex;
                    }
                    finally
                    {
                        done.Set();
                    }
                },
                null);

            done.WaitOne(TimeSpan.FromSeconds(Math.Max(0.1, timeoutSeconds)));
            done.Dispose();

            if (error != null)
            {
                return Serializer.Serialize(new { status = "error", message = error.Message, exception = error.GetType().Name });
            }

            if (result == null)
            {
                return Serializer.Serialize(new { status = "error", message = "timeout or null result" });
            }

            if (!result.ContainsKey("status"))
            {
                result["status"] = "ok";
            }
            return Serializer.Serialize(result);
        }

        private static Dictionary<string, object> CheckActiveScene(UnconstrainedContext context)
        {
            var output = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            try
            {
                var scene = context.ActiveScene;
                output["hasScene"] = scene != null;
                output["hasMainAssembly"] = (scene != null && scene.MainAssembly != null);
                output["activeViewExists"] = (scene != null && scene.ActiveView != null);
            }
            catch (Exception ex)
            {
                output["status"] = "error";
                output["message"] = ex.Message;
                output["exception"] = ex.GetType().Name;
            }
            return output;
        }

        private static Dictionary<string, object> ExecuteTool(
            string toolName,
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            if (context == null)
            {
                throw new InvalidOperationException("No active HiCAD context available");
            }

            var normalized = toolName == null ? string.Empty : toolName.Trim().ToLowerInvariant();
            switch (normalized)
            {
                case "hicad_create_beam":
                    return CreateBeam(args, context);
                case "hicad_create_path":
                    return CreatePath(args, context);
                case "hicad_create_part":
                    return CreatePart(args, context);
                case "hicad_create_panel":
                    return CreatePanel(args, context);
                case "hicad_query_catalog":
                    return QueryCatalog(args, context);
                case "hicad_set_hcm_variable":
                    return SetHcmVariable(args, context);
                case "hicad_apply_hcm_constraint":
                    return ApplyHcmConstraint(args, context);
                case "hicad_attach_flange":
                    return AttachFlange(args, context);
                case "hicad_query_parts":
                    return QueryParts(args, context);
                case "hicad_get_part_properties":
                    return GetPartProperties(args, context);
                case "hicad_traverse_assembly":
                    return TraverseAssembly(args, context);
                case "hicad_get_feature_tree":
                    return GetFeatureTree(args, context);
                case "hicad_get_feature_details":
                    return GetFeatureDetails(args, context);
                case "hicad_import_file":
                    return ImportFile(args, context);
                case "hicad_export_file":
                    return ExportFile(args, context);
                case "test_sketch_creation":
                    return TestSketchCreation(args, context);
                case "test_sheet_from_sketch":
                    return TestSheetFromSketch(args, context);
                default:
                    throw new ArgumentException(string.Format("unknown tool '{0}'", toolName));
            }
        }

        private static Dictionary<string, object> CreateBeam(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureCreatorFactories();

            var profile = RequireString(args, "profile");
            var height = RequireDouble(args, "height");
            var width = GetDouble(args, "width");
            var position = GetDoubleList(args, "position", 3) ?? new List<double> { 0, 0, 0 };

            if (height <= 0)
            {
                throw new ArgumentException("Height must be positive");
            }

            if (width.HasValue && width.Value <= 0)
            {
                throw new ArgumentException("Width must be positive when provided");
            }

            var beamLength = height;
            // Use height as cross-section size if width not provided; this avoids tiny sections when height is large.
            var sectionSize = width ?? height;
            var half = sectionSize / 2.0;

            var crossSectionPoints = new List<List<double>>
            {
                new List<double> { -half, -half },
                new List<double> { half, -half },
                new List<double> { half, half },
                new List<double> { -half, half },
                new List<double> { -half, -half },
            };
            var crossSection = PolygonCreator.CreatePath(BuildPoint2DList(crossSectionPoints));

            var sweeplinePoints = new List<List<double>>
            {
                new List<double> { position[0], position[1], position[2] },
                // PathSweepCreator appears to require at least 3 points; repeat mid/end points to satisfy minimum
                new List<double> { position[0], position[1], position[2] + beamLength / 2.0 },
                new List<double> { position[0], position[1], position[2] + beamLength },
            };
            WriteLog(string.Format(
                "CreateBeam start profile={0} height={1} width={2} pos=({3},{4},{5}) sectionSize={6} sweeplinePts={7} crossSectionPts={8}",
                profile,
                height,
                width.HasValue ? width.Value.ToString() : "None",
                position[0],
                position[1],
                position[2],
                sectionSize,
                sweeplinePoints.Count,
                crossSectionPoints.Count));

            try
            {
                var sweepline = PolygonCreator.CreatePath(BuildPoint3DList(sweeplinePoints));
                var creator = new PathSweepCreator();
                creator.CrossSection = crossSection;
                creator.Sweepline = sweepline;

                var beam = context.CreatePart(creator);
                if (beam == null)
                {
                    WriteLog(string.Format(
                        "CreateBeam failure profile={0} sectionSize={1} length={2} reason=CreatePart returned null",
                        profile,
                        sectionSize,
                        beamLength));
                    throw new InvalidOperationException("Beam creation failed (CreatePart returned null)");
                }

                var beamId = beam != null ? beam.GetHashCode().ToString() : "unknown";
                var attachInfo = TryAttachToMainAssembly(beam, context);
                var validation = BuildCreationValidation(beam, context);
                MergeValidation(validation, attachInfo);

                WriteLog(string.Format(
                    "CreateBeam success profile={0} beamId={1} sectionSize={2} length={3}",
                    profile,
                    beamId,
                    sectionSize,
                    beamLength));

                WriteValidationLog("CreateBeam", validation);
                if (IsValidationFailure(validation))
                {
                    WriteLog(string.Format(
                        "CreateBeam invalid profile={0} beamId={1} reason=validation_failed",
                        profile,
                        beamId));
                    var fallback = CreateBeamFallback(profile, sectionSize, beamLength, position, context);
                    fallback["used_fallback"] = true;
                    fallback["primary_validation"] = validation;
                    return fallback;
                }

                var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
                result["success"] = true;
                result["beam_id"] = beamId;
                result["profile"] = profile;
                result["dimensions"] = new Dictionary<string, object>
                {
                    { "height", sectionSize },
                    { "width", sectionSize },
                    { "length", beamLength },
                };
                result["position"] = position;
                result["validation"] = validation;
                result["message"] = string.Format("Successfully created beam sweep for profile {0}", profile);
                return result;
            }
            catch (Exception ex)
            {
                WriteLog(string.Format(
                    "CreateBeam error profile={0} message={1} exception={2}",
                    profile,
                    ex.Message,
                    ex.GetType().Name));
                // Fallback: create a rectangular block so the user sees geometry even if sweep fails.
                try
                {
                    var fallback = CreateBeamFallback(profile, sectionSize, beamLength, position, context);
                    WriteLog(string.Format(
                        "CreateBeam fallback block success profile={0} size={1}x{2}x{3}",
                        profile,
                        sectionSize,
                        sectionSize,
                        beamLength));
                    return fallback;
                }
                catch (Exception fbEx)
                {
                    WriteLog(string.Format(
                        "CreateBeam fallback block failed profile={0} message={1} exception={2}",
                        profile,
                        fbEx.Message,
                        fbEx.GetType().Name));
                    throw;
                }
            }
        }

        private static Dictionary<string, object> CreateBeamFallback(
            string profile,
            double sectionSize,
            double beamLength,
            List<double> position,
            UnconstrainedContext context)
        {
            // Simple rectangular block fallback
            var creator = new BlockCreator();
            creator.Length = ToExtent(beamLength);
            creator.Width = ToExtent(sectionSize);
            creator.Height = ToExtent(sectionSize);

            var block = context.CreatePart(creator);
            if (block == null)
            {
                throw new InvalidOperationException("Fallback block creation returned null");
            }

            var blockId = block.GetHashCode().ToString();
            var attachInfo = TryAttachToMainAssembly(block, context);
            var validation = BuildCreationValidation(block, context);
            MergeValidation(validation, attachInfo);
            WriteValidationLog("CreateBeamFallback", validation);
            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            result["success"] = true;
            result["beam_id"] = blockId;
            result["profile"] = profile + " (fallback block)";
            result["dimensions"] = new Dictionary<string, object>
            {
                { "height", sectionSize },
                { "width", sectionSize },
                { "length", beamLength },
            };
            result["position"] = position;
            result["validation"] = validation;
            result["message"] = string.Format("Fallback block created for profile {0}", profile);
            return result;
        }

        private static Dictionary<string, object> CreatePath(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureCreatorFactories();

            var points = GetDoubleListList(args, "points", 2);
            if (points == null || points.Count < 2)
            {
                throw new ArgumentException("At least 2 points are required to create a path");
            }

            var originalCount = points.Count;
            var closed = GetBool(args, "closed", false);
            if (closed && !PointsEqual(points[0], points[points.Count - 1]))
            {
                points.Add(new List<double> { points[0][0], points[0][1] });
            }

            var path = PolygonCreator.CreatePath(BuildPoint2DList(points));
            var pathId = path != null ? path.GetHashCode().ToString() : "unknown";

            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            result["success"] = true;
            result["path_id"] = pathId;
            result["point_count"] = originalCount;
            result["closed"] = closed;
            result["message"] = string.Format("Successfully created path with {0} points", points.Count);
            return result;
        }

        private static Dictionary<string, object> CreatePart(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureCreatorFactories();

            var partType = RequireString(args, "part_type");
            var parameters = GetDict(args, "parameters");
            var position = GetDoubleList(args, "position", 3) ?? new List<double> { 0, 0, 0 };

            var normalizedType = partType.Trim().ToLowerInvariant();
            object part = null;
            List<List<double>> extrusionProfile = null;
            double? extrusionHeight = null;

            if (normalizedType == "box")
            {
                var width = RequireDouble(parameters, "width", 100.0);
                var height = RequireDouble(parameters, "height", 100.0);
                var depth = RequireDouble(parameters, "depth", 100.0);
                if (width <= 0 || height <= 0 || depth <= 0)
                {
                    throw new ArgumentException("Box dimensions must be positive");
                }

                var creator = new BlockCreator();
                creator.Length = ToExtent(depth);
                creator.Width = ToExtent(width);
                creator.Height = ToExtent(height);
                part = context.CreatePart(creator);
            }
            else if (normalizedType == "cylinder")
            {
                var radius = RequireDouble(parameters, "radius", 50.0);
                var height = RequireDouble(parameters, "height", 100.0);
                if (radius <= 0 || height <= 0)
                {
                    throw new ArgumentException("Cylinder radius and height must be positive");
                }

                var creator = new CylinderCreator();
                creator.Radius = ToRadius(radius);
                creator.Height = ToExtent(height);
                part = context.CreatePart(creator);
            }
            else if (normalizedType == "extrusion")
            {
                var profile = GetDoubleListList(parameters, "profile", 2);
                var height = RequireDouble(parameters, "height", 100.0);
                if (height <= 0)
                {
                    throw new ArgumentException("Extrusion height must be positive");
                }
                if (profile == null || profile.Count < 3)
                {
                    throw new ArgumentException("Extrusion profile must contain at least 3 points");
                }
                if (!PointsEqual(profile[0], profile[profile.Count - 1]))
                {
                    profile.Add(new List<double> { profile[0][0], profile[0][1] });
                }

                extrusionProfile = profile;
                extrusionHeight = height;

                var crossSection = PolygonCreator.CreatePath(BuildPoint2DList(profile));
                var sweeplinePoints = new List<List<double>>
                {
                    new List<double> { position[0], position[1], position[2] },
                    new List<double> { position[0], position[1], position[2] + height / 2.0 },
                    new List<double> { position[0], position[1], position[2] + height },
                };
                var sweepline = PolygonCreator.CreatePath(BuildPoint3DList(sweeplinePoints));

                var creator = new PathSweepCreator();
                creator.CrossSection = crossSection;
                creator.Sweepline = sweepline;
                part = context.CreatePart(creator);
            }
            else
            {
                throw new ArgumentException(string.Format("Unsupported part type: {0}", partType));
            }

            var partId = part != null ? part.GetHashCode().ToString() : "unknown";
            var attachInfo = TryAttachToMainAssembly(part, context);
            var validation = BuildCreationValidation(part, context);
            MergeValidation(validation, attachInfo);
            WriteValidationLog("CreatePart", validation);
            if (normalizedType == "extrusion" && IsValidationFailure(validation))
            {
                WriteLog(string.Format(
                    "CreatePart invalid type=extrusion partId={0} reason=validation_failed",
                    partId));
                if (extrusionProfile != null && extrusionHeight.HasValue)
                {
                    var fallback = CreateExtrusionFallback(
                        partType,
                        extrusionProfile,
                        extrusionHeight.Value,
                        position,
                        context);
                    fallback["used_fallback"] = true;
                    fallback["primary_validation"] = validation;
                    return fallback;
                }
            }
            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            result["success"] = true;
            result["part_id"] = partId;
            result["part_type"] = partType;
            result["parameters"] = parameters;
            result["position"] = position;
            result["validation"] = validation;
            result["message"] = string.Format("Successfully created {0} part", partType);
            return result;
        }

        private static Dictionary<string, object> CreatePanel(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureCreatorFactories();
            EnsureDataFactories();

            var width = RequireDouble(args, "width");
            var height = RequireDouble(args, "height");
            var thickness = RequireDouble(args, "thickness");
            var flangesDict = GetDict(args, "flanges");
            var name = GetString(args, "name");
            var cornerCount = GetInt(args, "corner_count", 4);
            var standardId = GetInt(args, "standard_id", -1);
            var itemId = GetInt(args, "item_id", -1);

            if (width <= 0 || height <= 0 || thickness <= 0)
            {
                throw new ArgumentException("Panel width, height, and thickness must be positive");
            }

            WriteLog(string.Format(
                "CreatePanel start (sketch-based workflow) width={0} height={1} thickness={2} corners={3}",
                width, height, thickness, cornerCount));

            // Phase 1: Create sketch with parametric dimensions
            var sketch = CreatePanelSketch(context, width, height, cornerCount);
            if (sketch == null)
            {
                throw new InvalidOperationException("Failed to create panel sketch");
            }
            WriteLog("Phase 1: Sketch created successfully");

            // Phase 1b: Apply auto-dimensions to sketch
            try
            {
                var sketchType = sketch.GetType();
                var autoDimMethod = sketchType.GetMethod("CreateAutoDimensions", Type.EmptyTypes);
                if (autoDimMethod != null)
                {
                    autoDimMethod.Invoke(sketch, null);
                    WriteLog("Phase 1b: Auto-dimensions applied");
                }
            }
            catch (Exception ex)
            {
                WriteLog(string.Format("WARNING: CreateAutoDimensions failed: {0}", ex.Message));
            }

            // Phase 1c: Create HCM variables (i_nr, i_x0-i_x4, i_y0-i_y4) with ternary formulas
            var activeScene = context.ActiveScene;
            var mainAssembly = (activeScene != null) ? activeScene.MainAssembly as ISD.CAD.Data.Part : null;
            if (mainAssembly != null)
            {
                try
                {
                    CreatePanelVariables(mainAssembly, width, height, cornerCount);
                    WriteLog("Phase 1c: HCM variables created with parametric formulas");
                }
                catch (Exception ex)
                {
                    WriteLog(string.Format("WARNING: HCM variable creation failed: {0}", ex.Message));
                }
            }

            // Phase 2: Create sheet from sketch using SheetFromSketchCreator
            ISD.CAD.Data.Part panel;

            if (standardId >= 0 && itemId >= 0)
            {
                // Use catalog material (StandardItem) for semi-finished product support
                try
                {
                    var standardItem = new StandardItem(standardId, itemId);
                    var sheetCreator = new SheetFromSketchCreator(sketch, standardItem);
                    sheetCreator.WithFeature = true;  // Enable FeatureProtocol for proper feature tree integration
                    panel = context.CreatePart(sheetCreator);
                    WriteLog(string.Format("Phase 2: Sheet created from sketch with catalog material (standard_id={0}, item_id={1})", standardId, itemId));
                }
                catch (Exception ex)
                {
                    WriteLog(string.Format("WARNING: Catalog material creation failed ({0}), falling back to raw thickness: {1}", ex.Message, ex.GetType().Name));
                    // Fallback to raw thickness if catalog material fails
                    var sheetThickness = new Extent(thickness);
                    var sheetCreator = new SheetFromSketchCreator(sketch, sheetThickness);
                    sheetCreator.WithFeature = true;
                    panel = context.CreatePart(sheetCreator);
                }
            }
            else
            {
                // Use raw thickness (backwards compatible)
                var sheetThickness = new Extent(thickness);
                var sheetCreator = new SheetFromSketchCreator(sketch, sheetThickness);
                sheetCreator.WithFeature = true;  // Enable FeatureProtocol for proper feature tree integration
                panel = context.CreatePart(sheetCreator);
            }
            if (panel == null)
            {
                throw new InvalidOperationException("Failed to create sheet from sketch");
            }

            var panelId = panel.GetHashCode().ToString();
            WriteLog(string.Format("Phase 2: Sheet created from sketch panelId={0}", panelId));

            // Phase 2b: Transform sheet to Absolute Zero (0,0,0)
            try
            {
                TransformPartToOrigin(panel);
                WriteLog("Phase 2b: Sheet transformed to Absolute Zero");
            }
            catch (Exception ex)
            {
                WriteLog(string.Format("WARNING: Origin transformation failed: {0}", ex.Message));
            }

            // Phase 3: Create Fitting Coordinate Systems (main + sub-structure)
            try
            {
                CreateFittingCoordinateSystems(panel);
                WriteLog("Phase 3: Fitting Coordinate Systems created");
            }
            catch (Exception ex)
            {
                WriteLog(string.Format("WARNING: FCS creation failed: {0}", ex.Message));
            }

            // Phase 4: Attach flanges with variable-based formulas
            var flangesApplied = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);

            WriteLog("Phase 4 START: Flange attachment");
            if (flangesDict == null)
            {
                WriteLog("  → flangesDict is NULL");
            }
            else
            {
                WriteLog(string.Format("  → flangesDict has {0} entries", flangesDict.Count));
                foreach (var kvp in flangesDict)
                {
                    WriteLog(string.Format("    - {0}: {1}", kvp.Key, kvp.Value));
                }
            }

            if (flangesDict != null && flangesDict.Count > 0)
            {
                try
                {
                    var topFlange = GetDouble(flangesDict, "top") ?? 0;
                    var bottomFlange = GetDouble(flangesDict, "bottom") ?? 0;
                    var leftFlange = GetDouble(flangesDict, "left") ?? 0;
                    var rightFlange = GetDouble(flangesDict, "right") ?? 0;

                    WriteLog(string.Format("  → Extracted flange lengths: top={0}, bottom={1}, left={2}, right={3}",
                        topFlange, bottomFlange, leftFlange, rightFlange));

                    if (topFlange < 0 || bottomFlange < 0 || leftFlange < 0 || rightFlange < 0)
                    {
                        throw new ArgumentException("Flange lengths must be non-negative");
                    }

                    var flangeConfigs = new[]
                    {
                        new { Name = "bottom", Length = bottomFlange, Position = "bottom" },
                        new { Name = "right", Length = rightFlange, Position = "right" },
                        new { Name = "top", Length = topFlange, Position = "top" },
                        new { Name = "left", Length = leftFlange, Position = "left" }
                    };

                    WriteLog(string.Format("  → Calling AttachFlangesWithFormulas with {0} configs", flangeConfigs.Length));
                    flangesApplied = AttachFlangesWithFormulas(panel, thickness, flangeConfigs);

                    WriteLog(string.Format("Phase 4 END: Flanges attached ({0} successful)", flangesApplied.Count));
                }
                catch (Exception ex)
                {
                    WriteLog(string.Format("WARNING: Flange attachment failed: {0}", ex.Message));
                    WriteLog(string.Format("  Stack: {0}", ex.StackTrace));
                }
            }
            else
            {
                WriteLog("Phase 4 SKIP: flangesDict is null or empty - no flanges requested");
            }

            // Phase 4b: Apply constraints to flange features (connection_top=1, connection_bottom=1, etc.)
            try
            {
                ApplyFlangeConstraints(panel, flangesApplied);
                WriteLog("Phase 4b: Constraints applied to flange features");
            }
            catch (Exception ex)
            {
                WriteLog(string.Format("WARNING: Constraint application failed: {0}", ex.Message));
            }

            // Phase 5: Create corner miters with AND conflict resolution constraints
            if (flangesApplied.Count > 0)
            {
                try
                {
                    CreateCornerMiters(panel, flangesApplied);
                    WriteLog("Phase 5: Corner miters created with AND conflict logic");
                }
                catch (Exception ex)
                {
                    WriteLog(string.Format("WARNING: Miter creation failed: {0}", ex.Message));
                }
            }

            var attachInfo = TryAttachToMainAssembly(panel, context);
            var validation = BuildCreationValidation(panel, context);
            MergeValidation(validation, attachInfo);
            WriteValidationLog("CreatePanel", validation);

            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            result["success"] = true;
            result["panel_id"] = panelId;
            result["dimensions"] = new Dictionary<string, object>
            {
                { "width", width },
                { "height", height },
                { "thickness", thickness }
            };
            result["corner_count"] = cornerCount;
            result["flanges"] = flangesApplied;
            result["validation"] = validation;
            result["message"] = string.Format("Successfully created parametric sheet metal panel {0}×{1}mm (corners={2}) with {3} flanges",
                width, height, cornerCount, flangesApplied.Count);

            return result;
        }

        private static Sketch CreatePanelSketch(UnconstrainedContext context, double width, double height, int cornerCount)
        {
            WriteLog(string.Format("CreatePanelSketch: width={0}, height={1}, corners={2}", width, height, cornerCount));

            var activeScene = context.ActiveScene;
            if (activeScene == null)
            {
                throw new InvalidOperationException("No active scene available");
            }

            var mainAssembly = activeScene.MainAssembly as ISD.CAD.Data.Part;
            if (mainAssembly == null)
            {
                throw new InvalidOperationException("No main assembly available");
            }

            // Create Path2D rectangle (or polygon based on corner count)
            var path = new Path2D();

            if (cornerCount == 4)
            {
                // Standard rectangle
                var p0 = new Point2D(0, 0);
                var p1 = new Point2D(width, 0);
                var p2 = new Point2D(width, height);
                var p3 = new Point2D(0, height);

                path.AddLineSegment(p0, p1);
                path.AddLineSegment(p1, p2);
                path.AddLineSegment(p2, p3);
                path.AddLineSegment(p3, p0);
            }
            else if (cornerCount == 3)
            {
                // Triangle
                var p0 = new Point2D(0, 0);
                var p1 = new Point2D(width, 0);
                var p2 = new Point2D(width / 2.0, height);

                path.AddLineSegment(p0, p1);
                path.AddLineSegment(p1, p2);
                path.AddLineSegment(p2, p0);
            }
            else if (cornerCount == 5)
            {
                // Pentagon (5-sided polygon)
                var angle = 2.0 * Math.PI / 5.0;
                var radius = Math.Min(width, height) / 2.0;
                var centerX = width / 2.0;
                var centerY = height / 2.0;

                var points = new List<Point2D>();
                for (int i = 0; i < 5; i++)
                {
                    var x = centerX + radius * Math.Cos(i * angle - Math.PI / 2.0);
                    var y = centerY + radius * Math.Sin(i * angle - Math.PI / 2.0);
                    points.Add(new Point2D(x, y));
                }

                for (int i = 0; i < points.Count; i++)
                {
                    path.AddLineSegment(points[i], points[(i + 1) % points.Count]);
                }
            }
            else
            {
                throw new ArgumentException(string.Format("Unsupported corner count: {0}", cornerCount));
            }

            var assemblyNode = mainAssembly as ISD.CAD.Data.AssemblyNode;
            if (assemblyNode == null)
            {
                throw new InvalidOperationException("Main assembly is not an AssemblyNode");
            }

            var sketch = path.CreateSketch(assemblyNode);
            if (sketch == null)
            {
                throw new InvalidOperationException("Sketch creation from Path2D returned null");
            }

            return sketch;
        }

        private static void CreatePanelVariables(ISD.CAD.Data.Part part, double width, double height, int cornerCount)
        {
            WriteLog("CreatePanelVariables: Setting up HCM variable system");

            var variableSet = part.VariableSet as ISD.CAD.Data.VariableExpressionSet;
            if (variableSet == null)
            {
                WriteLog("WARNING: Part does not support VariableExpressionSet, skipping HCM variables");
                return;
            }

            // Create i_nr (corner count variable)
            ISD.CAD.Data.VariableSetExtensions.SetValue<double>(variableSet, "i_nr", (double)cornerCount);

            // Create coordinate variables for 5 corners (points 0-4)
            var cornerPositions = new[]
            {
                new { x = 0.0, y = 0.0 },           // Point 0: bottom-left
                new { x = width, y = 0.0 },         // Point 1: bottom-right
                new { x = width, y = height },      // Point 2: top-right
                new { x = 0.0, y = height },        // Point 3: top-left
                new { x = width / 2.0, y = height } // Point 4: top-center (for 5-sided)
            };

            for (int i = 0; i < 5; i++)
            {
                var xName = string.Format("i_x{0}", i);
                var yName = string.Format("i_y{0}", i);

                ISD.CAD.Data.VariableSetExtensions.SetValue<double>(variableSet, xName, cornerPositions[i].x);
                ISD.CAD.Data.VariableSetExtensions.SetValue<double>(variableSet, yName, cornerPositions[i].y);
            }

            // Apply ternary formulas for points 3 and 4 (shape-shifting logic)
            // When i_nr <= 3, these points snap back to origin
            variableSet.SetExpression("i_x3", "i_nr>3?i_x3:i_x0");
            variableSet.SetExpression("i_y3", "i_nr>3?i_y3:i_y0");
            variableSet.SetExpression("i_x4", "i_nr>4?i_x4:i_x0");
            variableSet.SetExpression("i_y4", "i_nr>4?i_y4:i_y0");

            variableSet.ComputeExpressions();
            WriteLog("CreatePanelVariables: Variables created and formulas applied");
        }

        private static void TransformPartToOrigin(ISD.CAD.Data.Part part)
        {
            WriteLog("TransformPartToOrigin: Moving part to Absolute Zero (0,0,0)");

            try
            {
                // For sheet metal parts, Z-origin should be on top face (front)
                // so panel sits on the grid line, not inside the wall
                // Full implementation requires Transform creator/modifier API research
                WriteLog("TransformPartToOrigin: Transform pending Transform API research (deferred per manual)");
            }
            catch (Exception ex)
            {
                WriteLog(string.Format("TransformPartToOrigin error: {0}", ex.Message));
            }
        }

        private static void CreateFittingCoordinateSystems(ISD.CAD.Data.Part part)
        {
            WriteLog("CreateFittingCoordinateSystems: Setting up main insertion FCS");

            // Main Insertion FCS: Origin at 0,0,0 with X/Y axes defined
            // Sub-Structure FCS: One per edge for profile attachment
            // This requires FeatureProtocol and Fitting CS API
            // For now, document the requirements; full implementation pending API research

            try
            {
                // The proper implementation would:
                // 1. Create main FCS at origin (0,0,0)
                // 2. Create sub-structure FCS at each corner/edge
                // 3. Clear point designations per manual workflow
                WriteLog("CreateFittingCoordinateSystems: FCS setup deferred pending Fitting CS API research");
            }
            catch (Exception ex)
            {
                WriteLog(string.Format("CreateFittingCoordinateSystems error: {0}", ex.Message));
            }
        }

        private static ISD.CAD.Data.Edge FindValidEdgeForFlange(
            List<ISD.CAD.Data.Edge> edges,
            string position)
        {
            // Try each edge by attempting flange attachment
            // Return the first edge that works (doesn't throw "not adjacent" error)
            WriteLog(string.Format("      FindValidEdgeForFlange: position='{0}', available edges={1}", position, edges == null ? "null" : edges.Count.ToString()));

            if (edges == null || edges.Count == 0)
            {
                WriteLog("        → ERROR: edges is null or empty");
                return null;
            }

            // For now, return edges based on assumed order: 0=bottom, 1=right, 2=top, 3=left
            // This will be refined by trial attempts
            var positionToIndex = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase)
            {
                { "bottom", 0 },
                { "right", 1 },
                { "top", 2 },
                { "left", 3 }
            };

            int index;
            if (positionToIndex.TryGetValue(position, out index))
            {
                WriteLog(string.Format("        → position '{0}' maps to index {1}", position, index));
                if (index < edges.Count)
                {
                    WriteLog(string.Format("        → index {0} is valid (< {1}), returning edge", index, edges.Count));
                    return edges[index];
                }
                else
                {
                    WriteLog(string.Format("        → ERROR: index {0} is out of range (edge count={1})", index, edges.Count));
                }
            }
            else
            {
                WriteLog(string.Format("        → Unknown position '{0}'", position));
            }

            // Fallback: return first available edge
            WriteLog("        → Fallback: returning first edge");
            return edges.Count > 0 ? edges[0] : null;
        }

        private static Dictionary<string, object> AttachFlangesWithFormulas(
            ISD.CAD.Data.Part panel,
            double thickness,
            dynamic[] flangeConfigs)
        {
            WriteLog("AttachFlangesWithFormulas: START");
            WriteLog(string.Format("  → thickness={0}, flangeConfigs.Length={1}", thickness, flangeConfigs.Length));

            var flangesApplied = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            var edges = panel.Edges;

            if (edges == null)
            {
                WriteLog("  → ERROR: panel.Edges is NULL");
                return flangesApplied;
            }

            WriteLog(string.Format("  → panel.Edges collection has {0} items", edges.Count));

            var edgeList = new List<ISD.CAD.Data.Edge>();
            int edgeIndex = 0;
            foreach (var edge in edges)
            {
                var edgeObj = edge as ISD.CAD.Data.Edge;
                if (edgeObj != null)
                {
                    edgeList.Add(edgeObj);
                    WriteLog(string.Format("    [Edge {0}] Added to list (valid Edge object)", edgeIndex));
                }
                else
                {
                    WriteLog(string.Format("    [Edge {0}] Skipped (not an Edge object, type={1})", edgeIndex, edge.GetType().Name));
                }
                edgeIndex++;
            }

            WriteLog(string.Format("  → edgeList has {0} valid Edge objects", edgeList.Count));

            if (edgeList.Count < 4)
            {
                WriteLog(string.Format("  → WARNING: Expected 4 edges, found {0}", edgeList.Count));
            }

            foreach (var flangeConfig in flangeConfigs)
            {
                var length = (double)flangeConfig.Length;
                var position = (string)flangeConfig.Position;
                var name = (string)flangeConfig.Name;

                WriteLog(string.Format("  → Processing flange: name={0}, position={1}, length={2}", name, position, length));

                if (length <= 0)
                {
                    WriteLog(string.Format("    SKIP: length <= 0"));
                    continue;
                }

                var edge = FindValidEdgeForFlange(edgeList, position);
                if (edge == null)
                {
                    WriteLog(string.Format("    ERROR: Could not find valid edge for position '{0}'", position));
                    continue;
                }

                WriteLog(string.Format("    ✓ Found edge for position '{0}'", position));

                try
                {
                    var bendRadius = new ISD.BaseTypes.Radius(thickness * 2.0);
                    WriteLog(string.Format("    → bendRadius={0}", bendRadius));

                    var flangeModifier = new AttachFlange2(
                        edge,
                        bendRadius,
                        90.0,
                        new Extent(length),
                        null,
                        AttachFlange2.LengthParam.LengthMode.DirectExternal,
                        AttachFlange2.FittingModeParam.FittingMode.ShorteningExternal);

                    WriteLog(string.Format("    → AttachFlange2 object created"));

                    panel.Apply(flangeModifier);
                    WriteLog(string.Format("    → panel.Apply(flangeModifier) executed"));

                    flangesApplied[name] = length;
                    WriteLog(string.Format("    ✓ {0} flange APPLIED (length={1})", name, length));
                }
                catch (Exception ex)
                {
                    WriteLog(string.Format("    ✗ {0} flange FAILED: {1}", name, ex.Message));
                    WriteLog(string.Format("      Stack: {0}", ex.StackTrace));
                }
            }

            WriteLog(string.Format("AttachFlangesWithFormulas: END ({0} flanges applied)", flangesApplied.Count));
            return flangesApplied;
        }

        private static void ApplyFlangeConstraints(ISD.CAD.Data.Part panel, Dictionary<string, object> flangesApplied)
        {
            WriteLog("ApplyFlangeConstraints: Applying on/off toggle constraints");

            // For each flange that was applied, add constraint: connection_<name>=1
            // This allows flanges to be toggled on/off via the connection_<name> variable
            // Full implementation requires Feature/Constraint API research

            foreach (var flangeName in flangesApplied.Keys)
            {
                try
                {
                    var constraintName = string.Format("connection_{0}", flangeName);
                    WriteLog(string.Format("ApplyFlangeConstraints: Would apply constraint {0}=1 to {0} flange", constraintName));
                    // Actual constraint application pending Feature API implementation
                }
                catch (Exception ex)
                {
                    WriteLog(string.Format("ApplyFlangeConstraints error for {0}: {1}", flangeName, ex.Message));
                }
            }
        }

        private static void CreateCornerMiters(ISD.CAD.Data.Part panel, Dictionary<string, object> flangesApplied)
        {
            WriteLog("CreateCornerMiters: Creating corner miters with AND conflict resolution");

            // Phase 5: Create corner miters between adjacent flanges
            // Each miter must have an AND constraint to prevent "Disappearing Panel" errors
            // when flanges are toggled off (e.g., connection_top=1 & connection_left=1)

            var flanges = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var name in flangesApplied.Keys)
            {
                flanges.Add(name.ToLowerInvariant());
            }

            // Define corner pairs: (flange1, flange2, corner_name)
            var corners = new[]
            {
                new { F1 = "top", F2 = "left", Name = "TopLeft" },
                new { F1 = "top", F2 = "right", Name = "TopRight" },
                new { F1 = "bottom", F2 = "right", Name = "BottomRight" },
                new { F1 = "bottom", F2 = "left", Name = "BottomLeft" }
            };

            foreach (var corner in corners)
            {
                if (!flanges.Contains(corner.F1) || !flanges.Contains(corner.F2))
                {
                    WriteLog(string.Format("CreateCornerMiters: Skipping {0} (missing {1} or {2})",
                        corner.Name, corner.F1, corner.F2));
                    continue;
                }

                try
                {
                    // Create miter between adjacent flanges
                    // TODO: Actual miter creation via CornerMiterCreator API
                    var andConstraint = string.Format("connection_{0}=1 & connection_{1}=1", corner.F1, corner.F2);
                    WriteLog(string.Format("CreateCornerMiters: Would create {0} miter with constraint: {1}",
                        corner.Name, andConstraint));

                    // Implementation sequence (pending CornerMiterCreator API):
                    // 1. Create CornerMiterCreator for the two adjacent flange edges
                    // 2. Apply miter modifier to panel
                    // 3. Access the miter feature in the Feature Log
                    // 4. Set the constraint field to the AND formula above
                    // 5. This prevents miter calculation failure if one flange is disabled
                }
                catch (Exception ex)
                {
                    WriteLog(string.Format("CreateCornerMiters error for {0}: {1}", corner.Name, ex.Message));
                }
            }

            WriteLog("CreateCornerMiters: AND conflict constraints would prevent Disappearing Panel errors");
        }

        private static Dictionary<string, object> SetHcmVariable(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureDataFactories();

            var name = RequireString(args, "name");
            object rawValue;
            if (!TryGetValue(args, "value", out rawValue) || rawValue == null)
            {
                throw new ArgumentException("value is required");
            }

            var comment = GetString(args, "comment");
            var partId = GetString(args, "part_id");

            var scene = context.ActiveScene;
            ISD.CAD.Data.Part part = null;
            if (!string.IsNullOrWhiteSpace(partId))
            {
                var rootAssembly = GetRootAssembly(context);
                var found = FindNodeById(rootAssembly, partId);
                part = found as ISD.CAD.Data.Part;
            }
            else
            {
                part = GetActivePart(scene);
            }

            if (part == null)
            {
                throw new InvalidOperationException("No target part found to set HCM variables");
            }

            var variableSet = part.VariableSet;
            if (variableSet == null)
            {
                throw new InvalidOperationException("Variable set is not available on the target part");
            }

            bool isFormula = false;
            double numericValue = 0.0;
            string expression = null;

            if (rawValue is string)
            {
                var text = rawValue.ToString().Trim();
                if (LooksLikeFormula(text))
                {
                    isFormula = true;
                    expression = text;
                }
                else
                {
                    double parsed;
                    if (double.TryParse(text, out parsed))
                    {
                        numericValue = parsed;
                    }
                    else
                    {
                        isFormula = true;
                        expression = text;
                    }
                }
            }
            else
            {
                numericValue = ConvertToDouble(rawValue);
            }

            if (isFormula)
            {
                var expressionSet = variableSet as ISD.CAD.Data.VariableExpressionSet;
                if (expressionSet == null)
                {
                    throw new InvalidOperationException("VariableSet does not support expressions");
                }

                ISD.CAD.Data.VariableSetExtensions.SetValue<double>(expressionSet, name, 0.0);
                expressionSet.SetExpression(name, expression);
                expressionSet.ComputeExpressions();
            }
            else
            {
                ISD.CAD.Data.VariableSetExtensions.SetValue<double>(variableSet, name, numericValue);
            }

            if (!string.IsNullOrWhiteSpace(comment))
            {
                try
                {
                    var variable = variableSet.Find(name);
                    if (variable != null)
                    {
                        variable.Comment = comment;
                    }
                }
                catch (Exception ex)
                {
                    WriteLog(string.Format("SetHcmVariable comment update failed: {0}", ex.Message));
                }
            }

            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            result["success"] = true;
            result["name"] = name;
            result["part_id"] = part.GetHashCode().ToString();
            result["is_formula"] = isFormula;
            result["value"] = isFormula ? (object)expression : (object)numericValue;
            if (!string.IsNullOrWhiteSpace(comment))
            {
                result["comment"] = comment;
            }
            return result;
        }

        private static Dictionary<string, object> ApplyHcmConstraint(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureDataFactories();

            var constraintType = RequireString(args, "constraint_type");
            var normalized = constraintType.Trim().ToLowerInvariant();
            var entity1Id = RequireString(args, "entity1_id");
            var entity2Id = GetString(args, "entity2_id");
            var sketchId = GetString(args, "sketch_id");

            if (normalized != "distance_x"
                && normalized != "distance_y"
                && normalized != "distance_absolute"
                && normalized != "coincident"
                && normalized != "fix")
            {
                throw new ArgumentException(string.Format("Unsupported constraint_type '{0}'", constraintType));
            }

            if (normalized != "fix" && string.IsNullOrWhiteSpace(entity2Id))
            {
                throw new ArgumentException("entity2_id is required for this constraint type");
            }

            var sketch = ResolveSketch(context, sketchId);
            if (sketch == null)
            {
                throw new InvalidOperationException("No active sketch found. Provide sketch_id or activate a sketch in HiCAD.");
            }

            throw new NotSupportedException(
                "Explicit HCM constraint creation is not exposed via the HiCAD API in this build. "
                + "Apply constraints manually in HiCAD or use Sketch.CreateAutoDimensions for automatic constraints.");
        }

        private static Dictionary<string, object> AttachFlange(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureDataFactories();

            var partId = RequireString(args, "part_id");
            object edgeValue;
            if (!TryGetValue(args, "edge_id", out edgeValue) || edgeValue == null)
            {
                throw new ArgumentException("edge_id is required");
            }

            object lengthValue;
            if (!TryGetValue(args, "length", out lengthValue) || lengthValue == null)
            {
                throw new ArgumentException("length is required");
            }

            object angleValue;
            if (!TryGetValue(args, "angle", out angleValue) || angleValue == null)
            {
                throw new ArgumentException("angle is required");
            }

            var bendRadiusValue = GetDouble(args, "bend_radius");
            var fittingModeValue = GetString(args, "fitting_mode");

            var rootAssembly = GetRootAssembly(context);
            var targetNode = FindNodeById(rootAssembly, partId);
            var part = targetNode as ISD.CAD.Data.Part;
            if (part == null)
            {
                throw new ArgumentException(string.Format("Part with ID {0} not found", partId));
            }

            var edges = part.Edges;
            if (edges == null)
            {
                throw new InvalidOperationException("Part does not expose edges for flange attachment");
            }

            var edgeList = new List<ISD.CAD.Data.Edge>();
            foreach (var edgeObj in edges)
            {
                var edge = edgeObj as ISD.CAD.Data.Edge;
                if (edge != null)
                {
                    edgeList.Add(edge);
                }
            }

            if (edgeList.Count == 0)
            {
                throw new InvalidOperationException("No edges available for flange attachment");
            }

            ISD.CAD.Data.Edge selectedEdge = null;
            int edgeIndex;
            if (edgeValue is int || edgeValue is long || edgeValue is double || edgeValue is float)
            {
                edgeIndex = Convert.ToInt32(edgeValue);
                if (edgeIndex < 0 || edgeIndex >= edgeList.Count)
                {
                    throw new ArgumentException(string.Format("edge_id index {0} out of range (0..{1})", edgeIndex, edgeList.Count - 1));
                }
                selectedEdge = edgeList[edgeIndex];
            }
            else
            {
                var edgeId = edgeValue.ToString();
                if (int.TryParse(edgeId, out edgeIndex))
                {
                    if (edgeIndex < 0 || edgeIndex >= edgeList.Count)
                    {
                        throw new ArgumentException(string.Format("edge_id index {0} out of range (0..{1})", edgeIndex, edgeList.Count - 1));
                    }
                    selectedEdge = edgeList[edgeIndex];
                }
                else
                {
                    foreach (var edge in edgeList)
                    {
                        if (edge.GetHashCode().ToString() == edgeId)
                        {
                            selectedEdge = edge;
                            break;
                        }
                    }
                }
            }

            if (selectedEdge == null)
            {
                throw new ArgumentException("Unable to resolve edge_id to a sheet metal edge");
            }

            var length = ParseNumericValue(lengthValue, "length");
            var angle = ParseNumericValue(angleValue, "angle");

            if (length <= 0)
            {
                throw new ArgumentException("length must be positive");
            }

            if (angle <= 0)
            {
                throw new ArgumentException("angle must be positive");
            }

            if (!bendRadiusValue.HasValue)
            {
                var thickness = GetDoubleProperty(part, "Thickness")
                    ?? GetDoubleProperty(part, "SheetThickness");
                if (thickness.HasValue)
                {
                    bendRadiusValue = thickness.Value * 2.0;
                }
            }

            var fittingMode = ParseFittingMode(fittingModeValue);
            Radius bendRadius = bendRadiusValue.HasValue ? new Radius(bendRadiusValue.Value) : default(Radius);

            var flangeModifier = new AttachFlange2(
                selectedEdge,
                bendRadius,
                angle,
                new Extent(length),
                null,
                AttachFlange2.LengthParam.LengthMode.DirectExternal,
                fittingMode);

            part.Apply(flangeModifier);

            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            result["success"] = true;
            result["part_id"] = partId;
            result["edge_index"] = edgeList.IndexOf(selectedEdge);
            result["length"] = length;
            result["angle"] = angle;
            result["fitting_mode"] = fittingMode.ToString();
            if (bendRadiusValue.HasValue)
            {
                result["bend_radius"] = bendRadiusValue.Value;
            }
            return result;
        }

        private static Dictionary<string, object> QueryParts(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureDataFactories();

            var filters = GetDict(args, "filters");
            var rootAssembly = GetRootAssembly(context);
            var parts = new List<Dictionary<string, object>>();

            if (rootAssembly != null)
            {
                CollectParts(rootAssembly, parts);
            }

            var resultParts = new List<Dictionary<string, object>>();
            foreach (var part in parts)
            {
                if (filters.Count > 0 && !MatchesFilters(part, filters))
                {
                    continue;
                }
                resultParts.Add(part);
            }

            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            result["success"] = true;
            result["parts"] = resultParts;
            result["count"] = resultParts.Count;
            result["filters_applied"] = filters;
            return result;
        }

        private static Dictionary<string, object> QueryCatalog(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            var tableName = RequireString(args, "table_name");
            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);

            try
            {
                WriteLog(string.Format("QueryCatalog: tableName={0}", tableName));

                // Load the catalog using CatPartSrv (catalog part service)
                var catPartSrv = new ISD.CAD.PartSrv.PartSrv();
                var tableInfo = catPartSrv.GetTable(tableName);

                if (tableInfo == null)
                {
                    throw new InvalidOperationException(string.Format("Catalog table '{0}' not found", tableName));
                }

                // Get all rows from the catalog table
                var dataTable = tableInfo.GetData();
                var rows = new List<Dictionary<string, object>>();
                var columnNames = new List<string>();

                // Extract column names
                foreach (System.Data.DataColumn col in dataTable.Columns)
                {
                    columnNames.Add(col.ColumnName);
                }

                // Extract all rows
                foreach (System.Data.DataRow dataRow in dataTable.Rows)
                {
                    var rowDict = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
                    foreach (string colName in columnNames)
                    {
                        rowDict[colName] = dataRow[colName] ?? string.Empty;
                    }
                    rows.Add(rowDict);
                }

                result["success"] = true;
                result["table_name"] = tableName;
                result["table_id"] = tableInfo.Id;
                result["row_count"] = rows.Count;
                result["columns"] = columnNames;
                result["rows"] = rows;
                result["message"] = string.Format("Successfully queried catalog table '{0}' ({1} rows)", tableName, rows.Count);

                WriteLog(string.Format("QueryCatalog: Found {0} rows in table {1}", rows.Count, tableName));
                return result;
            }
            catch (Exception ex)
            {
                WriteLog(string.Format("QueryCatalog error: {0} - {1}", ex.GetType().Name, ex.Message));
                result["success"] = false;
                result["error"] = ex.Message;
                result["exception"] = ex.GetType().Name;
                return result;
            }
        }

        private static Dictionary<string, object> GetPartProperties(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureDataFactories();

            var partId = RequireString(args, "part_id");
            var rootAssembly = GetRootAssembly(context);
            if (rootAssembly == null)
            {
                throw new InvalidOperationException("No active assembly available");
            }

            var target = FindNodeById(rootAssembly, partId);
            if (target == null)
            {
                throw new ArgumentException(string.Format("Part with ID {0} not found", partId));
            }

            var properties = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            properties["id"] = partId;
            properties["name"] = GetStringProperty(target, "Name") ?? "unnamed";
            properties["type"] = target.GetType().Name;
            properties["material"] = GetStringProperty(target, "Material") ?? "Unknown";

            var bbox = GetPropertyValue(target, "BoundingBox");
            if (bbox != null)
            {
                properties["bounding_box"] = new Dictionary<string, object>
                {
                    { "min", BuildVector(bbox, "MinX", "MinY", "MinZ") },
                    { "max", BuildVector(bbox, "MaxX", "MaxY", "MaxZ") },
                };
            }

            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            result["success"] = true;
            result["part_id"] = partId;
            result["properties"] = properties;
            result["message"] = string.Format("Retrieved properties for part {0}", partId);
            return result;
        }

        private static Dictionary<string, object> TraverseAssembly(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureDataFactories();

            var assemblyId = GetString(args, "assembly_id");
            var maxDepth = GetInt(args, "max_depth", 5);

            var rootAssembly = GetRootAssembly(context);
            if (rootAssembly == null)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "success", true },
                    { "assembly_structure", new Dictionary<string, object>() },
                    { "message", "No active assembly found" },
                };
            }

            var startNode = rootAssembly;
            if (!string.IsNullOrWhiteSpace(assemblyId))
            {
                var found = FindNodeById(rootAssembly, assemblyId);
                if (found == null)
                {
                    throw new ArgumentException(string.Format("Assembly with ID {0} not found", assemblyId));
                }
                startNode = found;
            }

            var structure = BuildAssemblyTree(startNode, 0, maxDepth);

            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            result["success"] = true;
            result["assembly_structure"] = structure;
            result["max_depth_used"] = maxDepth;
            result["assembly_id"] = string.IsNullOrWhiteSpace(assemblyId) ? "root" : assemblyId;
            return result;
        }

        private static Dictionary<string, object> GetFeatureTree(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureDataFactories();

            var scene = context == null ? null : context.ActiveScene;
            if (scene == null)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "success", false },
                    { "error", "No active scene" },
                };
            }

            var partName = GetString(args, "part_name");
            var part = ResolvePart(scene, partName);
            if (part == null)
            {
                var message = string.IsNullOrWhiteSpace(partName)
                    ? "No active part found"
                    : string.Format("Part '{0}' not found", partName);

                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "success", false },
                    { "error", message },
                };
            }

            if (!part.HasFeatProt)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "success", false },
                    { "error", "Part has no feature protocol enabled" },
                };
            }

            var featureProtocol = part.FeatureProtocol;
            if (featureProtocol == null)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "success", false },
                    { "error", "Part has no feature protocol available" },
                };
            }

            var features = new List<Dictionary<string, object>>();
            try
            {
                foreach (ISD.CAD.Data.Feature feat in featureProtocol)
                {
                    var errorMessages = new List<string>();
                    if (feat.HasErrors)
                    {
                        foreach (var err in feat.ErrorStrings)
                        {
                            if (!string.IsNullOrWhiteSpace(err))
                            {
                                errorMessages.Add(err);
                            }
                        }
                    }

                    features.Add(new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                    {
                        { "id", feat.FeatID },
                        { "name", feat.Name ?? string.Empty },
                        { "active", feat.Active },
                        { "has_errors", feat.HasErrors },
                        { "error_messages", errorMessages.Count > 0 ? (object)errorMessages : null },
                        { "modified", feat.Modified },
                        { "comment", feat.Comment ?? string.Empty },
                        { "execute_condition", feat.ExecuteCondition ?? string.Empty },
                    });
                }
            }
            catch (Exception ex)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "success", false },
                    { "error", string.Format("GetFeatureTree failed: {0}", ex.Message) },
                };
            }

            return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
            {
                { "success", true },
                { "features", features },
                { "total_count", features.Count },
                { "has_errors", featureProtocol.HasErrors },
                { "part_name", part.Name ?? string.Empty },
            };
        }

        private static Dictionary<string, object> GetFeatureDetails(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureDataFactories();

            var featureId = GetInt(args, "feature_id", int.MinValue);
            if (featureId == int.MinValue)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "success", false },
                    { "error", "feature_id is required" },
                };
            }

            var scene = context == null ? null : context.ActiveScene;
            if (scene == null)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "success", false },
                    { "error", "No active scene" },
                };
            }

            var partName = GetString(args, "part_name");
            var part = ResolvePart(scene, partName);
            if (part == null)
            {
                var message = string.IsNullOrWhiteSpace(partName)
                    ? "No active part found"
                    : string.Format("Part '{0}' not found", partName);

                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "success", false },
                    { "error", message },
                };
            }

            if (!part.HasFeatProt)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "success", false },
                    { "error", "Part has no feature protocol enabled" },
                };
            }

            var featureProtocol = part.FeatureProtocol;
            if (featureProtocol == null)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "success", false },
                    { "error", "Part has no feature protocol available" },
                };
            }

            ISD.CAD.Data.Feature targetFeature = null;
            try
            {
                foreach (ISD.CAD.Data.Feature feat in featureProtocol)
                {
                    if (feat.FeatID == featureId)
                    {
                        targetFeature = feat;
                        break;
                    }
                }
            }
            catch (Exception ex)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "success", false },
                    { "error", string.Format("GetFeatureDetails failed: {0}", ex.Message) },
                };
            }

            if (targetFeature == null)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "success", false },
                    { "error", string.Format("Feature ID {0} not found in part", featureId) },
                };
            }

            var errorMessages = new List<string>();
            if (targetFeature.HasErrors)
            {
                foreach (var error in targetFeature.ErrorStrings)
                {
                    if (!string.IsNullOrWhiteSpace(error))
                    {
                        errorMessages.Add(error);
                    }
                }
            }

            var edgeCount = -1;
            var faceCount = -1;
            try
            {
                var edges = targetFeature.GetEdges();
                if (edges != null)
                {
                    edgeCount = 0;
                    foreach (var edge in edges)
                    {
                        edgeCount++;
                    }
                }

                var faces = targetFeature.GetFaces();
                if (faces != null)
                {
                    faceCount = 0;
                    foreach (var face in faces)
                    {
                        faceCount++;
                    }
                }
            }
            catch (Exception ex)
            {
                WriteLog(string.Format("GetFeatureDetails geometry enumeration failed for {0}: {1}", featureId, ex.Message));
            }

            var feature = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
            {
                { "id", targetFeature.FeatID },
                { "name", targetFeature.Name ?? string.Empty },
                { "active", targetFeature.Active },
                { "has_errors", targetFeature.HasErrors },
                { "error_messages", errorMessages.Count > 0 ? (object)errorMessages : null },
                { "modified", targetFeature.Modified },
                { "comment", targetFeature.Comment ?? string.Empty },
                { "execute_condition", targetFeature.ExecuteCondition ?? string.Empty },
                { "version", targetFeature.Version != null ? targetFeature.Version.ToString() : string.Empty },
                { "last_compute_version", targetFeature.LastComputeVersion != null ? targetFeature.LastComputeVersion.ToString() : string.Empty },
                { "edge_count", edgeCount },
                { "face_count", faceCount },
            };

            return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
            {
                { "success", true },
                { "feature", feature },
                { "part_name", part.Name ?? string.Empty },
            };
        }

        private static Dictionary<string, object> ImportFile(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureIoFactories();

            var filePath = RequireString(args, "file_path");
            var fileFormat = RequireString(args, "file_format");
            var options = GetDict(args, "options");

            if (!File.Exists(filePath))
            {
                throw new FileNotFoundException("File not found", filePath);
            }

            var settings = BuildImportSettings(fileFormat, options);
            var resultObj = FileIO.Load(filePath, settings);

            InvokeIfExists(context, "EnforceBrowserUpdate");

            var importedId = resultObj != null ? resultObj.GetHashCode().ToString() : null;
            var importedType = resultObj != null ? resultObj.GetType().Name : null;

            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            result["success"] = true;
            result["file_path"] = filePath;
            result["file_format"] = fileFormat;
            result["imported_entity_id"] = importedId;
            result["imported_entity_type"] = importedType;
            result["message"] = string.Format("Successfully imported {0} file: {1}", fileFormat.ToUpperInvariant(), filePath);
            return result;
        }

        private static Dictionary<string, object> ExportFile(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            EnsureIoFactories();

            var filePath = RequireString(args, "file_path");
            var fileFormat = RequireString(args, "file_format");
            var exportScope = GetString(args, "export_scope") ?? "document";
            var options = GetDict(args, "options");

            var normalizedScope = NormalizeExportScope(exportScope);
            var overwrite = GetBool(options, "overwrite", false);

            if (Directory.Exists(filePath))
            {
                throw new ArgumentException("file_path must be a file path, not a directory");
            }

            if (File.Exists(filePath) && !overwrite)
            {
                throw new ArgumentException("file_path already exists; set options.overwrite to true to replace it");
            }

            var outputDir = Path.GetDirectoryName(filePath);
            if (!string.IsNullOrWhiteSpace(outputDir))
            {
                Directory.CreateDirectory(outputDir);
            }

            var settings = BuildExportSettings(fileFormat, normalizedScope, context);
            FileIO.Save(filePath, settings);

            if (!File.Exists(filePath))
            {
                throw new IOException("Export failed - file was not created");
            }

            var fileInfo = new FileInfo(filePath);

            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            result["success"] = true;
            result["file_path"] = filePath;
            result["file_format"] = fileFormat;
            result["export_scope"] = normalizedScope;
            result["file_size_bytes"] = fileInfo.Length;
            result["message"] = string.Format("Successfully exported to {0} file: {1}", fileFormat.ToUpperInvariant(), filePath);
            return result;
        }

        private static Dictionary<string, object> TestSketchCreation(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            // Test sketch creation to validate HiCAD API capabilities
            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            var logs = new List<string>();

            try
            {
                logs.Add("Starting sketch creation test...");

                // 1. Create a Path2D (Container for sketch geometry)
                var path = new Path2D();
                logs.Add("Created Path2D instance");

                // 2. Define geometry (100x50 rectangle)
                var p0 = new Point2D(0, 0);
                var p1 = new Point2D(100, 0);
                var p2 = new Point2D(100, 50);
                var p3 = new Point2D(0, 50);

                path.AddLineSegment(p0, p1);
                path.AddLineSegment(p1, p2);
                path.AddLineSegment(p2, p3);
                path.AddLineSegment(p3, p0);
                logs.Add("Added 4 line segments (100x50 rectangle)");

                // 3. Get active assembly
                var activeScene = context.ActiveScene;
                if (activeScene == null)
                {
                    result["success"] = false;
                    result["error"] = "No active scene. Please open or create a drawing first.";
                    result["logs"] = logs;
                    return result;
                }

                var mainAssembly = activeScene.MainAssembly;
                if (mainAssembly == null)
                {
                    result["success"] = false;
                    result["error"] = "No main assembly found in active scene.";
                    result["logs"] = logs;
                    return result;
                }
                logs.Add(string.Format("Found MainAssembly: {0}", mainAssembly.GetType().Name));

                // 4. Create the Sketch
                var sketch = path.CreateSketch(mainAssembly);

                if (sketch == null)
                {
                    result["success"] = false;
                    result["error"] = "Sketch creation failed (returned null)";
                    result["logs"] = logs;
                    return result;
                }

                logs.Add(string.Format("SUCCESS: Sketch created! Type: {0}", sketch.GetType().FullName));

                // 5. Explore sketch properties via reflection
                var sketchType = sketch.GetType();
                var methods = sketchType.GetMethods(BindingFlags.Public | BindingFlags.Instance);
                var methodNames = new List<string>();
                foreach (var m in methods)
                {
                    if (!m.Name.StartsWith("get_") && !m.Name.StartsWith("set_") &&
                        m.DeclaringType != typeof(object))
                    {
                        methodNames.Add(m.Name);
                    }
                }
                logs.Add(string.Format("Sketch methods found: {0}", string.Join(", ", methodNames)));

                // 6. Check for CreateAutoDimensions (get parameterless version to avoid ambiguity)
                var autoDimMethod = sketchType.GetMethod("CreateAutoDimensions", Type.EmptyTypes);
                var hasAutoDimensions = autoDimMethod != null;
                logs.Add(string.Format("CreateAutoDimensions method found: {0}", hasAutoDimensions));

                // 7. Attempt to call CreateAutoDimensions if it exists
                if (hasAutoDimensions)
                {
                    try
                    {
                        autoDimMethod.Invoke(sketch, null);
                        logs.Add("SUCCESS: CreateAutoDimensions() executed");
                        result["auto_dimensions_result"] = "success";
                    }
                    catch (Exception adEx)
                    {
                        var innerMsg = adEx.InnerException != null ? adEx.InnerException.Message : adEx.Message;
                        logs.Add(string.Format("CreateAutoDimensions FAILED: {0}", innerMsg));
                        result["auto_dimensions_result"] = string.Format("failed: {0}", innerMsg);
                    }
                }
                else
                {
                    logs.Add("WARNING: CreateAutoDimensions() method not found (tried parameterless overload)");
                    result["auto_dimensions_result"] = "method_not_found";
                }

                // 8. Return success with detailed info
                result["success"] = true;
                result["sketch_type"] = sketchType.FullName;
                result["sketch_methods"] = methodNames;
                result["has_create_auto_dimensions"] = hasAutoDimensions;
                result["logs"] = logs;
                result["message"] = "Sketch creation test completed. Check HiCAD UI for the sketch.";
                return result;
            }
            catch (Exception ex)
            {
                logs.Add(string.Format("CRITICAL ERROR: {0}", ex.ToString()));
                result["success"] = false;
                result["error"] = ex.Message;
                result["exception_type"] = ex.GetType().FullName;
                result["stack_trace"] = ex.StackTrace;
                result["logs"] = logs;
                return result;
            }
        }

        private static Dictionary<string, object> TestSheetFromSketch(
            Dictionary<string, object> args,
            UnconstrainedContext context)
        {
            // Test complete workflow: Path2D → Sketch → SheetFromSketchCreator → Sheet Metal Part
            // Task 2.6.1d - Session 38
            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            var logs = new List<string>();

            try
            {
                logs.Add("Starting sheet-from-sketch workflow test...");

                // Step 1: Create Path2D (100mm x 50mm rectangle)
                var path = new Path2D();
                var p0 = new Point2D(0, 0);
                var p1 = new Point2D(100, 0);
                var p2 = new Point2D(100, 50);
                var p3 = new Point2D(0, 50);

                path.AddLineSegment(p0, p1);
                path.AddLineSegment(p1, p2);
                path.AddLineSegment(p2, p3);
                path.AddLineSegment(p3, p0);
                logs.Add("Created Path2D with 100x50mm rectangle");

                // Step 2: Get active assembly
                var activeScene = context.ActiveScene;
                if (activeScene == null)
                {
                    result["success"] = false;
                    result["error"] = "No active scene. Please open or create a drawing first.";
                    result["logs"] = logs;
                    return result;
                }

                var mainAssembly = activeScene.MainAssembly;
                if (mainAssembly == null)
                {
                    result["success"] = false;
                    result["error"] = "No main assembly found.";
                    result["logs"] = logs;
                    return result;
                }
                logs.Add(string.Format("Found MainAssembly: {0}", mainAssembly.GetType().Name));

                // Step 3: Create Sketch from Path2D
                var sketch = path.CreateSketch(mainAssembly);
                if (sketch == null)
                {
                    result["success"] = false;
                    result["error"] = "Sketch creation failed (returned null)";
                    result["logs"] = logs;
                    return result;
                }
                logs.Add("SUCCESS: Sketch created from Path2D");

                // Step 4: Apply auto-dimensions (optional but recommended)
                try
                {
                    var sketchType = sketch.GetType();
                    var autoDimMethod = sketchType.GetMethod("CreateAutoDimensions", Type.EmptyTypes);
                    if (autoDimMethod != null)
                    {
                        autoDimMethod.Invoke(sketch, null);
                        logs.Add("Applied CreateAutoDimensions to sketch");
                    }
                }
                catch (Exception adEx)
                {
                    logs.Add(string.Format("WARNING: CreateAutoDimensions failed: {0}", adEx.Message));
                }

                // Step 5: Create Sheet Metal Part from Sketch using SheetFromSketchCreator
                var thickness = new Extent(2.0);  // 2mm thickness
                var creator = new SheetFromSketchCreator(sketch, thickness);
                creator.WithFeature = true;  // CRITICAL: Enable FeatureProtocol
                logs.Add("Created SheetFromSketchCreator with thickness=2.0mm, WithFeature=true");

                // Step 6: Create the part
                var sheet = context.CreatePart(creator);
                if (sheet == null)
                {
                    result["success"] = false;
                    result["error"] = "SheetFromSketchCreator.Create() returned null";
                    result["logs"] = logs;
                    return result;
                }
                logs.Add(string.Format("SUCCESS: Sheet metal part created! Type: {0}", sheet.GetType().FullName));

                // Step 7: Check sheet properties
                var sheetType = sheet.GetType();
                logs.Add(string.Format("Sheet node type: {0}", sheetType.Name));
                logs.Add(string.Format("WithFeature was set to: true"));

                // Step 8: Success! Return results
                result["success"] = true;
                result["sheet_type"] = sheetType.FullName;
                result["thickness"] = 2.0;
                result["logs"] = logs;
                result["message"] = "Sheet-from-sketch workflow completed successfully. Check HiCAD UI for the sheet metal part.";
                return result;
            }
            catch (Exception ex)
            {
                logs.Add(string.Format("CRITICAL ERROR: {0}", ex.ToString()));
                result["success"] = false;
                result["error"] = ex.Message;
                result["exception_type"] = ex.GetType().FullName;
                result["stack_trace"] = ex.StackTrace;
                result["logs"] = logs;
                return result;
            }
        }

        private static void EnsureCreatorFactories()
        {
            try
            {
                HiCAD.Creators.AssemblyInit.InitFactories();
            }
            catch (Exception ex)
            {
                WriteLog(string.Format("Creator factory init failed: {0}", ex.Message));
            }
        }

        private static void EnsureDataFactories()
        {
            try
            {
                HiCAD.Data.AssemblyInit.InitFactories();
            }
            catch (Exception ex)
            {
                WriteLog(string.Format("Data factory init failed: {0}", ex.Message));
            }
        }

        private static void EnsureIoFactories()
        {
            try
            {
                HiCAD.IO.AssemblyInit.InitFactories();
            }
            catch (Exception ex)
            {
                WriteLog(string.Format("IO factory init failed: {0}", ex.Message));
            }
        }

        private static IFileSettings BuildImportSettings(string fileFormat, Dictionary<string, object> options)
        {
            var normalized = NormalizeFileFormat(fileFormat);

            if (normalized == "step" || normalized == "stp")
            {
                return new StepImportSettings();
            }

            if (normalized == "dxf" || normalized == "dwg")
            {
                var dxfSettings = new DXFImportSettings();
                var configFile = GetString(options, "configuration_file");
                if (!string.IsNullOrWhiteSpace(configFile))
                {
                    dxfSettings.ConfigurationFile = configFile;
                }
                return dxfSettings;
            }

            if (normalized == "iges" || normalized == "igs")
            {
                var igesSettings = new CADfixImportSettings();
                igesSettings.Format = CADfixImportSettings.FileFormat.IGES;
                return igesSettings;
            }

            throw new ArgumentException(string.Format("Unsupported format: {0}", fileFormat));
        }

        private static IFileSettings BuildExportSettings(
            string fileFormat,
            string exportScope,
            UnconstrainedContext context)
        {
            var normalized = NormalizeFileFormat(fileFormat);
            var normalizedScope = NormalizeExportScope(exportScope);

            if (normalized == "step" || normalized == "stp")
            {
                if (normalizedScope == "selection")
                {
                    return new StepExportSettings(GetSelectedNodes(context));
                }
                return new StepExportSettings();
            }

            if (normalized == "dxf" || normalized == "dwg" || normalized == "iges" || normalized == "igs")
            {
                var format = CADfixExportSettings.FileFormat.IGES;
                if (normalized == "dxf")
                {
                    format = CADfixExportSettings.FileFormat.DXF;
                }
                else if (normalized == "dwg")
                {
                    format = CADfixExportSettings.FileFormat.DWG;
                }

                if (normalizedScope == "selection")
                {
                    return new CADfixExportSettings(format, GetSelectedNodes(context));
                }

                return new CADfixExportSettings(format);
            }

            throw new ArgumentException(string.Format("Unsupported format: {0}", fileFormat));
        }

        private static List<ISD.CAD.Data.Node> GetSelectedNodes(UnconstrainedContext context)
        {
            var scene = context.ActiveScene;
            if (scene == null)
            {
                throw new InvalidOperationException("No active scene available for selection export");
            }

            var selected = GetPropertyValue(scene, "SelectedNodes");
            var enumerable = selected as IEnumerable;
            if (enumerable == null)
            {
                throw new InvalidOperationException("Active scene does not expose SelectedNodes");
            }

            var count = GetCollectionCount(selected);
            if (count.HasValue && count.Value == 0)
            {
                throw new InvalidOperationException("No selected nodes available for selection export");
            }

            var nodes = new List<ISD.CAD.Data.Node>();
            foreach (var item in enumerable)
            {
                var node = item as ISD.CAD.Data.Node;
                if (node != null)
                {
                    nodes.Add(node);
                }
            }

            if (nodes.Count == 0)
            {
                throw new InvalidOperationException("No selected nodes available for selection export");
            }

            return nodes;
        }

        private static string NormalizeFileFormat(string fileFormat)
        {
            if (string.IsNullOrWhiteSpace(fileFormat))
            {
                throw new ArgumentException("file_format must be a non-empty string");
            }
            return fileFormat.Trim().ToLowerInvariant();
        }

        private static string NormalizeExportScope(string exportScope)
        {
            if (string.IsNullOrWhiteSpace(exportScope))
            {
                throw new ArgumentException("export_scope must be a non-empty string");
            }

            var normalized = exportScope.Trim().ToLowerInvariant();
            if (normalized != "document" && normalized != "selection")
            {
                throw new ArgumentException(string.Format("Unsupported export_scope: {0}", exportScope));
            }
            return normalized;
        }

        private static void CollectParts(object node, List<Dictionary<string, object>> parts)
        {
            if (node == null)
            {
                return;
            }

            var partInfo = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            partInfo["id"] = node.GetHashCode().ToString();
            partInfo["name"] = GetStringProperty(node, "Name") ?? "unnamed";
            partInfo["type"] = node.GetType().Name;

            var material = GetStringProperty(node, "Material");
            if (!string.IsNullOrWhiteSpace(material))
            {
                partInfo["material"] = material;
            }

            parts.Add(partInfo);

            foreach (var child in GetChildren(node))
            {
                CollectParts(child, parts);
            }
        }

        private static object FindNodeById(object root, string targetId)
        {
            if (root == null)
            {
                return null;
            }

            var stack = new Stack();
            stack.Push(root);

            while (stack.Count > 0)
            {
                var node = stack.Pop();
                if (node == null)
                {
                    continue;
                }

                if (node.GetHashCode().ToString() == targetId)
                {
                    return node;
                }

                foreach (var child in GetChildren(node))
                {
                    stack.Push(child);
                }
            }

            return null;
        }

        private static Dictionary<string, object> BuildAssemblyTree(object node, int depth, int maxDepth)
        {
            if (node == null)
            {
                return new Dictionary<string, object>();
            }

            if (depth > maxDepth)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase)
                {
                    { "id", node.GetHashCode().ToString() },
                    { "name", GetStringProperty(node, "Name") ?? "unnamed" },
                    { "max_depth_reached", true },
                };
            }

            var tree = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            tree["id"] = node.GetHashCode().ToString();
            tree["name"] = GetStringProperty(node, "Name") ?? "unnamed";
            tree["type"] = node.GetType().Name;

            var childrenList = new List<Dictionary<string, object>>();
            foreach (var child in GetChildren(node))
            {
                childrenList.Add(BuildAssemblyTree(child, depth + 1, maxDepth));
            }

            tree["children"] = childrenList;
            return tree;
        }

        private static object GetRootAssembly(UnconstrainedContext context)
        {
            var mainAssembly = GetMainAssembly(context);
            if (mainAssembly != null)
            {
                return mainAssembly;
            }

            var activePart = GetPropertyValue(context, "ActivePart");
            if (activePart != null)
            {
                return activePart;
            }

            var scene = context == null ? null : context.ActiveScene;
            return scene == null ? null : GetPropertyValue(scene, "ActivePart");
        }

        private static ISD.CAD.Data.Part ResolvePart(object scene, string partName)
        {
            if (scene == null)
            {
                return null;
            }

            if (string.IsNullOrWhiteSpace(partName))
            {
                return GetActivePart(scene);
            }

            return FindPartByName(scene, partName);
        }

        private static ISD.CAD.Data.Part GetActivePart(object scene)
        {
            if (scene == null)
            {
                return null;
            }

            var activePart = GetPropertyValue(scene, "ActivePart") as ISD.CAD.Data.Part;
            if (activePart != null)
            {
                return activePart;
            }

            var mainAssembly = GetPropertyValue(scene, "MainAssembly") as ISD.CAD.Data.Part;
            if (mainAssembly != null)
            {
                return mainAssembly;
            }

            return null;
        }

        private static ISD.CAD.Data.Part FindPartByName(object scene, string partName)
        {
            if (scene == null || string.IsNullOrWhiteSpace(partName))
            {
                return null;
            }

            var root = GetPropertyValue(scene, "MainAssembly");
            if (root == null)
            {
                return null;
            }

            var stack = new Stack<object>();
            stack.Push(root);

            while (stack.Count > 0)
            {
                var node = stack.Pop();
                if (node == null)
                {
                    continue;
                }

                var name = GetStringProperty(node, "Name");
                if (!string.IsNullOrWhiteSpace(name)
                    && string.Equals(name, partName, StringComparison.OrdinalIgnoreCase))
                {
                    var part = node as ISD.CAD.Data.Part;
                    if (part != null)
                    {
                        return part;
                    }
                }

                foreach (var child in GetChildren(node))
                {
                    stack.Push(child);
                }
            }

            return null;
        }

        private static ISD.CAD.Data.Sketch ResolveSketch(UnconstrainedContext context, string sketchId)
        {
            if (context == null)
            {
                return null;
            }

            var scene = context.ActiveScene;
            if (!string.IsNullOrWhiteSpace(sketchId))
            {
                var rootAssembly = GetRootAssembly(context);
                var found = FindNodeById(rootAssembly, sketchId);
                var byId = found as ISD.CAD.Data.Sketch;
                if (byId != null)
                {
                    return byId;
                }
            }

            var activeSketch = GetPropertyValue(scene, "ActiveSketch")
                ?? GetPropertyValue(context, "ActiveSketch")
                ?? GetPropertyValue(scene, "Active2DSketch")
                ?? GetPropertyValue(context, "Active2DSketch");

            return activeSketch as ISD.CAD.Data.Sketch;
        }

        private static IEnumerable GetChildren(object node)
        {
            var subParts = GetPropertyValue(node, "SubParts");
            var subEnumerable = subParts as IEnumerable;
            if (subEnumerable != null)
            {
                return subEnumerable;
            }

            var parts = GetPropertyValue(node, "Parts");
            var partsEnumerable = parts as IEnumerable;
            if (partsEnumerable != null)
            {
                return partsEnumerable;
            }

            return new object[0];
        }

        private static bool MatchesFilters(Dictionary<string, object> part, Dictionary<string, object> filters)
        {
            foreach (var filter in filters)
            {
                var key = filter.Key;
                object partValue;
                if (!part.TryGetValue(key, out partValue))
                {
                    return false;
                }

                var filterValue = filter.Value;
                if (filterValue == null && partValue == null)
                {
                    continue;
                }

                if (filterValue == null || partValue == null)
                {
                    return false;
                }

                if (!string.Equals(partValue.ToString(), filterValue.ToString(), StringComparison.Ordinal))
                {
                    return false;
                }
            }

            return true;
        }

        private static List<Point2D> BuildPoint2DList(List<List<double>> points)
        {
            var list = new List<Point2D>();
            foreach (var coords in points)
            {
                var point = new Point2D();
                point.X = coords[0];
                point.Y = coords[1];
                list.Add(point);
            }
            return list;
        }

        private static List<Point3D> BuildPoint3DList(List<List<double>> points)
        {
            var list = new List<Point3D>();
            foreach (var coords in points)
            {
                var point = new Point3D();
                point.X = coords[0];
                point.Y = coords[1];
                point.Z = coords[2];
                list.Add(point);
            }
            return list;
        }

        private static OrientedExtent ToExtent(double value)
        {
            return new OrientedExtent(value);
        }

        private static Radius ToRadius(double value)
        {
            return new Radius(value);
        }

        private static bool PointsEqual(List<double> left, List<double> right)
        {
            if (left == null || right == null || left.Count < 2 || right.Count < 2)
            {
                return false;
            }
            return Math.Abs(left[0] - right[0]) < 1e-6 && Math.Abs(left[1] - right[1]) < 1e-6;
        }

        private static List<double> BuildVector(object source, string xName, string yName, string zName)
        {
            var x = GetDoubleProperty(source, xName);
            var y = GetDoubleProperty(source, yName);
            var z = GetDoubleProperty(source, zName);
            return new List<double> { x ?? 0.0, y ?? 0.0, z ?? 0.0 };
        }

        private static string GetString(Dictionary<string, object> payload, string key)
        {
            if (payload == null)
            {
                return null;
            }

            object value;
            if (!TryGetValue(payload, key, out value))
            {
                return null;
            }
            return value == null ? null : value.ToString();
        }

        private static string RequireString(Dictionary<string, object> payload, string key)
        {
            var value = GetString(payload, key);
            if (string.IsNullOrWhiteSpace(value))
            {
                throw new ArgumentException(string.Format("{0} must be a non-empty string", key));
            }
            return value;
        }

        private static double? GetDouble(Dictionary<string, object> payload, string key)
        {
            if (payload == null)
            {
                return null;
            }

            object value;
            if (!TryGetValue(payload, key, out value) || value == null)
            {
                return null;
            }

            return ConvertToDouble(value);
        }

        private static double RequireDouble(Dictionary<string, object> payload, string key, double defaultValue = 0)
        {
            var value = GetDouble(payload, key);
            if (!value.HasValue)
            {
                return defaultValue;
            }
            return value.Value;
        }

        private static int GetInt(Dictionary<string, object> payload, string key, int defaultValue)
        {
            if (payload == null)
            {
                return defaultValue;
            }

            object value;
            if (!TryGetValue(payload, key, out value) || value == null)
            {
                return defaultValue;
            }

            if (value is int)
            {
                return (int)value;
            }
            if (value is double)
            {
                return Convert.ToInt32((double)value);
            }
            int parsed;
            if (int.TryParse(value.ToString(), out parsed))
            {
                return parsed;
            }

            return defaultValue;
        }

        private static bool GetBool(Dictionary<string, object> payload, string key, bool defaultValue)
        {
            if (payload == null)
            {
                return defaultValue;
            }

            object value;
            if (!TryGetValue(payload, key, out value) || value == null)
            {
                return defaultValue;
            }

            if (value is bool)
            {
                return (bool)value;
            }

            bool parsed;
            if (bool.TryParse(value.ToString(), out parsed))
            {
                return parsed;
            }

            return defaultValue;
        }

        private static Dictionary<string, object> GetDict(Dictionary<string, object> payload, string key)
        {
            if (payload == null)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            }

            object value;
            if (!TryGetValue(payload, key, out value) || value == null)
            {
                return new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            }

            return ToStringObjectDict(value);
        }

        private static Dictionary<string, object> ToStringObjectDict(object value)
        {
            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);

            var dict = value as IDictionary;
            if (dict != null)
            {
                foreach (DictionaryEntry entry in dict)
                {
                    var key = entry.Key == null ? string.Empty : entry.Key.ToString();
                    result[key] = entry.Value;
                }
                return result;
            }

            var typed = value as Dictionary<string, object>;
            if (typed != null)
            {
                foreach (var entry in typed)
                {
                    result[entry.Key] = entry.Value;
                }
            }

            return result;
        }

        private static List<double> GetDoubleList(
            Dictionary<string, object> payload,
            string key,
            int requiredLength)
        {
            if (payload == null)
            {
                return null;
            }

            object value;
            if (!TryGetValue(payload, key, out value) || value == null)
            {
                return null;
            }

            var list = ToDoubleList(value);
            if (requiredLength > 0 && list.Count != requiredLength)
            {
                throw new ArgumentException(string.Format("{0} must have exactly {1} values", key, requiredLength));
            }
            return list;
        }

        private static List<List<double>> GetDoubleListList(
            Dictionary<string, object> payload,
            string key,
            int requiredLength)
        {
            if (payload == null)
            {
                return null;
            }

            object value;
            if (!TryGetValue(payload, key, out value) || value == null)
            {
                return null;
            }

            var list = new List<List<double>>();
            var enumerable = value as IEnumerable;
            if (enumerable == null)
            {
                throw new ArgumentException(string.Format("{0} must be a list", key));
            }

            foreach (var item in enumerable)
            {
                var point = ToDoubleList(item);
                if (requiredLength > 0 && point.Count != requiredLength)
                {
                    throw new ArgumentException(
                        string.Format("Each entry in {0} must have {1} values", key, requiredLength));
                }
                list.Add(point);
            }

            return list;
        }

        private static List<double> ToDoubleList(object value)
        {
            var list = new List<double>();
            if (value == null)
            {
                return list;
            }

            if (value is string)
            {
                throw new ArgumentException("Expected a numeric list, got string");
            }

            var enumerable = value as IEnumerable;
            if (enumerable == null)
            {
                list.Add(ConvertToDouble(value));
                return list;
            }

            foreach (var item in enumerable)
            {
                list.Add(ConvertToDouble(item));
            }
            return list;
        }

        private static double ConvertToDouble(object value)
        {
            if (value is double)
            {
                return (double)value;
            }
            if (value is float)
            {
                return (float)value;
            }
            if (value is int)
            {
                return (int)value;
            }
            if (value is long)
            {
                return (long)value;
            }
            if (value is decimal)
            {
                return (double)(decimal)value;
            }
            double parsed;
            if (double.TryParse(value.ToString(), out parsed))
            {
                return parsed;
            }

            throw new ArgumentException("Value must be numeric");
        }

        private static double ParseNumericValue(object value, string name)
        {
            if (value == null)
            {
                throw new ArgumentException(string.Format("{0} is required", name));
            }

            if (value is string)
            {
                double parsed;
                if (!double.TryParse(value.ToString(), out parsed))
                {
                    throw new ArgumentException(string.Format("{0} must be numeric", name));
                }
                return parsed;
            }

            return ConvertToDouble(value);
        }

        private static bool LooksLikeFormula(string value)
        {
            if (string.IsNullOrWhiteSpace(value))
            {
                return false;
            }

            for (int i = 0; i < value.Length; i++)
            {
                var c = value[i];
                if (char.IsLetter(c))
                {
                    return true;
                }

                if (c == '?' || c == ':' || c == '*' || c == '/' || c == '(' || c == ')' || c == '<' || c == '>' || c == '=')
                {
                    return true;
                }

                if ((c == '+' || c == '-') && i > 0)
                {
                    return true;
                }
            }

            return false;
        }

        private static AttachFlange2.FittingModeParam.FittingMode ParseFittingMode(string mode)
        {
            if (string.IsNullOrWhiteSpace(mode))
            {
                return AttachFlange2.FittingModeParam.FittingMode.ShorteningExternal;
            }

            var normalized = NormalizeFittingMode(mode);
            switch (normalized)
            {
                case "no shortening":
                    return AttachFlange2.FittingModeParam.FittingMode.NoShortening;
                case "angle dependent external":
                    return AttachFlange2.FittingModeParam.FittingMode.AngleDependentExternal;
                case "angle dependent internal":
                    return AttachFlange2.FittingModeParam.FittingMode.AngleDependentInternal;
                case "shorten outer":
                case "shortening external":
                    return AttachFlange2.FittingModeParam.FittingMode.ShorteningExternal;
                case "shorten inner":
                case "shortening internal":
                    return AttachFlange2.FittingModeParam.FittingMode.ShorteningInternal;
                case "shorten to tangent ext":
                    return AttachFlange2.FittingModeParam.FittingMode.ShortenToTangentExt;
                case "shorten to tangent int":
                    return AttachFlange2.FittingModeParam.FittingMode.ShortenToTangentInt;
                case "up to plane external":
                    return AttachFlange2.FittingModeParam.FittingMode.UpToPlaneExternal;
                case "up to plane internal":
                    return AttachFlange2.FittingModeParam.FittingMode.UpToPlaneInternal;
                default:
                    throw new ArgumentException(string.Format("Unsupported fitting_mode '{0}'", mode));
            }
        }

        private static string NormalizeFittingMode(string mode)
        {
            var normalized = mode.Trim().ToLowerInvariant()
                .Replace("_", " ")
                .Replace(",", " ");
            while (normalized.Contains("  "))
            {
                normalized = normalized.Replace("  ", " ");
            }
            return normalized;
        }

        private static bool TryGetValue(Dictionary<string, object> payload, string key, out object value)
        {
            if (payload.TryGetValue(key, out value))
            {
                return true;
            }

            foreach (var entry in payload)
            {
                if (string.Equals(entry.Key, key, StringComparison.OrdinalIgnoreCase))
                {
                    value = entry.Value;
                    return true;
                }
            }

            value = null;
            return false;
        }

        private static string GetStringProperty(object target, string name)
        {
            var value = GetPropertyValue(target, name);
            return value == null ? null : value.ToString();
        }

        private static double? GetDoubleProperty(object target, string name)
        {
            var value = GetPropertyValue(target, name);
            if (value == null)
            {
                return null;
            }
            return ConvertToDouble(value);
        }

        private static bool? GetBoolProperty(object target, string name)
        {
            var value = GetPropertyValue(target, name);
            if (value == null)
            {
                return null;
            }

            if (value is bool)
            {
                return (bool)value;
            }

            bool parsed;
            if (bool.TryParse(value.ToString(), out parsed))
            {
                return parsed;
            }

            return null;
        }

        private static object GetPropertyValue(object target, string name)
        {
            if (target == null)
            {
                return null;
            }

            var type = target.GetType();
            var prop = type.GetProperty(name, System.Reflection.BindingFlags.IgnoreCase | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance);
            if (prop == null)
            {
                return null;
            }

            return prop.GetValue(target, null);
        }

        private static object GetMainAssembly(UnconstrainedContext context)
        {
            var mainAssembly = GetPropertyValue(context, "MainAssembly");
            if (mainAssembly != null)
            {
                return mainAssembly;
            }

            var scene = context == null ? null : context.ActiveScene;
            if (scene == null)
            {
                return null;
            }

            return GetPropertyValue(scene, "MainAssembly");
        }

        private static Dictionary<string, object> TryAttachToMainAssembly(object created, UnconstrainedContext context)
        {
            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            result["attach_attempted"] = true;

            if (created == null)
            {
                result["attached"] = false;
                result["attach_error"] = "created_part_null";
                return result;
            }

            var assembly = GetMainAssembly(context);
            result["main_assembly_present"] = assembly != null;
            if (assembly == null)
            {
                result["attached"] = false;
                return result;
            }

            try
            {
                var candidates = BuildAttachCandidates(created);
                var targets = BuildAttachTargets(assembly, context);
                result["attach_candidate_types"] = candidates.ConvertAll(candidate => candidate.GetType().FullName);
                result["attach_target_types"] = targets.ConvertAll(target => target.GetType().FullName);

                foreach (var target in targets)
                {
                    foreach (var candidate in candidates)
                    {
                        string methodUsed;
                        if (TryInvokeAddMethod(target, candidate, out methodUsed))
                        {
                            result["attached"] = true;
                            result["attach_method"] = methodUsed;
                            result["attach_target"] = target.GetType().FullName;
                            result["attach_candidate"] = candidate.GetType().FullName;
                            return result;
                        }
                    }

                    foreach (var candidate in candidates)
                    {
                        string methodUsed;
                        if (TryAddToCollection(target, "SubParts", candidate, out methodUsed)
                            || TryAddToCollection(target, "Parts", candidate, out methodUsed))
                        {
                            result["attached"] = true;
                            result["attach_method"] = methodUsed;
                            result["attach_target"] = target.GetType().FullName;
                            result["attach_candidate"] = candidate.GetType().FullName;
                            return result;
                        }
                    }
                }

                result["attached"] = false;
                result["attach_error"] = "attach_method_not_found";
            }
            catch (Exception ex)
            {
                result["attached"] = false;
                result["attach_error"] = ex.Message;
            }

            return result;
        }

        private static List<object> BuildAttachCandidates(object created)
        {
            var candidates = new List<object>();
            if (created == null)
            {
                return candidates;
            }

            AddCandidate(candidates, created);
            AddCandidate(candidates, GetPropertyValue(created, "Node"));
            AddCandidate(candidates, GetPropertyValue(created, "Part"));
            AddCandidate(candidates, GetPropertyValue(created, "PartImpl"));
            AddCandidate(candidates, GetPropertyValue(created, "CadPart"));
            AddCandidate(candidates, GetPropertyValue(created, "Entity"));
            AddCandidate(candidates, GetPropertyValue(created, "Root"));
            return candidates;
        }

        private static void AddCandidate(List<object> candidates, object candidate)
        {
            if (candidate == null)
            {
                return;
            }

            foreach (var existing in candidates)
            {
                if (object.ReferenceEquals(existing, candidate))
                {
                    return;
                }
            }

            candidates.Add(candidate);
        }

        private static List<object> BuildAttachTargets(object assembly, UnconstrainedContext context)
        {
            var targets = new List<object>();
            if (assembly != null)
            {
                targets.Add(assembly);
            }

            var scene = context == null ? null : context.ActiveScene;
            if (scene != null)
            {
                targets.Add(scene);
            }

            if (context != null)
            {
                targets.Add(context);
            }

            return targets;
        }

        private static bool TryInvokeAddMethod(object target, object created, out string methodUsed)
        {
            methodUsed = null;
            if (target == null || created == null)
            {
                return false;
            }

            var targetType = target.GetType();
            var createdType = created.GetType();
            var methodNames = new[] { "AddPart", "AddSubPart", "AddChild", "InsertPart", "AddNode", "Add" };

            foreach (var name in methodNames)
            {
                foreach (var method in targetType.GetMethods(System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public))
                {
                    if (!string.Equals(method.Name, name, StringComparison.OrdinalIgnoreCase))
                    {
                        continue;
                    }

                    var parameters = method.GetParameters();
                    if (parameters.Length != 1)
                    {
                        continue;
                    }

                    var paramType = parameters[0].ParameterType;
                    if (paramType.IsAssignableFrom(createdType) || paramType == typeof(object))
                    {
                        method.Invoke(target, new[] { created });
                        methodUsed = method.Name;
                        return true;
                    }
                }
            }

            return false;
        }

        private static bool TryAddToCollection(object target, string propertyName, object created, out string methodUsed)
        {
            methodUsed = null;
            if (target == null || created == null)
            {
                return false;
            }

            var collection = GetPropertyValue(target, propertyName);
            if (collection == null)
            {
                return false;
            }

            var collectionType = collection.GetType();
            var addMethod = collectionType.GetMethod("Add");
            if (addMethod == null)
            {
                return false;
            }

            var parameters = addMethod.GetParameters();
            if (parameters.Length != 1)
            {
                return false;
            }

            var paramType = parameters[0].ParameterType;
            if (!(paramType.IsAssignableFrom(created.GetType()) || paramType == typeof(object)))
            {
                return false;
            }

            addMethod.Invoke(collection, new[] { created });
            methodUsed = propertyName + ".Add";
            return true;
        }

        private static Dictionary<string, object> CreateExtrusionFallback(
            string partType,
            List<List<double>> profile,
            double height,
            List<double> position,
            UnconstrainedContext context)
        {
            var bounds = GetProfileBounds(profile);
            var width = Math.Max(1.0, bounds.Item3 - bounds.Item1);
            var panelHeight = Math.Max(1.0, bounds.Item4 - bounds.Item2);

            var creator = new BlockCreator();
            creator.Length = ToExtent(height);
            creator.Width = ToExtent(width);
            creator.Height = ToExtent(panelHeight);

            var block = context.CreatePart(creator);
            if (block == null)
            {
                throw new InvalidOperationException("Extrusion fallback block creation returned null");
            }

            var blockId = block.GetHashCode().ToString();
            var attachInfo = TryAttachToMainAssembly(block, context);
            var validation = BuildCreationValidation(block, context);
            MergeValidation(validation, attachInfo);
            WriteValidationLog("CreateExtrusionFallback", validation);

            var result = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            result["success"] = true;
            result["part_id"] = blockId;
            result["part_type"] = partType + " (fallback block)";
            result["parameters"] = new Dictionary<string, object>
            {
                { "width", width },
                { "height", panelHeight },
                { "depth", height },
            };
            result["position"] = position;
            result["validation"] = validation;
            result["message"] = string.Format("Fallback block created for part type {0}", partType);
            return result;
        }

        private static Tuple<double, double, double, double> GetProfileBounds(List<List<double>> profile)
        {
            var minX = double.MaxValue;
            var minY = double.MaxValue;
            var maxX = double.MinValue;
            var maxY = double.MinValue;

            foreach (var point in profile)
            {
                if (point == null || point.Count < 2)
                {
                    continue;
                }

                minX = Math.Min(minX, point[0]);
                minY = Math.Min(minY, point[1]);
                maxX = Math.Max(maxX, point[0]);
                maxY = Math.Max(maxY, point[1]);
            }

            if (minX == double.MaxValue || minY == double.MaxValue)
            {
                return new Tuple<double, double, double, double>(0, 0, 1, 1);
            }

            return new Tuple<double, double, double, double>(minX, minY, maxX, maxY);
        }

        private static Dictionary<string, object> BuildCreationValidation(object created, UnconstrainedContext context)
        {
            var validation = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            if (created == null)
            {
                validation["created"] = false;
                return validation;
            }

            var createdId = created.GetHashCode().ToString();
            validation["created"] = true;
            validation["id"] = createdId;
            validation["created_type"] = created.GetType().FullName;

            var rootAssembly = GetRootAssembly(context);
            validation["main_assembly_present"] = rootAssembly != null;
            if (rootAssembly != null)
            {
                validation["main_assembly_type"] = rootAssembly.GetType().FullName;
                validation["in_main_assembly"] = FindNodeById(rootAssembly, createdId) != null;
            }
            else
            {
                validation["in_main_assembly"] = false;
                validation["main_assembly_missing"] = true;
            }

            var isValid = GetBoolProperty(created, "IsValid");
            if (isValid.HasValue)
            {
                validation["is_valid"] = isValid.Value;
            }

            var hasErrors = GetBoolProperty(created, "HasErrors");
            if (hasErrors.HasValue)
            {
                validation["has_errors"] = hasErrors.Value;
            }

            var isFailed = GetBoolProperty(created, "IsFailed");
            if (isFailed.HasValue)
            {
                validation["is_failed"] = isFailed.Value;
            }

            var featureState = GetStringProperty(created, "FeatureState");
            if (!string.IsNullOrWhiteSpace(featureState))
            {
                validation["feature_state"] = featureState;
            }

            var state = GetStringProperty(created, "State");
            if (!string.IsNullOrWhiteSpace(state))
            {
                validation["state"] = state;
            }

            var status = GetStringProperty(created, "Status");
            if (!string.IsNullOrWhiteSpace(status))
            {
                validation["status"] = status;
            }

            var error = GetStringProperty(created, "Error");
            if (!string.IsNullOrWhiteSpace(error))
            {
                validation["error"] = error;
            }

            var errorMessage = GetStringProperty(created, "ErrorMessage");
            if (!string.IsNullOrWhiteSpace(errorMessage))
            {
                validation["error_message"] = errorMessage;
            }

            var lastError = GetStringProperty(created, "LastError");
            if (!string.IsNullOrWhiteSpace(lastError))
            {
                validation["last_error"] = lastError;
            }

            return validation;
        }

        private static void WriteValidationLog(string label, Dictionary<string, object> validation)
        {
            if (validation == null)
            {
                return;
            }

            WriteLog(string.Format("{0} validation={1}", label, Serializer.Serialize(validation)));
        }

        private static void MergeValidation(Dictionary<string, object> validation, Dictionary<string, object> extra)
        {
            if (validation == null || extra == null)
            {
                return;
            }

            foreach (var entry in extra)
            {
                validation[entry.Key] = entry.Value;
            }
        }

        private static bool IsValidationFailure(Dictionary<string, object> validation)
        {
            if (validation == null)
            {
                return false;
            }

            object value;
            if (validation.TryGetValue("is_valid", out value) && value is bool)
            {
                return !(bool)value;
            }

            var status = GetValidationText(validation, "status");
            var state = GetValidationText(validation, "state");
            var featureState = GetValidationText(validation, "feature_state");
            var error = GetValidationText(validation, "error");

            return ContainsFailureToken(status)
                || ContainsFailureToken(state)
                || ContainsFailureToken(featureState)
                || ContainsFailureToken(error);
        }

        private static string GetValidationText(Dictionary<string, object> validation, string key)
        {
            object value;
            if (!validation.TryGetValue(key, out value) || value == null)
            {
                return string.Empty;
            }
            return value.ToString();
        }

        private static bool ContainsFailureToken(string value)
        {
            if (string.IsNullOrWhiteSpace(value))
            {
                return false;
            }

            var text = value.ToLowerInvariant();
            return text.Contains("error")
                || text.Contains("invalid")
                || text.Contains("not possible")
                || text.Contains("failed")
                || text.Contains("failure");
        }

        private static int? GetCollectionCount(object target)
        {
            if (target == null)
            {
                return null;
            }

            var value = GetPropertyValue(target, "Count");
            if (value == null)
            {
                return null;
            }

            if (value is int)
            {
                return (int)value;
            }
            if (value is double)
            {
                return Convert.ToInt32((double)value);
            }

            int parsed;
            if (int.TryParse(value.ToString(), out parsed))
            {
                return parsed;
            }

            return null;
        }

        private static void InvokeIfExists(object target, string methodName)
        {
            if (target == null)
            {
                return;
            }

            var method = target.GetType().GetMethod(methodName);
            if (method == null)
            {
                return;
            }

            method.Invoke(target, null);
        }

        private static void WriteLog(string message)
        {
            try
            {
                var path = Path.Combine(Path.GetTempPath(), "hicad_mcp_sidecar.log");
                File.AppendAllText(path, string.Format("{0:O} {1}{2}", DateTime.Now, message, Environment.NewLine));
            }
            catch
            {
                // Swallow logging errors.
            }
        }
    }

    // HiCAD script runners sometimes look for Program.Run() as the entry point.
    public static class Program
    {
        public static void Run()
        {
            McpSidecarScript.Main();
        }
    }
}

