// Sheet-from-Sketch API Prototype
// Task 2.6.1d - Session 38
// Tests SheetFromSketchCreator with both Path and Sketch inputs

using System;
using ISD.CAD.Data;
using ISD.CAD.SheetMetal;
using ISD.CAD.Contexts;
using ISD.BaseTypes;
using ISD.Math;

namespace HiCAD.Prototyping
{
    /// <summary>
    /// Prototype for testing SheetFromSketchCreator API.
    /// Validates both Path2D and Sketch constructor overloads.
    /// </summary>
    public class SheetFromSketchPrototype
    {
        /// <summary>
        /// Creates a sheet metal part from an existing Sketch node.
        /// This is the target workflow for Task 2.6.1.
        /// </summary>
        /// <param name="context">HiCAD context (use UnconstrainedContext.GetContext())</param>
        /// <param name="sketch">Existing Sketch node from Path2D.CreateSketch()</param>
        /// <param name="thickness">Sheet thickness in mm</param>
        /// <returns>The created sheet metal Node</returns>
        public static Node CreateSheetFromExistingSketch(
            UnconstrainedContext context,
            Sketch sketch,
            double thickness)
        {
            // Validate inputs
            if (sketch == null)
                throw new ArgumentNullException(nameof(sketch));
            if (thickness <= 0)
                throw new ArgumentException("Thickness must be positive", nameof(thickness));

            // Create the SheetFromSketchCreator with Sketch overload
            var creator = new SheetFromSketchCreator(sketch, new Extent(thickness));

            // Enable FeatureProtocol (default is true, but explicit for clarity)
            creator.WithFeature = true;

            // Create the part
            var sheet = context.CreatePart(creator);

            return sheet;
        }

        /// <summary>
        /// Creates a sheet metal part directly from a Path2D.
        /// Simpler workflow - no explicit Sketch node needed.
        /// </summary>
        /// <param name="context">HiCAD context</param>
        /// <param name="width">Rectangle width in mm</param>
        /// <param name="height">Rectangle height in mm</param>
        /// <param name="thickness">Sheet thickness in mm</param>
        /// <returns>The created sheet metal Node</returns>
        public static Node CreateSheetFromPath(
            UnconstrainedContext context,
            double width,
            double height,
            double thickness)
        {
            // Validate inputs
            if (width <= 0)
                throw new ArgumentException("Width must be positive", nameof(width));
            if (height <= 0)
                throw new ArgumentException("Height must be positive", nameof(height));
            if (thickness <= 0)
                throw new ArgumentException("Thickness must be positive", nameof(thickness));

            // Create a closed rectangular path
            var path = new Path2D();
            path.AddLineSegment(new Point2D(0, 0), new Point2D(width, 0));
            path.AddLineSegment(new Point2D(width, height));
            path.AddLineSegment(new Point2D(0, height));
            path.AddClosingSegment();

            // Create the sheet directly from path
            var creator = new SheetFromSketchCreator(path, new Extent(thickness));
            creator.WithFeature = true;

            return context.CreatePart(creator);
        }

        /// <summary>
        /// Creates a sheet from a custom polygon path.
        /// Demonstrates non-rectangular geometry (5-sided Super Panel).
        /// </summary>
        /// <param name="context">HiCAD context</param>
        /// <param name="points">Polygon vertices (must be coplanar, closed automatically)</param>
        /// <param name="thickness">Sheet thickness in mm</param>
        /// <returns>The created sheet metal Node</returns>
        public static Node CreateSheetFromPolygon(
            UnconstrainedContext context,
            Point2D[] points,
            double thickness)
        {
            if (points == null || points.Length < 3)
                throw new ArgumentException("Need at least 3 points for a polygon", nameof(points));
            if (thickness <= 0)
                throw new ArgumentException("Thickness must be positive", nameof(thickness));

            // Build path from points
            var path = new Path2D();
            path.AddLineSegment(points[0], points[1]);
            for (int i = 2; i < points.Length; i++)
            {
                path.AddLineSegment(points[i]);
            }
            path.AddClosingSegment();

            // Create sheet
            var creator = new SheetFromSketchCreator(path, new Extent(thickness));
            creator.WithFeature = true;

            return context.CreatePart(creator);
        }

        /// <summary>
        /// Complete workflow test: Path → Sketch → Sheet → Verify FeatureProtocol.
        /// This is the end-to-end validation for Task 2.6.1d.
        /// </summary>
        public static bool TestCompleteWorkflow(out string errorMessage)
        {
            errorMessage = null;

            try
            {
                // Get context and main assembly
                var context = UnconstrainedContext.GetContext();
                var assy = context.MainAssembly;

                if (assy == null)
                {
                    errorMessage = "No MainAssembly found";
                    return false;
                }

                // Step 1: Create Path2D (100mm x 50mm rectangle)
                var path = new Path2D();
                path.AddLineSegment(new Point2D(0, 0), new Point2D(100, 0));
                path.AddLineSegment(new Point2D(100, 50));
                path.AddLineSegment(new Point2D(0, 50));
                path.AddClosingSegment();

                // Step 2: Create Sketch from Path (Task 2.6.1b validated this works)
                var sketch = path.CreateSketch(assy);
                if (sketch == null)
                {
                    errorMessage = "Path.CreateSketch() returned null";
                    return false;
                }

                // Step 3: Apply auto-dimensions (optional but recommended)
                sketch.CreateAutoDimensions();

                // Step 4: Convert Sketch to Sheet Metal Part
                var creator = new SheetFromSketchCreator(sketch, new Extent(2.0));
                creator.WithFeature = true;

                var sheet = context.CreatePart(creator);
                if (sheet == null)
                {
                    errorMessage = "SheetFromSketchCreator.Create() returned null";
                    return false;
                }

                // Step 5: Verify FeatureProtocol is enabled
                var featureProtocol = sheet as ISD.CAD.Features.IFeatureProtocol;
                if (featureProtocol == null)
                {
                    errorMessage = "Created sheet does not implement IFeatureProtocol (WithFeature may be false)";
                    return false;
                }

                // Success!
                return true;
            }
            catch (Exception ex)
            {
                errorMessage = $"Exception: {ex.Message}";
                return false;
            }
        }
    }
}
