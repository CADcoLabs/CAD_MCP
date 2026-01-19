// <debug/>
// <assembly>API/ISD.CAD.Contexts.dll</assembly>
// <assembly>API/ISD.CAD.Data.dll</assembly>
// <assembly>API/ISD.Scripting.dll</assembly>

using System;
using System.IO;
using ISD.Scripting;
using ISD.CAD.Contexts;
using ISD.CAD.Data;

class Script : ScriptBase
{
    [Context(typeof(UnconstrainedContext))]
    public static void Main()
    {
        string outputPath = @"C:\temp\active_scene_probe.txt";
        try
        {
            outputPath = Context.Configuration.GetProductPath("#") + "active_scene_probe.txt";
        }
        catch
        {
        }
        try
        {
            Scene scene = Context.ActiveScene;
            string sceneStatus = scene == null ? "null" : "ok";
            File.WriteAllText(outputPath, $"ActiveScene={sceneStatus}{Environment.NewLine}");
        }
        catch (Exception ex)
        {
            File.WriteAllText(outputPath, $"Exception={ex.GetType().Name}:{ex.Message}{Environment.NewLine}");
        }
    }

    public static UnconstrainedContext Context
    {
        get { return BaseContext as UnconstrainedContext; }
    }
}
