# HiCAD API Discovery Report for AI Automation

This report synthesizes findings from analyzing a HiCAD MCP server prototype, local HiCAD API documentation, and the `RickdeM/HicadCommunity` GitHub repository to outline the capabilities of the HiCAD API for potential AI automation.

## 1. Nature of the API

The HiCAD API is a **.NET Assembly-based API**, primarily designed for C# development. This is evidenced by the numerous `.dll` references in the `RDM.HicadCommunity.csproj` file and the C# code structure within that repository.

For Python-based AI automation, the recommended approach is to use **`pythonnet`** (as demonstrated by the provided prototype). `pythonnet` allows seamless interoperability between Python and .NET assemblies, enabling Python scripts to directly call and utilize HiCAD's C# API.

## 2. Key Namespaces/Assemblies

The following .NET assemblies (DLLs) are central to interacting with the HiCAD API, as identified from `RDM.HicadCommunity.csproj`:

*   `HiCAD.Data.dll`
*   `HiCAD.Interface.dll`
*   `ISD.BaseTypes.dll`
*   `ISD.CAD.Base.dll`
*   `ISD.CAD.Contexts.dll`
*   `ISD.CAD.Creators.dll`
*   `ISD.CAD.Data.dll`
*   `ISD.CAD.Interface.dll`
*   `ISD.CAD.IO.dll`
*   `ISD.CAD.Modifiers.dll`
*   `ISD.CAD.PartSrv.dll`
*   `ISD.Core.API.dll`: Contains fundamental geometric and topological elements (e.g., `Edge`, `Face`, `Solid`, `Path`).
*   `ISD.Math.dll`: Provides mathematical types for geometric operations (e.g., `Point3D`, `Vector3D`, `Angle`).
*   `ISD.Scripting.dll`: Crucial for scripting, context management, and application state control.
*   `ISD.Utilities.dll`
*   `Helios.API.dll`: (Implied from `HeliosConnection.cs`) For interaction with Helios PDM.
*   `ISD.PDM.API.dll`: (Implied from `HeliosConnection.cs`) For interaction with PDM systems.

These DLLs are typically found in the HiCAD installation directory (e.g., `HiCAD\exe` and `HiCAD\exe\API`).

## 3. Core API Entry Points

The primary entry point for scripting and interacting with the HiCAD application context is through the `ISD.Scripting` namespace:

*   **`ISD.Scripting.ScriptBase.BaseContext`**: This static property provides access to the active script context, which is often cast to `ISD.CAD.Contexts.UnconstrainedContext`. This `Context` object then serves as the gateway to various HiCAD functionalities.

## 4. Major Functionalities Discovered

The HiCAD API offers a broad range of capabilities crucial for CAD automation:

*   **Application and Scene Management**:
    *   **Connecting/Disconnecting**: Control HiCAD's UI, messages, and redraw (`UIActivate`, `UIDeactivate`, `MessagesActivate`, `MessagesDeactivate`, `RedrawActivate`, `RedrawDeactivate`).
    *   **Scene Operations**: Activate, save, close, and open new or existing drawings (`Activate(Scene)`, `Save(Scene)`, `CloseAllDrawings`, `OpenNewSlot`).
    *   **Configuration Access**: Retrieve paths to catalogs and configuration databases from the Windows Registry (`GetCatalogDirectory`, `GetCfgdbDirectory`, `GetCfgdbFile`).

*   **Geometry Creation and Manipulation (2D/3D)**:
    *   **2D Paths (`SmartPath2D`)**: A fluent API for creating and modifying 2D paths using lines, circles, arcs, and ellipses.
    *   **CAD Element Creation from Paths**: Directly create `CompositeEdge` and `Sketch` objects from defined 2D paths.
    *   **Coordinate System Creation**: Create orthogonal `CoordinateSystem`s from three points (`CreateCoordinateSystemOrthonogal`).
    *   **Geometric Transformations**: Apply rotations and translations (`Rotate`, `Move` overloads) to `Node` and `CoordinateSystem` objects using `Transformation` matrices.
    *   **Core API Elements**: Direct access to fundamental geometric types like `Edge`, `Face`, `Solid`, `Path`, `Point3D`, `Vector3D`, `Angle`, `Radius`.

*   **Object Selection (Interactive)**:
    *   **`SmartSelection`**: Provides an asynchronous, event-driven mechanism for user interaction to select various types of objects (`SelectionType` enumeration) within the HiCAD environment. This is vital for workflows requiring human input.

