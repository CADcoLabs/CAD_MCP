# Feature Tree Implementation Plan - Task Assignment for Codex GPT-5.2

**Task ID**: 2.5.1 - Feature Tree Access Tools
**Assigned To**: Codex GPT-5.2
**Priority**: HIGH
**Estimated Effort**: 2-3 hours
**Session**: 33
**Date**: 2026-01-23

---

## OBJECTIVE

Implement MCP tools to access and read the HiCAD Feature Tree (construction history) for parts, enabling the Qwen LLM to:
1. List all features in a part with their properties
2. Get detailed information about specific features
3. Diagnose errors in the feature tree
4. Verify successful geometry creation

**Scope**: READ-ONLY operations in Phase 1. Write operations (modify/delete) deferred to Phase 2.

---

## BACKGROUND & CONTEXT

### What is the Feature Tree?
The Feature Tree in HiCAD is the construction history of a part - the sequence of operations (sketches, extrusions, flanges, etc.) that build up the final geometry. Similar to:
- Properties dialog in HiCAD UI
- 3-D Part structure tab
- Feature protocol/history

### Why This Matters
In Session 29, panel creation showed errors in the Feature Tree ("Edge is not adjacent to cover surface"). Having programmatic access would enable:
- Automatic error detection and diagnosis
- Verification of successful operations
- Debugging assistance for users
- Iterative design workflows

### Current State
- Panel creation tool working (Session 29)
- Bend radius fix deployed and tested (Session 33)
- 12 MCP tools operational
- Sidecar communication stable
- Test coverage: 89%+

---

## API RESEARCH SUMMARY

Based on RAG database search (C:\Users\barrya\source\repos\CAD_MCP\rag_data\api_schemas\ISD.CAD.Data.json), the following HiCAD APIs are available:

### Core Classes

#### 1. **ISD.CAD.Data.Part**
**Key Members**:
- `FeatureProtocol` (Property) → Type: `ISD.CAD.Data.FeatureProtocol`
- `HasFeatProt` (Property) → Type: `Boolean` - Check if feature protocol enabled
- `DeleteFeature(int featID)` → Void
- `SwitchOnFeature()` → Boolean - Enable feature protocol
- `SwitchOffFeature()` → Void - Disable feature protocol

#### 2. **ISD.CAD.Data.FeatureProtocol**
**Container for all features in a part. Implements `IEnumerable<ISD.CAD.Data.Feature>`**

**Key Members**:
- `Item[int index]` (Indexer) → Feature
- `Node` (Property) → Node - The part this protocol belongs to
- `HasErrors` (Property) → Boolean - True if any feature has errors
- `Contains(int featureId)` → Boolean
- `Compute()` → Void - Recompute all features
- `ComputeUntil(int featId)` → Void - Compute up to specific feature
- **Can iterate with foreach**: `foreach (Feature feat in protocol)`

#### 3. **ISD.CAD.Data.Feature**
**Individual feature in the construction history**

**Key Properties**:
- `FeatID` (Property) → Int32 - Unique feature ID (read-only)
- `Name` (Property) → String - Feature name like "BaseSheet", "AttachFlange" (read-only)
- `Active` (Property) → Boolean - Is feature active? (read/write)
- `HasErrors` (Property) → Boolean - True if feature has errors (read-only)
- `ErrorStrings` (Property) → IEnumerable<String> - Collection of error messages (read-only)
- `Modified` (Property) → Boolean - True if modified since last computation (read-only)
- `Comment` (Property) → String - Feature comment (read/write)
- `ExecuteCondition` (Property) → String - Conditional formula for feature execution (read/write)
- `Version` (Property) → System.Version - Version that created the feature
- `LastComputeVersion` (Property) → System.Version - Version that last computed the feature
- `Node` (Property) → Node - Node the feature is stored in (read-only)

**Key Methods**:
- `GetEdges()` → IEnumerable<ISD.CAD.Data.Edge> - Edges created by this feature
- `GetFaces()` → IEnumerable<ISD.CAD.Data.Facet> - Faces created by this feature

#### 4. **ISD.CAD.Data.Node**
**Base class for Part and AssemblyNode**

**Feature-Related Members**:
- `FeatureProtocol` (Property) → FeatureProtocol
- `HasFeatProt` (Property) → Boolean
- `Compute()` → Void - Compute feature protocol
- `ComputeTree()` → Void - Compute this node and all sub-nodes
- `Recompute(bool withAssociatedParts, bool withUndo)` → Void

### API Usage Pattern Examples

**Pattern 1: Access Feature Tree**
```csharp
ISD.CAD.Data.Part part = /* get part */;
if (!part.HasFeatProt)
{
    // No feature protocol enabled
    return;
}

ISD.CAD.Data.FeatureProtocol featProt = part.FeatureProtocol;
```

