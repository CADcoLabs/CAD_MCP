# HiCAD API Groundwork Report

This report details the findings of a technical investigation into the HiCAD API for the purpose of building an MCP Server.

## PHASE 1: API Discovery

### Key Findings

*   **API Type**: The HiCAD API is a **.NET API**. It is not a COM-based API, although a COM interface may exist for legacy purposes. The primary interaction is through .NET assemblies.
*   **Core Namespaces**:
    *   `HiCAD.Data`
    *   `ISD.CAD.Base`
    *   `ISD.CAD.Contexts`
    *   `ISD.CAD.Data`
    *   `ISD.Scripting`
*   **Application Entry Point**: The main entry point for interacting with the HiCAD application is via `ISD.Scripting.ScriptBase.BaseContext`. This context object provides access to the active scene, configuration, and other core functionalities.
*   **Required DLLs**: The following DLLs are essential for interacting with the API. These would need to be referenced by any application connecting to HiCAD.
    *   `HiCAD.Data.dll`
    *   `HiCAD.Interface.dll`
    *   `ISD.BaseTypes.dll`
    *   `ISD.CAD.Base.dll`
    *   `ISD.CAD.Contexts.dll`
    *   `ISD.CAD.Creators.dll`
    *   `ISD.CAD.Data.dll`
    *   `ISD.CAD.Interface.dll`
    *   `ISD.Core.API.dll`
    *   `ISD.Scripting.dll`
*   **Execution Environment**: It is likely that HiCAD must be running to connect to the API. It is unclear if a "headless" mode is available. The API seems geared towards in-process scripting and automation.

## PHASE 2: Data Structure Analysis

### Critical C# Classes for Reflection

Based on the analysis of the `RickdeM/HicadCommunity` repository and conceptual examples, the following are the most critical classes for generating JSON schemas and understanding the data model:

1.  **`ISD.CAD.Data.Node`**: The fundamental object in the HiCAD scene graph. It represents all entities, such as parts and assemblies. Key properties include `SubNodes` for traversing the hierarchy and `AttributeSet` for metadata.
2.  **`ISD.CAD.Data.AttributeSet`**: A collection of attributes for a `Node`. This is used to store and retrieve all metadata, including custom user attributes. The `GetValue<T>(string name)` method is the primary way to access attribute values.
3.  **`ISD.Scripting.ScriptBase`**: Provides the static `BaseContext` property, which is the main entry point to the API.
4.  **`HiCAD.Data.Scene`**: Represents the active drawing or model. It contains the collection of all nodes in the model.
5.  **`ISD.CAD.Creators.*`**: This namespace likely contains factory classes for creating new geometry. For example, a hypothetical `ISD.CAD.Creators.BeamFactory` or similar would be used to create beams and other steel construction elements.

### Code Examples

*   **Traversing the Product Structure**: The `HicadCommunity` library provides a `GetProductStructure` extension method that recursively traverses the `Node.SubNodes` collection.
*   **Reading User Attributes**: Attributes are read using the `AttributeSet.GetValue<T>(string name)` method on a `Node`'s `AttributeSet` property.
*   **Creating a Beam**: No concrete code example was found. Conceptually, it would involve:
    1.  Getting a creator or factory object from the context.
    2.  Defining the beam's geometry (start point, end point).
    3.  Calling a method like `CreateBeam(start, end, profile, material)`.

## PHASE 3: Output Synthesis

### 1. Connection Method

The recommended connection method for a Python-based MCP Server is **`pythonnet`**.

Since the HiCAD API is a .NET API, `pythonnet` will allow you to load the necessary HiCAD DLLs directly into your Python process and call the API methods. `comtypes` is not suitable as the primary API is not COM-based.

### 2. Boilerplate "Hello World" Snippet

This C# code provides a minimal example of how to connect to a running HiCAD instance and retrieve its version. This code assumes it is being run in a context where the HiCAD assemblies are referenced.

```csharp
using System;
using ISD.Scripting;
using ISD.BaseTypes;

public class HiCADHelloWorld
{
    public static void Main(string[] args)
    {
        try
        {
            // The ScriptBase class provides the entry point to the HiCAD API.
            // This assumes that HiCAD is running and the script is executed
            // in a context that is connected to the HiCAD process.
            UnconstrainedContext hicadContext = ScriptBase.BaseContext as UnconstrainedContext;

            if (hicadContext != null)
            {
                // Retrieve the HiCAD version information.
                // The exact property name might differ, this is based on common API patterns.
                // VersionInfo versionInfo = hicadContext.Application.Version;
                // For the purpose of this example, we will assume a property exists on the context
                // or a related object that exposes the version string.
                // A more realistic approach would be to explore the context object's properties
                // through reflection.

                // Let's assume we can get the version from the configuration
                string version = hicadContext.Configuration.GetProductVersionString();

                Console.WriteLine($"Successfully connected to HiCAD.");
                Console.WriteLine($"HiCAD Version: {version}");
            }
            else
            {
                Console.WriteLine("Failed to get HiCAD context. Is HiCAD running and is the script correctly integrated?");
            }
        }
        catch (Exception ex)
        {
            Console.WriteLine($"An error occurred: {ex.Message}");
        }
    }
}
```
