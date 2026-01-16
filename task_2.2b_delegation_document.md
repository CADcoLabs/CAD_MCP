# Task 2.2b Delegation Document: Data Tools Implementation

**Assigned To**: GPT-5.2 Codex
**Task ID**: 2.2b (Part 2 of 3)
**Phase**: 2 (MCP Server Development)
**Created**: 2026-01-16
**Delegated By**: Claude Sonnet 4.5
**Estimated Complexity**: Medium-High
**Estimated Duration**: 1.5-2 hours
**Budget**: $15-20

---

## EXECUTIVE SUMMARY

Implement real HiCAD API integration for 3 data query tools. This is Part 2 of the Tool Development phase, building on Task 2.2a's foundation.

**Scope**: Data Tools (3) - query_parts, get_part_properties, traverse_assembly
**Prerequisites**: Task 2.2a complete (geometry tools working, ≥60% coverage)
**Next Task**: Task 2.2c (File Tools + Documentation + Final Coverage)

---

## CRITICAL CONTEXT

### Prerequisites
✅ **Task 2.2a Complete**: Version + Geometry tools implemented with real API
✅ **Coverage Baseline**: ≥60% from Task 2.2a
✅ **HiCAD Running**: Available for live testing
✅ **Patterns Established**: Real API implementation patterns from 2.2a

### Current State
**File**: `hicad_mcp_server/tools/data_tools.py`
**Issue**: All 3 tools have hardcoded sample data fallback (lines 56-87, 144-184, 226-294)

---

## TASK OBJECTIVES

### Primary Goals
1. **Implement Data Tools**: Replace fallback logic with real HiCAD API calls for 3 data tools
2. **Unit Tests**: Create comprehensive unit tests for data_tools
3. **Integration Tests**: Add live HiCAD tests for data queries
4. **Coverage Increase**: Improve from 60% to 75-80%

### Success Criteria
- [ ] All 3 data tools execute real HiCAD operations (no hardcoded sample data)
- [ ] Unit tests created for data_tools (20+ tests)
- [ ] Integration tests demonstrate real data retrieval
- [ ] Test coverage ≥75%
- [ ] Evidence of live HiCAD testing
- [ ] Completion report with API discoveries

---

## IMPLEMENTATION REQUIREMENTS

### Tool 1: `hicad_query_parts(filters)` (30-40 min)

**Current Issue**: Lines 56-87 return hardcoded parts list if `PartQuery` unavailable

**API Research**:
```bash
grep -r "Selection\|PartQuery\|SmartCatalog" rag_data/api_schemas/ISD.CAD.Data.json
```

**Implementation**:
```python
from ISD.CAD.Data import Selection  # Or PartQuery, SmartCatalog - verify actual class
from ISD.Scripting import Session

def operation():
    ctx_mgr = HiCADContextManager(connection_manager)

    try:
        context = ctx_mgr.create_unconstrained_context()
        ctx_mgr.begin_context(context)

        try:
            # Get all parts in active document
            document = Session.ActiveDocument
            parts = Selection.GetAllParts(document)  # Method signature TBD

            # Apply filters if provided
            result_parts = []
            for part in parts:
                # Check if part matches filters
                if filters:
                    matches = True
                    for key, value in filters.items():
                        part_value = getattr(part, key, None)
                        if part_value != value:
                            matches = False
                            break
                    if not matches:
                        continue

                # Convert to dict
                result_parts.append({
                    "id": str(part.GetHashCode()),
                    "name": part.Name if hasattr(part, 'Name') else 'unnamed',
                    "type": part.Type if hasattr(part, 'Type') else 'unknown',
                    "material": part.Material if hasattr(part, 'Material') else 'unknown'
                })

            return {
                "success": True,
                "parts": result_parts,
                "count": len(result_parts),
                "filters_applied": filters or {}
            }

        finally:
            ctx_mgr.end_context()
            ctx_mgr.cleanup_contexts()

    except Exception as e:
        logger.error(f"Error querying parts: {e}")
        raise

return handle_hicad_operation(operation)
```