**Pattern 2: Iterate All Features**
```csharp
foreach (ISD.CAD.Data.Feature feat in part.FeatureProtocol)
{
    int id = feat.FeatID;
    string name = feat.Name;
    bool hasErrors = feat.HasErrors;
    // ... process feature
}
```

**Pattern 3: Access Feature Details**
```csharp
ISD.CAD.Data.Feature feature = /* get feature */;
if (feature.HasErrors)
{
    foreach (string error in feature.ErrorStrings)
    {
        Console.WriteLine($"Error: {error}");
    }
}
```

---

## IMPLEMENTATION REQUIREMENTS

### Tools to Implement

#### Tool 1: `hicad_get_feature_tree` (REQUIRED)
**Purpose**: List all features in a part with their properties

**Parameters**:
- `part_name` (string, optional) - Name of the part (defaults to active part)

**Returns** (JSON):
```json
{
  "success": true,
  "features": [
    {
      "id": 1,
      "name": "BaseSheet",
      "active": true,
      "has_errors": false,
      "modified": false,
      "comment": "Main panel body",
      "execute_condition": "1==1"
    },
    {
      "id": 2,
      "name": "AttachFlange",
      "active": true,
      "has_errors": true,
      "error_messages": ["Edge is not adjacent to cover surface"],
      "modified": false,
      "comment": "Left flange",
      "execute_condition": "1==1"
    }
  ],
  "total_count": 2,
  "has_errors": true,
  "part_name": "Panel_001"
}
```

**Error Cases**:
- Part not found: `{"success": false, "error": "Part '{part_name}' not found"}`
- No active part: `{"success": false, "error": "No active part found"}`
- No feature protocol: `{"success": false, "error": "Part has no feature protocol enabled"}`

---

#### Tool 2: `hicad_get_feature_details` (REQUIRED)
**Purpose**: Get detailed information about a specific feature

**Parameters**:
- `feature_id` (int, required) - Feature ID to query
- `part_name` (string, optional) - Name of the part (defaults to active part)

**Returns** (JSON):
```json
{
  "success": true,
  "feature": {
    "id": 2,
    "name": "AttachFlange",
    "active": true,
    "has_errors": true,
    "error_messages": [
      "Edge is not adjacent to cover surface",
      "From semi-finished product"
    ],
    "modified": false,
    "comment": "Left flange",
    "execute_condition": "1==1",
    "version": "17.0.0.0",
    "last_compute_version": "17.0.0.0",
    "edge_count": 12,
    "face_count": 4
  }
}
```

**Error Cases**:
- Feature not found: `{"success": false, "error": "Feature ID {feature_id} not found in part"}`
- Part not found: `{"success": false, "error": "Part '{part_name}' not found"}`
- No feature protocol: `{"success": false, "error": "Part has no feature protocol enabled"}`

---

## IMPLEMENTATION STEPS

### Step 1: Add C# Sidecar Methods

**File**: `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs`

**Location**: Add to existing `McpSidecarAddin` class, after existing methods (after `CreatePanel` method around line 1150)

#### Method 1.1: `GetFeatureTree`
```csharp
public string GetFeatureTree(string partName = null)
{
    try
    {
        var scene = Context.ActiveScene;
        if (scene == null)
            return JsonError("No active scene");

        ISD.CAD.Data.Part part;
        if (string.IsNullOrEmpty(partName))
        {
            part = GetActivePart(scene);
            if (part == null)
                return JsonError("No active part found");
        }
        else
        {
            part = FindPartByName(scene, partName);
            if (part == null)
                return JsonError($"Part '{partName}' not found");
        }

        if (!part.HasFeatProt)
            return JsonError("Part has no feature protocol enabled");

        var featureProtocol = part.FeatureProtocol;
        var features = new List<object>();

        foreach (ISD.CAD.Data.Feature feat in featureProtocol)
        {
            var errorMessages = new List<string>();
            if (feat.HasErrors)
            {
                foreach (string error in feat.ErrorStrings)
                {
                    errorMessages.Add(error);
                }
            }

            features.Add(new
            {
                id = feat.FeatID,
                name = feat.Name ?? "",
                active = feat.Active,
                has_errors = feat.HasErrors,
                error_messages = errorMessages.Count > 0 ? errorMessages.ToArray() : null,
                modified = feat.Modified,
                comment = feat.Comment ?? "",
                execute_condition = feat.ExecuteCondition ?? ""
            });
        }

        return JsonSuccess(new
        {
            features = features,
            total_count = features.Count,
            has_errors = featureProtocol.HasErrors,
            part_name = part.Name
        });
    }
    catch (Exception ex)
    {
        return JsonError($"GetFeatureTree failed: {ex.Message}");
    }
}
```

