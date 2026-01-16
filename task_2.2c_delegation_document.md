# Task 2.2c Delegation Document: File Tools + Documentation + Final Coverage

**Assigned To**: GPT-5.2 Codex
**Task ID**: 2.2c (Part 3 of 3 - FINAL)
**Phase**: 2 (MCP Server Development)
**Created**: 2026-01-16
**Delegated By**: Claude Sonnet 4.5
**Estimated Complexity**: Medium
**Estimated Duration**: 1-1.5 hours
**Budget**: $10-15

---

## EXECUTIVE SUMMARY

Complete the Tool Development phase by implementing file I/O tools, creating comprehensive documentation, and achieving ≥85% test coverage. This is the FINAL part of Task 2.2.

**Scope**: File Tools (2) + Tool Specifications Documentation + Final Coverage Push
**Prerequisites**: Tasks 2.2a and 2.2b complete (9 tools working, ≥75% coverage)
**Outcome**: All 11 tools functional, documented, and ready for Qwen-Agent integration

---

## CRITICAL CONTEXT

### Prerequisites
✅ **Task 2.2a Complete**: Version + Geometry tools (6 tools, ≥60% coverage)
✅ **Task 2.2b Complete**: Data tools (3 tools, ≥75% coverage)
✅ **Coverage Baseline**: ≥75% from previous tasks
✅ **HiCAD Running**: Available for final validation

### Current State
**File**: `hicad_mcp_server/tools/file_tools.py`
**Issue**: Both tools return "simulated" results if ISD.CAD.IO unavailable (lines 52-91, 127-165)

---

## TASK OBJECTIVES

### Primary Goals
1. **Implement File Tools**: Replace simulation logic with real HiCAD API for 2 file tools
2. **Create Tool Specifications**: Document all 11 tools with real API examples
3. **Final Coverage Push**: Achieve ≥85% test coverage
4. **Validation**: Comprehensive evidence of all tools working

### Success Criteria
- [ ] Both file tools execute real HiCAD operations
- [ ] `docs/tool_specifications.md` documents all 11 tools
- [ ] Test coverage ≥85%
- [ ] All 11 tools have integration test evidence
- [ ] Completion report summarizes entire Task 2.2 (2.2a + 2.2b + 2.2c)

---

## IMPLEMENTATION REQUIREMENTS

### Tool 1: `hicad_import_file(file_path, file_format, options)` (20-30 min)

**Current Issue**: Lines 52-91 return simulated import result

**API Research**:
```bash
grep -r "Import\|Importer" rag_data/api_schemas/ISD.CAD.IO.json
grep -r "STEP\|DXF\|DWG" rag_data/api_schemas/ISD.CAD.IO.json
```

**Implementation**:
```python
from ISD.CAD.IO import Importer  # Or ImportStep, ImportDXF - verify
from ISD.Scripting import Session

def operation():
    ctx_mgr = HiCADContextManager(connection_manager)

    try:
        context = ctx_mgr.create_unconstrained_context()
        ctx_mgr.begin_context(context)

        try:
            # Validate file exists
            import os
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")

            # Get importer
            importer = Importer()  # Or specific importer class

            # Import based on format
            if file_format.lower() in ['step', 'stp']:
                result = importer.ImportSTEP(file_path)
            elif file_format.lower() == 'dxf':
                result = importer.ImportDXF(file_path)
            elif file_format.lower() == 'dwg':
                result = importer.ImportDWG(file_path)
            else:
                raise ValueError(f"Unsupported format: {file_format}")

            # Get imported entity count if available
            entity_count = result.EntityCount if hasattr(result, 'EntityCount') else 'unknown'

            return {
                "success": True,
                "file_path": file_path,
                "file_format": file_format,
                "imported_entities": entity_count,
                "message": f"Successfully imported {file_format.upper()} file"
            }

        finally:
            ctx_mgr.end_context()
            ctx_mgr.cleanup_contexts()

    except Exception as e:
        logger.error(f"Error importing file: {e}")
        raise

return handle_hicad_operation(operation)
```

**Testing**:
```python
def test_import_file_not_found():
    """Test error handling for non-existent file"""
    result = hicad_import_file("C:\\nonexistent.step", "step")
    assert result["success"] == False
    assert "not found" in result.get("error", "").lower()

def test_import_file_unsupported_format():
    """Test error for unsupported format"""
    result = hicad_import_file("test.obj", "obj")
    assert result["success"] == False
    assert "unsupported" in result.get("error", "").lower()
```