**Testing**:
```python
def test_query_parts_empty_document():
    """Test querying parts in empty document"""
    result = hicad_query_parts()
    assert result["success"] == True
    assert result["count"] == 0

def test_query_parts_with_filter():
    """Test filtering parts by type"""
    result = hicad_query_parts({"type": "beam"})
    assert result["success"] == True
    assert result["filters_applied"]["type"] == "beam"
    # All returned parts should match filter
    for part in result["parts"]:
        assert part["type"] == "beam"
```

**Validation**:
- No hardcoded parts in response
- Empty document returns count=0
- Filters work correctly

---

### Tool 2: `hicad_get_part_properties(part_id)` (30-40 min)

**Current Issue**: Lines 144-184 return hardcoded properties

**API Research**:
```bash
grep -r "AttributeSet\|Part\|Properties" rag_data/api_schemas/ISD.CAD.Data.json
grep -r "BoundingBox\|Volume\|Mass" rag_data/api_schemas/ISD.CAD.Data.json
```

**Implementation**:
```python
from ISD.CAD.Data import Part, AttributeSet
from ISD.Scripting import Session

def operation():
    ctx_mgr = HiCADContextManager(connection_manager)

    try:
        context = ctx_mgr.create_unconstrained_context()
        ctx_mgr.begin_context(context)

        try:
            # Find part by ID
            # Strategy 1: Iterate through all parts and match GetHashCode()
            document = Session.ActiveDocument
            parts = Selection.GetAllParts(document)

            target_part = None
            for part in parts:
                if str(part.GetHashCode()) == part_id:
                    target_part = part
                    break

            if not target_part:
                raise ValueError(f"Part with ID {part_id} not found")

            # Get properties
            properties = {
                "id": part_id,
                "name": target_part.Name if hasattr(target_part, 'Name') else 'unknown',
                "material": target_part.Material if hasattr(target_part, 'Material') else 'Unknown',
                "volume": target_part.Volume if hasattr(target_part, 'Volume') else 0.0,
                "mass": target_part.Mass if hasattr(target_part, 'Mass') else 0.0
            }

            # Try to get bounding box if available
            if hasattr(target_part, 'BoundingBox'):
                bbox = target_part.BoundingBox
                properties["bounding_box"] = {
                    "min": [bbox.MinX, bbox.MinY, bbox.MinZ],
                    "max": [bbox.MaxX, bbox.MaxY, bbox.MaxZ]
                }

            # Try to get centroid if available
            if hasattr(target_part, 'Centroid'):
                centroid = target_part.Centroid
                properties["centroid"] = [centroid.X, centroid.Y, centroid.Z]

            return {
                "success": True,
                "part_id": part_id,
                "properties": properties,
                "message": f"Retrieved properties for part {part_id}"
            }

        finally:
            ctx_mgr.end_context()
            ctx_mgr.cleanup_contexts()

    except Exception as e:
        logger.error(f"Error getting part properties: {e}")
        raise

return handle_hicad_operation(operation)
```

**Testing**:
```python
def test_get_part_properties_invalid_id():
    """Test error handling for invalid part ID"""
    result = hicad_get_part_properties("invalid_id_12345")
    assert result["success"] == False
    assert "not found" in result.get("error", "").lower()

def test_get_part_properties_valid():
    """Test getting properties for known part"""
    # First create a part
    beam = hicad_create_beam("IPE200", 3000, 200, [0, 0, 0])
    beam_id = beam["beam_id"]

    # Get its properties
    result = hicad_get_part_properties(beam_id)
    assert result["success"] == True
    assert result["properties"]["name"] is not None
```

**Validation**:
- Invalid ID returns error
- Valid ID returns real properties
- Properties contain actual data (not hardcoded values)

---

### Tool 3: `hicad_traverse_assembly(assembly_id, max_depth)` (40-50 min)

**Current Issue**: Lines 226-294 return hardcoded tree structure