#### Method 1.2: `GetFeatureDetails`
```csharp
public string GetFeatureDetails(int featureId, string partName = null)
{
    try
    {
        var scene = Context.ActiveScene;
        if (scene == null)
            return JsonError("No active scene");

        ISD.CAD.Data.Part part;
        if (string.IsNullOrEmpty(partName))
        {
            part = GetActivePart(scene);
            if (part == null)
                return JsonError("No active part found");
        }
        else
        {
            part = FindPartByName(scene, partName);
            if (part == null)
                return JsonError($"Part '{partName}' not found");
        }

        if (!part.HasFeatProt)
            return JsonError("Part has no feature protocol enabled");

        var featureProtocol = part.FeatureProtocol;

        // Find the feature with the specified ID
        ISD.CAD.Data.Feature targetFeature = null;
        foreach (ISD.CAD.Data.Feature feat in featureProtocol)
        {
            if (feat.FeatID == featureId)
            {
                targetFeature = feat;
                break;
            }
        }

        if (targetFeature == null)
            return JsonError($"Feature ID {featureId} not found in part");

        // Collect error messages
        var errorMessages = new List<string>();
        if (targetFeature.HasErrors)
        {
            foreach (string error in targetFeature.ErrorStrings)
            {
                errorMessages.Add(error);
            }
        }

        // Count edges and faces (optional - may be slow for complex features)
        int edgeCount = 0;
        int faceCount = 0;
        try
        {
            var edges = targetFeature.GetEdges();
            if (edges != null)
            {
                foreach (var edge in edges)
                {
                    edgeCount++;
                }
            }

            var faces = targetFeature.GetFaces();
            if (faces != null)
            {
                foreach (var face in faces)
                {
                    faceCount++;
                }
            }
        }
        catch
        {
            // Geometry access may fail for some feature types - not critical
            edgeCount = -1;
            faceCount = -1;
        }

        return JsonSuccess(new
        {
            feature = new
            {
                id = targetFeature.FeatID,
                name = targetFeature.Name ?? "",
                active = targetFeature.Active,
                has_errors = targetFeature.HasErrors,
                error_messages = errorMessages.Count > 0 ? errorMessages.ToArray() : null,
                modified = targetFeature.Modified,
                comment = targetFeature.Comment ?? "",
                execute_condition = targetFeature.ExecuteCondition ?? "",
                version = targetFeature.Version?.ToString() ?? "",
                last_compute_version = targetFeature.LastComputeVersion?.ToString() ?? "",
                edge_count = edgeCount,
                face_count = faceCount
            }
        });
    }
    catch (Exception ex)
    {
        return JsonError($"GetFeatureDetails failed: {ex.Message}");
    }
}
```

#### Method 1.3: Helper - `FindPartByName` (if not already exists)
**Check if this method exists in McpSidecarScript.cs. If not, add it:**

```csharp
private ISD.CAD.Data.Part FindPartByName(ISD.CAD.Contexts.IScene scene, string partName)
{
    if (scene.MainAssembly == null)
        return null;

    // Search through all nodes in the assembly
    var nodeEnum = scene.MainAssembly.NodeTree;
    while (nodeEnum.MoveNext())
    {
        var node = nodeEnum.Current;
        if (node is ISD.CAD.Data.Part part && part.Name == partName)
        {
            return part;
        }
    }

    return null;
}
```

**Note**: If `GetActivePart` helper already exists (likely does from CreatePanel), reuse it. If not, add:
```csharp
private ISD.CAD.Data.Part GetActivePart(ISD.CAD.Contexts.IScene scene)
{
    var activePart = scene.ActivePart;
    if (activePart != null)
        return activePart;

    // Fallback: try MainAssembly
    if (scene.MainAssembly != null)
        return scene.MainAssembly as ISD.CAD.Data.Part;

    return null;
}
```

---

### Step 2: Update Router to Handle New Commands

**File**: `hicad_mcp_server/sidecar/router.py`

**Location**: In the `_handle_request` method, add new command cases after existing commands (around line 180)

```python
elif command == "GetFeatureTree":
    part_name = request.get("part_name")
    args = []
    if part_name:
        args.append(part_name)
    result = self._invoke_sidecar_method("GetFeatureTree", args)

elif command == "GetFeatureDetails":
    feature_id = request.get("feature_id")
    part_name = request.get("part_name")
    if feature_id is None:
        return {"success": False, "error": "feature_id is required"}

    args = [feature_id]
    if part_name:
        args.append(part_name)
    result = self._invoke_sidecar_method("GetFeatureDetails", args)
```

