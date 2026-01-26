using System;
using System.Reflection;
using System.Linq;
using System.IO;
using System.Collections.Generic;

public class ApiExplorer
{
    public static void Main()
    {
        string apiPath = @"C:\HiCAD\exe\API";
        
        // Explicitly load core DLLs in dependency order
        string[] coreDlls = new string[] {
            Path.Combine(apiPath, "ISD.Math.dll"),
            Path.Combine(apiPath, "ISD.TopGeom.Topology.dll"),
            Path.Combine(apiPath, "ISD.TopGeom.Geometry.dll"),
            Path.Combine(apiPath, "ISD.Core.API.dll"), 
            Path.Combine(apiPath, "ISD.BaseTypes.dll"),
            Path.Combine(apiPath, "ISD.CAD.Base.dll"),
            Path.Combine(apiPath, "ISD.CAD.Data.dll"),
            Path.Combine(apiPath, "ISD.CAD.Creators.dll")
        };

        var loadedAssemblies = new List<Assembly>();

        foreach (var dll in coreDlls)
        {
             try
            {
                if (File.Exists(dll))
                {
                    loadedAssemblies.Add(Assembly.LoadFrom(dll));
                    Console.WriteLine(string.Format("Loaded Core: {0}", Path.GetFileName(dll)));
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine(string.Format("Failed to load {0}: {1}", Path.GetFileName(dll), ex.Message));
            }
        }

        try
        {
            Console.WriteLine("\n=== Searching for 'Sketch' Type ===");
            Type sketchType = null;
            foreach(var asm in loadedAssemblies)
            {
                try 
                {
                    var types = asm.GetTypes();
                    var sketch = types.FirstOrDefault(t => t.Name == "Sketch");
                    if (sketch != null) 
                    {
                        Console.WriteLine(string.Format("FOUND SKETCH: {0} in {1}", sketch.FullName, asm.GetName().Name));
                        sketchType = sketch;
                    }
                }
                catch (ReflectionTypeLoadException rtle)
                {
                    Console.WriteLine(string.Format("Error loading types from {0}", asm.GetName().Name));
                    foreach(var err in rtle.LoaderExceptions)
                    {
                        Console.WriteLine(string.Format(" - {0}", err.Message));
                    }
                }
            }

            if (sketchType != null)
            {
                Console.WriteLine(string.Format("\n=== Methods of {0} ===", sketchType.FullName));
                foreach (var method in sketchType.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.FlattenHierarchy))
                {
                    Console.WriteLine(method.Name);
                }
            }

            Console.WriteLine("\n=== Searching for 'CreateSketch' Methods ===");
             foreach(var asm in loadedAssemblies)
            {
                try 
                {
                    var types = asm.GetTypes();
                    foreach(var t in types)
                    {
                        var methods = t.GetMethods().Where(m => m.Name == "CreateSketch");
                        foreach(var m in methods)
                        {
                             Console.WriteLine(string.Format("Found CreateSketch in {0}.{1}", t.FullName, m.Name));
                        }
                    }
                }
                catch {}
            }
            
             Console.WriteLine("\n=== Searching for 'CreateAutoDimensions' ===");
             foreach(var asm in loadedAssemblies)
            {
                try 
                {
                    var types = asm.GetTypes();
                    foreach(var t in types)
                    {
                        var methods = t.GetMethods().Where(m => m.Name == "CreateAutoDimensions");
                        foreach(var m in methods)
                        {
                             Console.WriteLine(string.Format("Found CreateAutoDimensions in {0}.{1}", t.FullName, m.Name));
                        }
                    }
                }
                catch {}
            }
            
            // Search for Path2D in ISD.CAD.Data
             Type path2DType = null;
            foreach(var asm in loadedAssemblies)
            {
                path2DType = asm.GetType("ISD.CAD.Data.Path2D");
                if (path2DType != null) 
                {
                    Console.WriteLine(string.Format("\nFound Path2D: {0}", path2DType.FullName));
                    break;
                }
            }

             if (path2DType != null)
            {
                Console.WriteLine("\n=== Path2D Methods (Selected) ===");
                foreach (var method in path2DType.GetMethods(BindingFlags.Public | BindingFlags.Instance).Where(m => m.Name.Contains("Sketch") || m.Name.Contains("Create")))
                {
                    Console.WriteLine(method.Name);
                }
            }


        }
        catch (Exception ex)
        {
            Console.WriteLine(string.Format("Reflection Error: {0}", ex));
        }
    }
}