**API Research**:
```bash
grep -r "Assembly\|Hierarchy\|Tree" rag_data/api_schemas/ISD.CAD.Data.json
# Reference RickdeM/HicadCommunity WalkingPath class
cat hicad_mcp_server/prototypes/connection_patterns.py | grep -A 20 "assembly"
```

**Implementation**:
```python
from ISD.CAD.Data import Assembly
from ISD.Scripting import Session

def traverse_node(node, current_depth, max_depth):
    """Recursively traverse assembly hierarchy"""
    if current_depth >= max_depth:
        return {
            "id": str(node.GetHashCode()),
            "name": node.Name if hasattr(node, 'Name') else 'unnamed',
            "type": type(node).__name__,
            "max_depth_reached": True
        }

    result = {
        "id": str(node.GetHashCode()),
        "name": node.Name if hasattr(node, 'Name') else 'unnamed',
        "type": type(node).__name__,
        "children": []
    }

    # Get children - property name TBD (Children, GetChildren(), ChildNodes, etc.)
    children = []
    if hasattr(node, 'Children'):
        children = node.Children
    elif hasattr(node, 'GetChildren'):
        children = node.GetChildren()
    elif hasattr(node, 'ChildNodes'):
        children = node.ChildNodes

    for child in children:
        result["children"].append(traverse_node(child, current_depth + 1, max_depth))

    return result

def operation():
    ctx_mgr = HiCADContextManager(connection_manager)

    try:
        context = ctx_mgr.create_unconstrained_context()
        ctx_mgr.begin_context(context)

        try:
            # Get root assembly
            document = Session.ActiveDocument

            if assembly_id:
                # Find specific assembly by ID
                # Implementation TBD based on API discovery
                root = document.RootAssembly  # Fallback to root
            else:
                # Use active/root assembly
                root = document.RootAssembly  # Or document.ActiveAssembly

            # Traverse hierarchy
            structure = traverse_node(root, 0, max_depth)

            return {
                "success": True,
                "assembly_structure": structure,
                "max_depth_used": max_depth,
                "assembly_id": assembly_id or "root_assembly"
            }

        finally:
            ctx_mgr.end_context()
            ctx_mgr.cleanup_contexts()

    except Exception as e:
        logger.error(f"Error traversing assembly: {e}")
        raise

return handle_hicad_operation(operation)
```

**Testing**:
```python
def test_traverse_assembly_max_depth():
    """Test max_depth parameter limits traversal"""
    result = hicad_traverse_assembly(None, max_depth=1)
    assert result["success"] == True
    assert result["max_depth_used"] == 1

    # Check that depth is actually limited
    def count_depth(node, current=0):
        if not node.get("children"):
            return current
        return max(count_depth(child, current + 1) for child in node["children"])

    actual_depth = count_depth(result["assembly_structure"])
    assert actual_depth <= 1

def test_traverse_assembly_structure():
    """Test assembly hierarchy structure"""
    result = hicad_traverse_assembly(None, max_depth=5)
    assert result["success"] == True
    assert "assembly_structure" in result
    assert "id" in result["assembly_structure"]
    assert "children" in result["assembly_structure"]
```

**Validation**:
- Returns real assembly hierarchy (not hardcoded)
- max_depth parameter works correctly
- Handles empty assemblies gracefully

---

## UNIT TESTS (30 minutes)

**Create**: `tests/unit/test_data_tools_unit.py`

```python
"""Unit tests for data tools"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from hicad_mcp_server.tools.data_tools import (
    hicad_query_parts,
    hicad_get_part_properties,
    hicad_traverse_assembly
)

class TestQueryParts:
    def test_empty_filters(self):
        """Test query with no filters returns all parts"""
        # Mock implementation
        pass

    def test_type_filter(self):
        """Test filtering by part type"""
        pass

    def test_material_filter(self):
        """Test filtering by material"""
        pass

    def test_multiple_filters(self):
        """Test combining multiple filters"""
        pass

class TestGetPartProperties:
    def test_invalid_part_id(self):
        """Test error for invalid part ID"""
        pass

    def test_part_not_found(self):
        """Test error when part doesn't exist"""
        pass

    def test_minimal_properties(self):
        """Test part with minimal properties"""
        pass

    def test_full_properties(self):
        """Test part with all properties (bbox, centroid, etc.)"""
        pass

class TestTraverseAssembly:
    def test_max_depth_zero(self):
        """Test max_depth=0 returns only root"""
        pass

    def test_max_depth_limit(self):
        """Test traversal respects max_depth"""
        pass

    def test_empty_assembly(self):
        """Test assembly with no children"""
        pass

    def test_nested_assembly(self):
        """Test deeply nested assembly structure"""
        pass

    def test_circular_reference_protection(self):
        """Test that circular references don't cause infinite loop"""
        pass

# 20+ total tests
```