---

### Step 3: Create New MCP Tools File

**File**: `hicad_mcp_server/tools/feature_tools.py` (NEW FILE)

```python
"""
Feature Tree Tools for HiCAD MCP Server

Provides read-only access to the HiCAD Feature Tree (construction history) for parts.
Enables querying feature properties, error states, and geometry information.
"""

from typing import Optional
from mcp.server import Server

from ..sidecar.router import SidecarRouter

# Global router instance (set by server.py during initialization)
_router: Optional[SidecarRouter] = None


def set_router(router: SidecarRouter):
    """Set the global router instance."""
    global _router
    _router = router


def _get_router() -> SidecarRouter:
    """Get the global router instance."""
    if _router is None:
        raise RuntimeError("Router not initialized. Call set_router() first.")
    return _router


def register_feature_tools(mcp_server: Server):
    """Register all feature tree tools with the MCP server."""

    @mcp_server.tool()
    async def hicad_get_feature_tree(part_name: Optional[str] = None) -> dict:
        """Get the feature tree (construction history) of a part.

        Lists all features in a part with their properties, including:
        - Feature ID, name, and type
        - Active/inactive status
        - Error states and error messages
        - Comments and execute conditions

        This is essential for:
        - Diagnosing errors in geometry creation
        - Verifying successful operations
        - Understanding the construction sequence
        - Debugging panel creation issues

        Args:
            part_name: Name of the part to query (optional, defaults to active part)

        Returns:
            dict: {
                "success": bool,
                "features": list[dict] - List of features with properties,
                "total_count": int - Total number of features,
                "has_errors": bool - True if any feature has errors,
                "part_name": str - Name of the queried part
            }

        Example:
            # Get feature tree of active part
            result = await hicad_get_feature_tree()
            for feat in result["features"]:
                if feat["has_errors"]:
                    print(f"Feature {feat['name']} has errors: {feat['error_messages']}")
        """
        router = _get_router()
        request = {
            "command": "GetFeatureTree",
            "part_name": part_name
        }
        response = await router.send_request(request)
        return response

    @mcp_server.tool()
    async def hicad_get_feature_details(
        feature_id: int,
        part_name: Optional[str] = None
    ) -> dict:
        """Get detailed information about a specific feature.

        Retrieves comprehensive details about a single feature including:
        - All basic properties (name, active, errors, etc.)
        - Version information
        - Geometry counts (edges, faces created)
        - Full error message list

        Args:
            feature_id: Feature ID to query (from hicad_get_feature_tree)
            part_name: Name of the part (optional, defaults to active part)

        Returns:
            dict: {
                "success": bool,
                "feature": dict - Detailed feature information
            }

        Example:
            # First get feature tree to find IDs
            tree = await hicad_get_feature_tree()

            # Get details for first feature
            details = await hicad_get_feature_details(
                feature_id=tree["features"][0]["id"]
            )
            print(details["feature"]["error_messages"])
        """
        router = _get_router()
        request = {
            "command": "GetFeatureDetails",
            "feature_id": feature_id,
            "part_name": part_name
        }
        response = await router.send_request(request)
        return response
```

---

### Step 4: Register Feature Tools in Server

**File**: `hicad_mcp_server/server.py`

**Location**: In the main initialization section, after existing tool registrations (around line 50-60)

**Add import at top**:
```python
from .tools.feature_tools import register_feature_tools, set_router as set_feature_router
```

**Add registration after other tools**:
```python
# Register feature tree tools
set_feature_router(router)
register_feature_tools(mcp_server)
logger.info("Feature tools registered")
```

---

### Step 5: Update Documentation

#### File: `docs/tool_specifications.md`

**Location**: Add new section after existing tools (after `hicad_create_panel` section)

```markdown
---

## Feature Tree Tools

### hicad_get_feature_tree

**Category**: Data Query
**Purpose**: List all features in a part's construction history
**Status**: Implemented (Session 33)

**Parameters**:
- `part_name` (string, optional) - Name of the part (defaults to active part)

**Returns**:
```json
{
  "success": true,
  "features": [
    {
      "id": 1,
      "name": "BaseSheet",
      "active": true,
      "has_errors": false,
      "error_messages": null,
      "modified": false,
      "comment": "Main panel body",
      "execute_condition": "1==1"
    }
  ],
  "total_count": 1,
  "has_errors": false,
  "part_name": "Panel_001"
}
```

**Use Cases**:
- Diagnose geometry creation errors
- Verify successful panel creation
- List all construction steps
- Check for feature tree errors

**Example**:
```python
# Get feature tree of active part
result = await hicad_get_feature_tree()
if result["has_errors"]:
    print("Part has errors in feature tree")
    for feat in result["features"]:
        if feat["has_errors"]:
            print(f"  {feat['name']}: {feat['error_messages']}")