*   **Data and Attribute Management**:
    *   **Node Properties**: Access and modify generic attributes of `Node` objects (`AttributeSet`, `SetObjectValue`, `GetValue`).
    *   **System Attributes (`SystemAttributes` class)**: A comprehensive list of predefined system attribute keys (e.g., for material, dimensions, BOM relevancy, connection types, DSTV, piping, HELiCON, IFC). This allows fine-grained control over object metadata.
    *   **Product Structure**: Traverse and query the assembly hierarchy (`GetProductStructure`, `GetExternalReferencedNodes`).

*   **Catalog Interaction (`SmartCatalog`)**:
    *   **Querying Catalog Data**: Retrieve table schemas (`GetColumns`), metadata (`GetTableCategory`, `GetTableDisplayName`), and individual records (`GetRow`) or multiple records with filtering (`GetRows`).
    *   **Creating Standard Items**: `StandardItem` for identifying catalog entries.

*   **CAD Data Import**:
    *   **STP/STEP Import**: Import STEP files from file paths or `MemoryStream` (`ImportStp`).
    *   **DXF/DWG Import**: Import DXF/DWG files from file paths or `MemoryStream` (`ImportDxfDwg`), with options for auto-moving to origin and scale independence.

*   **Domain-Specific Functionalities**:
    *   **Sheet Metal**: Specific operations like `ApplyBendingSimulation` and handling of `ConnectingEdge` properties.
    *   **PDM Integration**: (Via `HeliosConnection.cs`) Interaction with Helios PDM system for session management.
    *   **IFC/BIM Support**: Attributes related to IFC data indicate interoperability with BIM workflows.
    *   **DSTV Support**: Attributes for steel construction data exchange.
    *   **Piping Design**: Extensive attributes for piping components.

## 5. Limitations/Caveats

*   **Catalog Modification Risk**: Modifying catalog data programmatically (`SmartCatalog.InsertRow`, `SmartCatalog.UpdateRow`) comes with a strong warning ("ON YOUR OWN RISK, SHOULD ONLY BE DONE BY 1 PERSON"). This implies potential for data integrity issues or conflicts in a collaborative environment.
*   **HiCAD Installation Dependency**: The API relies on HiCAD being installed on the system, as evidenced by the need to reference HiCAD-specific DLLs and access Windows Registry keys for configuration paths.
*   **Asynchronous UI Operations**: Interactive selection (`SmartSelection`) involves asynchronous callbacks and UI thread interaction, which requires careful handling in automation scripts.

## 6. Recommendations for AI Automation

The HiCAD API, particularly when augmented by the `HicadCommunity` library, provides a robust foundation for various AI automation tasks.

**Promising Areas for Automation:**

*   **Generative Design**:
    *   Use `SmartPath2D` to programmatically generate complex 2D profiles.
    *   Leverage `ISD.CAD.Creators` (e.g., `ConnectCrossSections`, `CylinderCreator`, `BeamCreator`) to construct 3D parts and assemblies based on generated parameters.
    *   Automate placement and orientation of components using `Rotate` and `Move` transformations.
*   **Intelligent Assembly**:
    *   Utilize `VariantInstallConnection.Connect` to establish relationships between parts.
    *   Dynamically set and retrieve part attributes (`AttributeSet`, `SystemAttributes`) to configure components within assemblies (e例如, material, dimensions, BOM relevancy).
*   **Design Validation and Analysis**:
    *   Extract geometric information (edges, faces, mass/volume centers) for analysis.
    *   Automate import of external models (STP, DXF/DWG) for integration into larger designs.
*   **Catalog-Driven Design**:
    *   Develop AI agents that can intelligently search and select standard parts from HiCAD catalogs based on design requirements.
    *   (With caution) Automate the creation or update of catalog entries for new standard components.
*   **User-Guided Automation**:
    *   Integrate `SmartSelection` to allow users to interactively guide complex generative or modification processes by selecting specific entities in the HiCAD viewport.
    *   Implement adaptive UI/message feedback using `MessagesActivate`/`Deactivate` and `UIActivate`/`UIDeactivate`.

The explicit availability of classes for creating geometry and nodes, combined with extensive attribute control and the ability to handle user interaction, positions the HiCAD API as a strong candidate for advanced AI-driven design and automation in various engineering disciplines.