**Validation**:
- File path validation works
- No "simulated" in results
- Actual import executes (if test file available)

---

### Tool 2: `hicad_export_file(file_path, file_format, export_scope, options)` (20-30 min)

**Current Issue**: Lines 127-165 return simulated export result

**Implementation**:
```python
from ISD.CAD.IO import Exporter
from ISD.Scripting import Session
import os

def operation():
    ctx_mgr = HiCADContextManager(connection_manager)

    try:
        context = ctx_mgr.create_unconstrained_context()
        ctx_mgr.begin_context(context)

        try:
            # Get exporter
            exporter = Exporter()

            # Get document/selection based on export_scope
            if export_scope == "document":
                source = Session.ActiveDocument
            elif export_scope == "selection":
                source = Session.ActiveSelection  # Or Selection.GetSelected()
            else:
                source = Session.ActiveDocument

            # Export based on format
            if file_format.lower() in ['step', 'stp']:
                exporter.ExportSTEP(file_path, source)
            elif file_format.lower() == 'dxf':
                exporter.ExportDXF(file_path, source)
            elif file_format.lower() == 'dwg':
                exporter.ExportDWG(file_path, source)
            elif file_format.lower() in ['iges', 'igs']:
                exporter.ExportIGES(file_path, source)
            else:
                raise ValueError(f"Unsupported format: {file_format}")

            # Verify file was created
            if not os.path.exists(file_path):
                raise Exception("Export failed - file not created")

            file_size = os.path.getsize(file_path)

            return {
                "success": True,
                "file_path": file_path,
                "file_format": file_format,
                "export_scope": export_scope,
                "file_size_bytes": file_size,
                "message": f"Successfully exported to {file_format.upper()}"
            }

        finally:
            ctx_mgr.end_context()
            ctx_mgr.cleanup_contexts()

    except Exception as e:
        logger.error(f"Error exporting file: {e}")
        raise

return handle_hicad_operation(operation)
```

**Testing**:
```python
def test_export_file_creates_file():
    """Test that export creates actual file"""
    import tempfile
    import os

    temp_file = os.path.join(tempfile.gettempdir(), "test_export.step")

    # Export current document
    result = hicad_export_file(temp_file, "step", "document")

    assert result["success"] == True
    assert os.path.exists(temp_file)
    assert result["file_size_bytes"] > 0

    # Cleanup
    os.remove(temp_file)

def test_export_file_unsupported_format():
    """Test error for unsupported format"""
    result = hicad_export_file("test.fbx", "fbx", "document")
    assert result["success"] == False
```

---

### Unit Tests (15-20 min)

**Create**: `tests/unit/test_file_tools_unit.py`

```python
"""Unit tests for file tools"""
import pytest
import os
import tempfile
from unittest.mock import Mock, patch
from hicad_mcp_server.tools.file_tools import (
    hicad_import_file,
    hicad_export_file
)

class TestImportFile:
    def test_file_not_found(self):
        """Test error for non-existent file"""
        pass

    def test_unsupported_format(self):
        """Test error for unsupported format"""
        pass

    def test_invalid_path(self):
        """Test error for invalid path"""
        pass

class TestExportFile:
    def test_export_creates_file(self):
        """Test that export creates file"""
        pass

    def test_export_file_size(self):
        """Test exported file has content"""
        pass

    def test_unsupported_format(self):
        """Test error for unsupported format"""
        pass

# 10+ total tests
```

---

### Documentation (30-40 min)

**Create**: `docs/tool_specifications.md`

Structure:
```markdown
# HiCAD MCP Tool Specifications

**Version**: 1.0
**Last Updated**: 2026-01-16
**Total Tools**: 11

---

## Table of Contents
1. [Version Tools](#version-tools) (3 tools)
2. [Geometry Tools](#geometry-tools) (3 tools)
3. [Data Tools](#data-tools) (3 tools)
4. [File Tools](#file-tools) (2 tools)

---

## Version Tools

### hicad_get_version
**Category**: Information
**Description**: Returns HiCAD version information and connection status
**API Used**: `ISD.Scripting.Session.Version`
**Requires HiCAD**: No (connection health check)

**Parameters**: None

**Returns**:
```json
{
  "success": true,
  "version": "2025.1.0",
  "api_path": "C:\\HiCAD\\exe\\API",
  "connected": true
}
```

**Example Usage**:
```python
from hicad_mcp_server.tools.version_tools import hicad_get_version