```

---

### hicad_get_feature_details

**Category**: Data Query
**Purpose**: Get detailed information about a specific feature
**Status**: Implemented (Session 33)

**Parameters**:
- `feature_id` (int, required) - Feature ID from hicad_get_feature_tree
- `part_name` (string, optional) - Name of the part (defaults to active part)

**Returns**:
```json
{
  "success": true,
  "feature": {
    "id": 2,
    "name": "AttachFlange",
    "active": true,
    "has_errors": true,
    "error_messages": ["Edge is not adjacent to cover surface"],
    "modified": false,
    "comment": "Left flange",
    "execute_condition": "1==1",
    "version": "17.0.0.0",
    "last_compute_version": "17.0.0.0",
    "edge_count": 12,
    "face_count": 4
  }
}
```

**Use Cases**:
- Deep-dive into feature errors
- Get geometry statistics
- Check version compatibility

**Example**:
```python
# Get details for feature ID 2
details = await hicad_get_feature_details(feature_id=2)
if details["feature"]["has_errors"]:
    for error in details["feature"]["error_messages"]:
        print(f"Error: {error}")
```
```

---

### Step 6: Update System Prompt

**File**: `qwen_agent_config/system_prompt.txt`

**Location**: Add to the "Available MCP Tools" section (after hicad_create_panel example)

```text
14. hicad_get_feature_tree(part_name=None) - Get feature tree (construction history) of a part
    Example: hicad_get_feature_tree() → Lists all features with IDs, names, errors
    Use for: Diagnosing errors, verifying geometry creation, debugging

15. hicad_get_feature_details(feature_id, part_name=None) - Get detailed info about a feature
    Example: hicad_get_feature_details(feature_id=2) → Full details including error messages
    Use for: Deep error diagnosis, geometry statistics
```

**Update tool count**: Change "You have access to 12 HiCAD tools" → "You have access to 14 HiCAD tools"

---

### Step 7: Create Unit Tests

**File**: `tests/unit/test_feature_tools_unit.py` (NEW FILE)

