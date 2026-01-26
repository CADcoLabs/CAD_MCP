using System;
using System.Collections.Generic;
using ISD.CAD.Data;
using ISD.CAD.Base;
using ISD.Math;
using ISD.BaseTypes;
using ISD.CAD.Contexts;

namespace HiCAD.Prototyping
{
    public class SketchCreationPrototype
    {
        public static void CreateSketchTest(UnconstrainedContext context)
        {
            try
            {
                // 1. Create a Path2D (Container for sketch geometry)
                var path = new Path2D();
                
                // 2. Define geometry (e.g., a 100x50 rectangle)
                var p0 = new Point2D(0, 0);
                var p1 = new Point2D(100, 0);
                var p2 = new Point2D(100, 50);
                var p3 = new Point2D(0, 50);

                path.AddLineSegment(p0, p1);
                path.AddLineSegment(p1, p2);
                path.AddLineSegment(p2, p3);
                path.AddLineSegment(p3, p0);

                // 3. Create the Sketch in the Active Assembly
                // Note: CreateSketch(AssemblyNode parent) is the signature found in reflection
                var activeAssembly = context.ActiveScene.MainAssembly; 
                var sketch = path.CreateSketch(activeAssembly);

                if (sketch == null)
                {
                    Console.WriteLine("Error: Sketch creation failed (returned null).");
                    return;
                }
                
                Console.WriteLine("Success: Sketch created.");

                // 4. Attempt Auto-Dimensioning (Reflection approach to be safe)
                try
                {
                    var method = sketch.GetType().GetMethod("CreateAutoDimensions");
                    if (method != null)
                    {
                        method.Invoke(sketch, null);
                        Console.WriteLine("Success: Auto-Dimensions applied.");
                    }
                    else
                    {
                        Console.WriteLine("Info: CreateAutoDimensions method not found on Sketch type.");
                    }
                }
                catch (Exception ex)
                {
                    Console.WriteLine(string.Format("Warning: Failed to apply auto-dimensions: {0}", ex.Message));
                }

                // 5. Attempt to mark as Auxiliary (Hypothetical)
                // Need to iterate edges/entities of the sketch
                /*
                foreach (var entity in sketch.Entities) // Property name 'Entities' is hypothetical
                {
                    // Check if we can set attributes
                }
                */

            }
            catch (Exception ex)
            {
                Console.WriteLine(string.Format("Critical Error in Sketch Prototype: {0}", ex.ToString()));
            }
        }
    }
}