result = hicad_get_version()
print(f"HiCAD Version: {result['version']}")
```

**Error Cases**:
- Connection failure: Returns `success: false` with error message

---

### hicad_get_session_info
**Category**: Information
**Description**: Get HiCAD session state and connection health
**API Used**: `ISD.Scripting.Session`, `connection_manager.health_check()`
**Requires HiCAD**: Yes

**Parameters**: None

**Returns**:
```json
{
  "success": true,
  "connected": true,
  "connection_state": "CONNECTED",
  "health_check": true,
  "active_document": "C:\\Projects\\Model.hic",
  "username": "Engineer1"
}
```

---

### hicad_list_assemblies
**Category**: Information
**Description**: List loaded HiCAD assemblies for debugging
**API Used**: `System.AppDomain.CurrentDomain.GetAssemblies()`
**Requires HiCAD**: Yes

**Parameters**: None

**Returns**:
```json
{
  "success": true,
  "loaded_assemblies": [
    {
      "name": "ISD.Scripting",
      "full_name": "ISD.Scripting, Version=2025.1.0.0",
      "location": "C:\\HiCAD\\exe\\API\\ISD.Scripting.dll"
    },
    ...
  ],
  "total_count": 5
}
```

---

## Geometry Tools

### hicad_create_beam
**Category**: Creation
**Description**: Create a structural beam with specified profile
**API Used**: `ISD.CAD.Creators.ProfileCreator`, `ISD.CAD.Creators.BeamCreator`
**Requires HiCAD**: Yes

**Parameters**:
- `profile` (string, required): Beam profile code (IPE200, HEB300, UNP100)
- `height` (float, required): Beam height in mm
- `width` (float, optional): Beam width in mm (defaults to height * 0.5)
- `position` (list, optional): [x, y, z] coordinates (defaults to [0, 0, 0])

**Returns**:
```json
{
  "success": true,
  "beam_id": "12345678",
  "profile": "IPE200",
  "dimensions": {
    "height": 3000,
    "width": 200
  },
  "position": [0, 0, 0],
  "message": "Successfully created beam with profile IPE200"
}
```

**Example Usage**:
```python
result = hicad_create_beam("IPE200", 3000, 200, [0, 0, 0])
beam_id = result["beam_id"]
```

**Error Cases**:
- Invalid profile: Returns error
- Negative dimensions: Returns error
- HiCAD not connected: Returns error

---

... [Continue for all 11 tools]

---

## API Discoveries (Task 2.2)

### Actual Classes Found
[Document actual HiCAD API classes/methods discovered during implementation]

### Known Limitations
[Document any API limitations or workarounds]

---

**END OF TOOL SPECIFICATIONS**
```

---

### Final Coverage Push (10-15 min)

**Goal**: Achieve ≥85% coverage

**Actions**:
```bash
# Run coverage analysis
pytest tests/ -v --cov=hicad_mcp_server --cov-report=term-missing --cov-report=html

# Identify uncovered lines
# Add targeted tests for:
# - Error handling paths
# - Edge cases
# - Exception branches
```

**Coverage Report Structure**:
```
Name                                      Stmts   Miss  Cover   Missing
-----------------------------------------------------------------------
hicad_mcp_server/__init__.py                 10      1    90%   45
hicad_mcp_server/connection_manager.py      120      8    93%   78, 92-95, 110
hicad_mcp_server/error_mapper.py             45      3    93%   30, 42, 55
hicad_mcp_server/server.py                   50      5    90%   65-69
hicad_mcp_server/tools/version_tools.py      60      3    95%   88, 95, 102
hicad_mcp_server/tools/geometry_tools.py    100      8    92%   ...
hicad_mcp_server/tools/data_tools.py         90      7    92%   ...
hicad_mcp_server/tools/file_tools.py         55      5    91%   ...
-----------------------------------------------------------------------
TOTAL                                       530     40    92%
```

**If <85%**: Add targeted unit tests for uncovered lines

---

## DELIVERABLES CHECKLIST

- [ ] **Updated `file_tools.py`** - Both tools use real HiCAD API
- [ ] **Unit Tests** - `tests/unit/test_file_tools_unit.py` (10+ tests)
- [ ] **Tool Specifications** - `docs/tool_specifications.md` (all 11 tools documented)
- [ ] **Test Coverage ≥85%** - Verified via pytest --cov
- [ ] **Integration Evidence** - All 11 tools have test logs
- [ ] **Comprehensive Completion Report** - Summarizes all of Task 2.2 (2.2a + 2.2b + 2.2c)