```python
"""
Unit tests for Feature Tree Tools

Tests the feature tree access functionality without requiring live HiCAD connection.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from hicad_mcp_server.tools.feature_tools import (
    hicad_get_feature_tree,
    hicad_get_feature_details,
    set_router
)


@pytest.fixture
def mock_router():
    """Create a mock SidecarRouter."""
    router = MagicMock()
    router.send_request = AsyncMock()
    return router


@pytest.fixture(autouse=True)
def setup_router(mock_router):
    """Set up the mock router before each test."""
    set_router(mock_router)
    yield
    # Cleanup after test
    set_router(None)


class TestGetFeatureTree:
    """Tests for hicad_get_feature_tree."""

    @pytest.mark.asyncio
    async def test_get_feature_tree_success(self, mock_router):
        """Test successful feature tree retrieval."""
        # Arrange
        expected_response = {
            "success": True,
            "features": [
                {
                    "id": 1,
                    "name": "BaseSheet",
                    "active": True,
                    "has_errors": False,
                    "error_messages": None,
                    "modified": False,
                    "comment": "Main panel",
                    "execute_condition": "1==1"
                }
            ],
            "total_count": 1,
            "has_errors": False,
            "part_name": "Panel_001"
        }
        mock_router.send_request.return_value = expected_response

        # Act
        result = await hicad_get_feature_tree()

        # Assert
        assert result == expected_response
        mock_router.send_request.assert_called_once_with({
            "command": "GetFeatureTree",
            "part_name": None
        })

    @pytest.mark.asyncio
    async def test_get_feature_tree_with_part_name(self, mock_router):
        """Test feature tree retrieval with specific part name."""
        # Arrange
        expected_response = {
            "success": True,
            "features": [],
            "total_count": 0,
            "has_errors": False,
            "part_name": "MyPart"
        }
        mock_router.send_request.return_value = expected_response

        # Act
        result = await hicad_get_feature_tree(part_name="MyPart")

        # Assert
        assert result == expected_response
        mock_router.send_request.assert_called_once_with({
            "command": "GetFeatureTree",
            "part_name": "MyPart"
        })

    @pytest.mark.asyncio
    async def test_get_feature_tree_with_errors(self, mock_router):
        """Test feature tree retrieval when features have errors."""
        # Arrange
        expected_response = {
            "success": True,
            "features": [
                {
                    "id": 1,
                    "name": "BaseSheet",
                    "active": True,
                    "has_errors": False,
                    "error_messages": None,
                    "modified": False,
                    "comment": "",
                    "execute_condition": "1==1"
                },
                {
                    "id": 2,
                    "name": "AttachFlange",
                    "active": True,
                    "has_errors": True,
                    "error_messages": ["Edge is not adjacent to cover surface"],
                    "modified": False,
                    "comment": "Left flange",
                    "execute_condition": "1==1"
                }
            ],
            "total_count": 2,
            "has_errors": True,
            "part_name": "Panel_001"
        }
        mock_router.send_request.return_value = expected_response

        # Act
        result = await hicad_get_feature_tree()

        # Assert
        assert result["success"] is True
        assert result["has_errors"] is True
        assert result["total_count"] == 2
        assert len(result["features"]) == 2

        # Check error feature
        error_feat = result["features"][1]
        assert error_feat["has_errors"] is True
        assert len(error_feat["error_messages"]) == 1

    @pytest.mark.asyncio
    async def test_get_feature_tree_no_active_part(self, mock_router):
        """Test feature tree retrieval when no active part."""
        # Arrange
        expected_response = {
            "success": False,
            "error": "No active part found"
        }
        mock_router.send_request.return_value = expected_response

        # Act
        result = await hicad_get_feature_tree()

        # Assert
        assert result["success"] is False
        assert "No active part" in result["error"]

    @pytest.mark.asyncio
    async def test_get_feature_tree_no_feature_protocol(self, mock_router):
        """Test feature tree retrieval when part has no feature protocol."""
        # Arrange
        expected_response = {
            "success": False,
            "error": "Part has no feature protocol enabled"
        }
        mock_router.send_request.return_value = expected_response

        # Act
        result = await hicad_get_feature_tree()

        # Assert
        assert result["success"] is False
        assert "feature protocol" in result["error"]


class TestGetFeatureDetails:
    """Tests for hicad_get_feature_details."""

    @pytest.mark.asyncio
    async def test_get_feature_details_success(self, mock_router):
        """Test successful feature details retrieval."""
        # Arrange
        expected_response = {
            "success": True,
            "feature": {
                "id": 1,
                "name": "BaseSheet",
                "active": True,
                "has_errors": False,
                "error_messages": None,
                "modified": False,
                "comment": "Main panel",
                "execute_condition": "1==1",
                "version": "17.0.0.0",
                "last_compute_version": "17.0.0.0",
                "edge_count": 8,
                "face_count": 6
            }
        }
        mock_router.send_request.return_value = expected_response

        # Act
        result = await hicad_get_feature_details(feature_id=1)

        # Assert
        assert result == expected_response
        mock_router.send_request.assert_called_once_with({
            "command": "GetFeatureDetails",
            "feature_id": 1,
            "part_name": None
        })

    @pytest.mark.asyncio
    async def test_get_feature_details_with_errors(self, mock_router):
        """Test feature details retrieval for feature with errors."""
        # Arrange
        expected_response = {
            "success": True,
            "feature": {
                "id": 2,
                "name": "AttachFlange",
                "active": True,
                "has_errors": True,
                "error_messages": [
                    "Edge is not adjacent to cover surface",
                    "From semi-finished product"
                ],
                "modified": False,
                "comment": "Left flange",
                "execute_condition": "1==1",
                "version": "17.0.0.0",
                "last_compute_version": "17.0.0.0",
                "edge_count": 12,
                "face_count": 4
            }
        }
        mock_router.send_request.return_value = expected_response

        # Act
        result = await hicad_get_feature_details(feature_id=2)

        # Assert
        assert result["success"] is True
        assert result["feature"]["has_errors"] is True
        assert len(result["feature"]["error_messages"]) == 2

    @pytest.mark.asyncio
    async def test_get_feature_details_with_part_name(self, mock_router):
        """Test feature details with specific part name."""
        # Arrange
        expected_response = {
            "success": True,
            "feature": {
                "id": 1,
                "name": "BaseSheet",
                "active": True,
                "has_errors": False,
                "error_messages": None,
                "modified": False,
                "comment": "",
                "execute_condition": "1==1",
                "version": "17.0.0.0",
                "last_compute_version": "17.0.0.0",
                "edge_count": 8,
                "face_count": 6
            }
        }
        mock_router.send_request.return_value = expected_response

        # Act
        result = await hicad_get_feature_details(feature_id=1, part_name="MyPart")

        # Assert
        assert result == expected_response
        mock_router.send_request.assert_called_once_with({
            "command": "GetFeatureDetails",
            "feature_id": 1,
            "part_name": "MyPart"
        })

    @pytest.mark.asyncio
    async def test_get_feature_details_feature_not_found(self, mock_router):
        """Test feature details when feature ID doesn't exist."""
        # Arrange
        expected_response = {
            "success": False,
            "error": "Feature ID 999 not found in part"
        }
        mock_router.send_request.return_value = expected_response

        # Act
        result = await hicad_get_feature_details(feature_id=999)

        # Assert
        assert result["success"] is False
        assert "not found" in result["error"]

    @pytest.mark.asyncio
    async def test_get_feature_details_geometry_unavailable(self, mock_router):
        """Test feature details when geometry counts unavailable."""
        # Arrange
        expected_response = {
            "success": True,
            "feature": {
                "id": 1,
                "name": "BaseSheet",
                "active": True,
                "has_errors": False,
                "error_messages": None,
                "modified": False,
                "comment": "",
                "execute_condition": "1==1",
                "version": "17.0.0.0",
                "last_compute_version": "17.0.0.0",
                "edge_count": -1,  # -1 indicates unavailable
                "face_count": -1
            }
        }
        mock_router.send_request.return_value = expected_response

        # Act
        result = await hicad_get_feature_details(feature_id=1)

        # Assert
        assert result["success"] is True
        assert result["feature"]["edge_count"] == -1
        assert result["feature"]["face_count"] == -1
```