**Coverage Target**: 75-80% after this task

---

## DELIVERABLES CHECKLIST

- [ ] **Updated `data_tools.py`** - All 3 tools use real HiCAD API (no hardcoded data)
- [ ] **Unit Tests** - `tests/unit/test_data_tools_unit.py` (20+ tests)
- [ ] **Expanded Integration Tests** - Added data query tests to `test_mcp_server.py`
- [ ] **Test Coverage ≥75%** - Verified via pytest --cov
- [ ] **Live HiCAD Evidence** - Logs showing real data queries
- [ ] **API Discoveries** - Document actual classes/methods found
- [ ] **Task Completion Report** - `docs/task_completion_reports/task_2.2b_completion_report.md`

---

## SUCCESS CRITERIA VALIDATION

| Criterion | Target | Verification Method |
|-----------|--------|---------------------|
| Data tools implemented | 3/3 real API | Code review: no hardcoded sample data |
| Unit tests created | 20+ tests | Test file in `tests/unit/` |
| Test coverage | ≥75% | pytest --cov output |
| Live HiCAD testing | All 3 tools | Logs showing real parts, properties, assembly data |
| API documentation | Classes/methods | Completion report documents discoveries |
| Report quality | Template compliance | Honest results, evidence provided |

---

## CRITICAL INSTRUCTIONS

### Environment
```bash
cd C:\Users\barrya\source\repos\CAD_MCP
.venv-worker\Scripts\activate

# Verify Task 2.2a complete
pytest tests/unit/test_version_tools_unit.py -v
pytest tests/unit/test_geometry_tools_unit.py -v

# Run data tools tests
pytest tests/unit/test_data_tools_unit.py -v
pytest tests/integration/test_mcp_server.py -v --cov=hicad_mcp_server
```

### API Discovery Strategy
1. **Schema files**: `ISD.CAD.Data.json` for data access classes
2. **Runtime exploration**: `dir(ISD.CAD.Data)` to list available classes
3. **Property inspection**: `dir(part_object)` to find available properties
4. **Documentation**: Add findings to completion report

### Error Handling
- Invalid part IDs should return `{"success": False, "error": "Part not found"}`
- Empty assemblies should return empty children list (not error)
- Use `handle_hicad_operation` decorator for all tools

---

## HANDOFF TO NEXT TASK

**Next Task**: Task 2.2c (File Tools + Documentation + Final Coverage)

**Required Artifacts**:
1. Updated `data_tools.py` with real API calls
2. Unit tests for data tools (20+ tests)
3. Test coverage ≥75%
4. API discovery documentation

**Special Instructions for Task 2.2c**:
- Will implement file_tools.py (2 tools: import_file, export_file)
- Will create `tool_specifications.md` documentation
- Will achieve final ≥85% coverage target
- Will prepare for Task 2.3 (Qwen-Agent Integration)

---

## TIMELINE & BUDGET

**Estimated Breakdown**:
- Tool 1 (query_parts): 30-40 min
- Tool 2 (get_part_properties): 30-40 min
- Tool 3 (traverse_assembly): 40-50 min
- Unit Tests: 30 min

**Total**: 1.5-2 hours
**Cost**: $15-20

---

**END OF DELEGATION DOCUMENT**

Document version: 1.0
Created: 2026-01-16 by Claude Sonnet 4.5