---

## COMPLETION REPORT REQUIREMENTS

**File**: `docs/task_completion_reports/task_2.2_completion_report.md`

**Must Include**:
1. **Executive Summary**: Summary of entire Task 2.2 (all 3 sub-tasks)
2. **Deliverables**: All 11 tools + tests + documentation
3. **Evidence**: Coverage report, test logs, API discoveries
4. **Handoff Section**: Artifacts for Task 2.3 (Qwen-Agent Integration)

**Structure**:
```markdown
# Task Completion Report: Task 2.2 - Tool Development (Complete)

## Executive Summary
Completed all 3 sub-tasks (2.2a, 2.2b, 2.2c):
- 2.2a: Version + Geometry tools (6 tools, 60% coverage)
- 2.2b: Data tools (3 tools, 75% coverage)
- 2.2c: File tools + Documentation (2 tools, 85% coverage)

**Final Result**: All 11 tools functional with real HiCAD API integration

## Deliverables Checklist
[Complete checklist from all 3 sub-tasks]

## Test Coverage Summary
- **Task 2.2a**: 33% → 60% (+27%)
- **Task 2.2b**: 60% → 75% (+15%)
- **Task 2.2c**: 75% → 87% (+12%)
- **Final Coverage**: 87% (exceeds 85% target)

## API Discoveries
[Document all HiCAD API classes/methods discovered]

## Handoff to Task 2.3
All 11 tools ready for Qwen-Agent integration:
- `tool_specifications.md` provides complete tool documentation
- All tools tested with live HiCAD
- ≥85% test coverage maintained
```

---

## SUCCESS CRITERIA VALIDATION

| Criterion | Target | Verification Method |
|-----------|--------|---------------------|
| File tools implemented | 2/2 real API | No "simulated" in code |
| Tool specifications | All 11 tools | Complete `tool_specifications.md` |
| Test coverage | ≥85% | pytest --cov output |
| All tools validated | 11/11 tools | Integration test evidence |
| Completion report | Comprehensive | Summarizes entire Task 2.2 |

---

## CRITICAL INSTRUCTIONS

### Environment
```bash
cd C:\Users\barrya\source\repos\CAD_MCP
.venv-worker\Scripts\activate

# Verify previous tasks complete
pytest tests/unit/ -v
pytest tests/integration/test_mcp_server.py -v

# Final coverage check
pytest tests/ -v --cov=hicad_mcp_server --cov-report=term-missing --cov-report=html
```

### API Research
- `ISD.CAD.IO.json` for importer/exporter classes
- Test file operations with temp files to avoid polluting workspace

---

## HANDOFF TO NEXT TASK

**Next Task**: Task 2.3 (Qwen-Agent Integration) or as determined

**Required Artifacts**:
1. All 11 tools functional (`version_tools.py`, `geometry_tools.py`, `data_tools.py`, `file_tools.py`)
2. Comprehensive test suite (≥85% coverage)
3. Tool specifications document
4. Completion report for entire Task 2.2

**Special Instructions**:
- Task 2.3 will configure Qwen-Agent to use these 11 MCP tools
- Tool specifications provide integration documentation
- All tools must be validated before proceeding

---

## TIMELINE & BUDGET

**Estimated Breakdown**:
- File Tools Implementation: 40-60 min
- Unit Tests: 15-20 min
- Documentation: 30-40 min
- Final Coverage: 10-15 min

**Total**: 1-1.5 hours
**Cost**: $10-15

---

## FINAL NOTES

### This Completes Task 2.2
After this task, Phase 2 (MCP Server Development) is COMPLETE:
- ✅ Task 2.1: MCP Server Core (functional with FastMCP 2.9.2)
- ✅ Task 2.2a: Version + Geometry Tools
- ✅ Task 2.2b: Data Tools
- ✅ Task 2.2c: File Tools + Documentation + Coverage

**Next Phase**: Phase 3 (Qwen-Agent Integration)

### Key Success Factors
1. Complete documentation in `tool_specifications.md`
2. Honest completion report summarizing all work
3. ≥85% coverage maintained
4. Clean handoff to Task 2.3

---

**END OF DELEGATION DOCUMENT**

Document version: 1.0
Created: 2026-01-16 by Claude Sonnet 4.5