---

### Step 8: Compile and Deploy C# DLL

**Script**: Use existing `compile.bat`

```batch
cd C:\Users\barrya\source\repos\CAD_MCP\hicad_mcp_server\prototypes\sidecar_addin
.\compile.bat
```

**Expected Output**: `McpSidecarScript.dll` (size should increase from 48KB to ~52KB)

**Deployment**:
1. Close HiCAD
2. Copy DLL: `Copy-Item McpSidecarScript.dll C:\HiCAD\Script\Utilities\McpSidecarScript.dll -Force`
3. Unblock: `Unblock-File -Path C:\HiCAD\Script\Utilities\McpSidecarScript.dll`

---

### Step 9: Run Tests

```bash
# Activate virtual environment
.venv-worker\Scripts\activate

# Run feature tools unit tests
pytest tests/unit/test_feature_tools_unit.py -v

# Run all unit tests to ensure no regressions
pytest tests/unit/ -v --cov=hicad_mcp_server --cov-report=html

# Verify coverage remains ≥85%
```

**Expected Results**:
- All 10 new tests pass
- Code coverage ≥85% maintained
- No regressions in existing tests

---

## SUCCESS CRITERIA

### Functional Requirements
- ✅ `hicad_get_feature_tree` returns list of all features with properties
- ✅ `hicad_get_feature_details` returns detailed info for specific feature
- ✅ Error cases handled gracefully (no active part, no feature protocol, feature not found)
- ✅ Error messages from HiCAD correctly captured and returned
- ✅ Works with both active part and named parts

### Technical Requirements
- ✅ C# methods compile without errors
- ✅ All unit tests pass (10 new tests)
- ✅ Code coverage ≥85%
- ✅ No regressions in existing tests
- ✅ DLL deploys successfully to HiCAD

### Documentation Requirements
- ✅ Tool specifications updated
- ✅ System prompt updated (tool count 12→14)
- ✅ API usage patterns documented in this plan

---

## VALIDATION PLAN (For Sonnet 4.5 After Implementation)

After Codex completes implementation, Sonnet 4.5 will validate:

1. **Code Review**:
   - C# methods follow existing patterns (GetActivePart, JsonError, JsonSuccess)
   - Error handling comprehensive
   - Router commands registered correctly
   - Python tools follow async patterns

2. **Test Validation**:
   - Run full test suite
   - Verify coverage ≥85%
   - Check for any test failures

3. **Live Testing** (with HiCAD running):
   - Create a panel via Qwen UI
   - Call `hicad_get_feature_tree()` via Python
   - Verify feature list includes BaseSheet and AttachFlange
   - Check error messages captured correctly
   - Call `hicad_get_feature_details(feature_id=2)` for detailed view

4. **Integration with Qwen**:
   - Test natural language: "Show me the feature tree"
   - Test error diagnosis: "Why does my panel have errors?"
   - Verify Qwen can interpret feature tree data

---

## KNOWN LIMITATIONS & EDGE CASES

1. **Parts Without Feature Protocol**:
   - Some parts may not have feature protocol enabled
   - Handled by checking `HasFeatProt` property
   - Returns clear error message

2. **Geometry Counts May Fail**:
   - `GetEdges()` and `GetFaces()` may throw for some feature types
   - Wrapped in try/catch, returns -1 if unavailable
   - Not critical for primary use case (error diagnosis)

3. **IEnumerable COM Marshaling**:
   - `ErrorStrings` is `IEnumerable<string>` - must use foreach
   - Cannot use `.ToArray()` directly - manual iteration required
   - Pattern established in implementation

4. **Feature ID Uniqueness**:
   - Feature IDs are unique within a part's feature protocol
   - IDs may be reused if feature deleted and new feature created
   - Not an issue for read operations

---

## FILES TO MODIFY/CREATE

### Modified Files (6)
1. `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs` - Add 2 methods + helper
2. `hicad_mcp_server/sidecar/router.py` - Add 2 command cases
3. `hicad_mcp_server/server.py` - Register feature tools
4. `docs/tool_specifications.md` - Add 2 tool specs
5. `qwen_agent_config/system_prompt.txt` - Update tool list (12→14)
6. `SessionHandoff.md` - Update after completion (Sonnet task)

### New Files (2)
7. `hicad_mcp_server/tools/feature_tools.py` - Feature tools module
8. `tests/unit/test_feature_tools_unit.py` - Unit tests

---

## ESTIMATED TIME BREAKDOWN

- **Step 1-2**: C# methods + router (60 min)
- **Step 3-4**: Python tools + registration (30 min)
- **Step 5-6**: Documentation + system prompt (15 min)
- **Step 7**: Unit tests (45 min)
- **Step 8**: Compile + deploy (10 min)
- **Step 9**: Run tests + verify (20 min)

**Total**: ~3 hours

---

## REFERENCE MATERIALS

### API Documentation
- **Location**: `C:\Users\barrya\source\repos\CAD_MCP\rag_data\api_schemas\ISD.CAD.Data.json`
- **Key Classes**: Part (lines 59197-59685), Feature (lines 53237-53600), FeatureProtocol (lines 53602-54015), Node (lines 57022-57915)

### Existing Code Examples
- **CreatePanel method**: `McpSidecarScript.cs` line 1000+
- **Geometry tools**: `hicad_mcp_server/tools/geometry_tools.py`
- **Router pattern**: `hicad_mcp_server/sidecar/router.py`
- **Unit test pattern**: `tests/unit/test_geometry_tools_unit.py`

### Session Context
- **Session 29**: Panel creation working, bend radius errors discovered
- **Session 33**: Bend radius fix deployed, DLL compilation issues resolved
- **Current State**: 12 tools operational, 89% test coverage, sidecar stable

---

## COMPLETION CHECKLIST

Codex GPT-5.2, please check off each item as completed:

- [ ] Step 1: C# methods added to McpSidecarScript.cs (GetFeatureTree, GetFeatureDetails, helpers)
- [ ] Step 2: Router commands registered in router.py
- [ ] Step 3: feature_tools.py created with 2 MCP tools
- [ ] Step 4: Feature tools registered in server.py
- [ ] Step 5: tool_specifications.md updated
- [ ] Step 6: system_prompt.txt updated (tool count 12→14)
- [ ] Step 7: test_feature_tools_unit.py created with 10 tests
- [ ] Step 8: DLL compiled successfully
- [ ] Step 9: All tests pass, coverage ≥85%
- [ ] Final: Create task completion report (see below)

---

## DELIVERABLE: TASK COMPLETION REPORT

Upon completion, create file: `docs/task_completion_reports/task_2.5.1_feature_tree_implementation.md`

**Template**:
```markdown
# Task 2.5.1 - Feature Tree Implementation - Completion Report

**Assigned To**: Codex GPT-5.2
**Completed**: [DATE]
**Session**: 33
**Grade**: [Self-Assessment: A/B/C/D/F]

## Summary
[Brief summary of what was implemented]

## Deliverables
- ✅ GetFeatureTree C# method
- ✅ GetFeatureDetails C# method
- ✅ Router integration
- ✅ Python MCP tools (hicad_get_feature_tree, hicad_get_feature_details)
- ✅ Documentation updated
- ✅ Unit tests (10 tests)
- ✅ DLL compiled and ready for deployment

## Test Results
- Unit tests: X/X passing
- Coverage: X%
- Regressions: None

## Known Issues
[List any issues or limitations discovered]

## Recommendations for Next Session
[Suggestions for Sonnet 4.5 validation or follow-up work]
```

---

**END OF IMPLEMENTATION PLAN**

This plan is complete and ready for execution by Codex GPT-5.2.

---

## NOTES FOR SONNET 4.5 (Post-Implementation)

After Codex completes this task:

1. **Validation**: Review completion report, run tests, verify code quality
2. **Live Testing**: Test with real HiCAD session (panel creation → get feature tree)
3. **Qwen Integration**: Test natural language queries ("show feature tree", "why errors?")
4. **SessionHandoff Update**: Document Session 33 completion
5. **Phase 2 Planning**: If successful, plan write operations (modify_feature, delete_feature)

**Expected Grade**: A (if all tests pass, coverage ≥85%, live testing successful)
