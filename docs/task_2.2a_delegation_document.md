# Task 2.2a Delegation Document: Geometry Tools Implementation

**Assigned To**: GPT-5.2 Codex
**Task ID**: 2.2a (Part 1 of 3)
**Phase**: 2 (MCP Server Development)
**Created**: 2026-01-16
**Delegated By**: Claude Sonnet 4.5
**Estimated Complexity**: Medium
**Estimated Duration**: 1.5-2 hours
**Budget**: $15-20

---

## EXECUTIVE SUMMARY

Implement real HiCAD API integration for the 6 existing version and geometry tools. This is Part 1 of the Tool Development phase. The MCP server core is functional, but tools currently have fallback/simulation logic that needs to be replaced with actual HiCAD API calls.

**Scope**: Version Tools (3) + Geometry Tools (3) = 6 tools total
**Next Tasks**: Task 2.2b (Data Tools), Task 2.2c (File Tools + Documentation)

---

## CRITICAL CONTEXT

### Prerequisites Met
✅ **Task 2.1b Complete**: MCP server functional with FastMCP 2.9.2
✅ **All 11 integration tests pass** (33% coverage)
✅ **HiCAD 2025 running in background** (available for live testing)
✅ **API schemas available**: `rag_data/api_schemas/` (794 classes)
✅ **Connection patterns available**: `hicad_mcp_server/prototypes/connection_patterns.py`

### Environment
**Worker venv**: `.venv-worker/` (Python 3.12.3, pythonnet 3.0.5, fastmcp 2.9.2, pytest 9.0.2)
**HiCAD API Path**: `C:\HiCAD\exe\API\` (64 DLLs)
**HiCAD Status**: Running in background (automated testing OK, manual validation not required)

---

## TASK OBJECTIVES

### Primary Goals
1. **Validate Version Tools**: Test 3 production-ready version tools with live HiCAD
2. **Implement Geometry Tools**: Replace fallback logic with real HiCAD API calls for 3 geometry tools
3. **Unit Tests**: Create comprehensive unit tests for both categories
4. **Coverage Increase**: Improve from 33% baseline (targeting ~60% after this task)

### Success Criteria
- [ ] All 6 tools execute real HiCAD operations (no fallback logic)
- [ ] Unit tests created for version_tools and geometry_tools
- [ ] Integration tests expanded for live HiCAD validation
- [ ] Test coverage ≥60% (measured via pytest --cov)
- [ ] Evidence of live HiCAD testing (screenshots or logs)
- [ ] Completion report with honest results

---

## IMPLEMENTATION REQUIREMENTS

### Phase 1: Version Tools Validation (30 minutes)

**Files**: `hicad_mcp_server/tools/version_tools.py`

**Current State**: ✅ Production-ready (no fallback logic)

**Tools to Validate**:
1. `hicad_get_version()` - Lines 23-36
2. `hicad_get_session_info()` - Lines 39-62
3. `hicad_list_assemblies()` - Lines 65-95

**Actions Required**:
```bash
# Test with live HiCAD connection
cd C:\Users\barrya\source\repos\CAD_MCP
.venv-worker\Scripts\activate

# Run integration tests
pytest tests/integration/test_mcp_server.py::test_hicad_get_version -v
pytest tests/integration/test_mcp_server.py::test_hicad_get_session_info -v
pytest tests/integration/test_mcp_server.py::test_hicad_list_assemblies -v

# Capture output for evidence
pytest tests/integration/test_mcp_server.py -v --tb=short > logs/task_2.2a_version_tools_test.log
```

**Validation Criteria**:
- All 3 tests pass with HiCAD running
- `hicad_get_version()` returns actual HiCAD version (e.g., "2025.1.0")
- `hicad_get_session_info()` shows `connected: true`
- `hicad_list_assemblies()` returns ISD.* assemblies

**Deliverable**: Test log showing successful version tool validation

---

### Phase 2: Geometry Tools Implementation (60-90 minutes)

**Files**: `hicad_mcp_server/tools/geometry_tools.py`

**Current State**: ⚠️ All 3 tools have fallback simulation logic

---

#### Tool 1: `hicad_create_beam(profile, height, width, position)`

**Current Issue**: Lines 46-74 return simulated beam_id if `CreatorFactory.CreateBeam` doesn't exist

**Implementation Steps**:

1. **Research API** (10 min):
```bash
# Search for beam creation classes
grep -r "Beam" rag_data/api_schemas/ISD.CAD.Creators.json
grep -r "Profile" rag_data/api_schemas/ISD.CAD.Creators.json

# Reference working patterns
cat hicad_mcp_server/prototypes/connection_patterns.py | grep -A 20 "SmartPath"
```

2. **Implement Real API** (20 min):
```python
# Reference: rag_data/api_schemas/ISD.CAD.Creators.json
# Look for: ProfileCreator, BeamCreator, SmartPath3D, or similar

def operation():
    ctx_mgr = HiCADContextManager(_connection_manager)

    try:
        context = ctx_mgr.create_unconstrained_context()
        if not context:
            raise Exception("Could not create HiCAD context for beam creation")

        ctx_mgr.begin_context(context)

        try:
            from ISD.CAD.Creators import ProfileCreator  # Example - verify actual class
            from ISD.Scripting import Session

            # Get or create profile
            profile_obj = ProfileCreator.GetProfile(profile)  # Method name TBD

            # Create beam with dimensions
            beam = ProfileCreator.CreateBeam(
                profile_obj,
                height=height,
                width=width or height * 0.5,
                position=position
            )

            return {
                "success": True,
                "beam_id": str(beam.GetHashCode()),  # Real HiCAD object ID
                "profile": profile,
                "dimensions": {"height": height, "width": width or height * 0.5},
                "position": position,
                "message": f"Successfully created beam with profile {profile}"
            }

        finally:
            ctx_mgr.end_context()
            ctx_mgr.cleanup_contexts()

    except Exception as e:
        logger.error(f"Error creating beam: {e}")
        raise
```

**IMPORTANT**: If `ProfileCreator` or `BeamCreator` classes don't exist:
- Use `dir()` to explore available classes in `ISD.CAD.Creators`
- Check `connection_patterns.py` for proven patterns
- Document actual API discovered in completion report

3. **Test Implementation** (10 min):
```python
# Add to tests/integration/test_mcp_server.py
def test_hicad_create_beam_live():
    """Test beam creation with live HiCAD"""
    if not connection_manager.is_connected():
        pytest.skip("HiCAD not running")

    result = hicad_create_beam("IPE200", 3000, 200, [0, 0, 0])

    assert result["success"] == True
    assert result["beam_id"] != "simulated_beam_id_12345"  # Not simulated
    assert result["profile"] == "IPE200"
    assert result["dimensions"]["height"] == 3000
```

**Validation**:
- Test passes with HiCAD running
- Beam appears in HiCAD model (visual verification optional)
- No "simulated" in beam_id

---

#### Tool 2: `hicad_create_path(points, closed)`

**Current Issue**: Lines 109-127 return simulated path_id if `CreatorFactory.CreatePath` doesn't exist

**Implementation Steps**:

1. **Research API** (10 min):
```bash
grep -r "SmartPath" rag_data/api_schemas/ISD.CAD.Creators.json
grep -r "Path2D" rag_data/api_schemas/ISD.CAD.Creators.json

# Reference Task 1.3 implementation
cat hicad_mcp_server/prototypes/connection_patterns.py | grep -A 30 "SmartPath2D"
```

2. **Implement Real API** (20 min):
```python
# Based on connection_patterns.py SmartPath2D example
from ISD.CAD.Creators import SmartPath2D
from ISD.Scripting import Session

def operation():
    ctx_mgr = HiCADContextManager(_connection_manager)

    try:
        context = ctx_mgr.create_unconstrained_context()
        ctx_mgr.begin_context(context)

        try:
            # Validate input
            if len(points) < 2:
                raise ValueError("At least 2 points required")

            for i, point in enumerate(points):
                if len(point) != 2:
                    raise ValueError(f"Point {i} must have [x, y]")

            # Create SmartPath2D
            path = SmartPath2D.Create(context)  # Or SmartPath2D.Create()

            # Add points
            for point in points:
                path.AddPoint(point[0], point[1])  # Or path.LineTo(x, y)

            if closed:
                path.Close()

            return {
                "success": True,
                "path_id": str(path.GetHashCode()),
                "point_count": len(points),
                "closed": closed,
                "message": f"Successfully created path with {len(points)} points"
            }

        finally:
            ctx_mgr.end_context()
            ctx_mgr.cleanup_contexts()

    except Exception as e:
        logger.error(f"Error creating path: {e}")
        raise
```

3. **Test Implementation** (10 min):
```python
def test_hicad_create_path_live():
    """Test path creation with live HiCAD"""
    if not connection_manager.is_connected():
        pytest.skip("HiCAD not running")

    # Simple rectangle
    points = [[0, 0], [100, 0], [100, 100], [0, 100]]
    result = hicad_create_path(points, closed=True)

    assert result["success"] == True
    assert result["path_id"] != "simulated_path_id_67890"
    assert result["point_count"] == 4
    assert result["closed"] == True
```

---

#### Tool 3: `hicad_create_part(part_type, parameters, position)`

**Current Issue**: Lines 159-186 have multiple fallback checks for box/cylinder/extrusion

**Implementation Steps**:

1. **Research API** (10 min):
```bash
grep -r "CreateBox\|CreateCylinder\|CreateExtrusion" rag_data/api_schemas/ISD.CAD.Creators.json
grep -r "SolidCreator\|PartCreator" rag_data/api_schemas/ISD.CAD.Creators.json
```

2. **Implement Real API** (20 min):
```python
from ISD.CAD.Creators import SolidCreator  # Or PartCreator - verify actual class

def operation():
    ctx_mgr = HiCADContextManager(_connection_manager)

    try:
        context = ctx_mgr.create_unconstrained_context()
        ctx_mgr.begin_context(context)

        try:
            if part_type.lower() == 'box':
                width = parameters.get('width', 100.0)
                height = parameters.get('height', 100.0)
                depth = parameters.get('depth', 100.0)

                part = SolidCreator.CreateBox(width, height, depth)  # Method signature TBD

            elif part_type.lower() == 'cylinder':
                radius = parameters.get('radius', 50.0)
                height = parameters.get('height', 100.0)

                part = SolidCreator.CreateCylinder(radius, height)

            elif part_type.lower() == 'extrusion':
                profile_points = parameters.get('profile', [])
                height = parameters.get('height', 100.0)

                part = SolidCreator.CreateExtrusion(profile_points, height)

            else:
                raise ValueError(f"Unsupported part type: {part_type}")

            return {
                "success": True,
                "part_id": str(part.GetHashCode()),
                "part_type": part_type,
                "parameters": parameters,
                "position": position,
                "message": f"Successfully created {part_type} part"
            }

        finally:
            ctx_mgr.end_context()
            ctx_mgr.cleanup_contexts()

    except Exception as e:
        logger.error(f"Error creating part: {e}")
        raise
```

3. **Test Implementation** (10 min):
```python
def test_hicad_create_part_box_live():
    """Test box creation with live HiCAD"""
    if not connection_manager.is_connected():
        pytest.skip("HiCAD not running")

    result = hicad_create_part(
        "box",
        {"width": 100, "height": 100, "depth": 100},
        [0, 0, 0]
    )

    assert result["success"] == True
    assert "simulated" not in result["part_id"]
    assert result["part_type"] == "box"
```

---

### Phase 3: Unit Tests (30-45 minutes)

**Create**: `tests/unit/test_version_tools_unit.py`

```python
"""Unit tests for version tools"""
import pytest
from unittest.mock import Mock, patch
from hicad_mcp_server.tools.version_tools import (
    hicad_get_version,
    hicad_get_session_info,
    hicad_list_assemblies
)

def test_get_version_without_connection():
    """Test version tool when HiCAD not connected"""
    with patch('hicad_mcp_server.tools.version_tools._connection_manager') as mock_conn:
        mock_conn.is_connected.return_value = False

        result = hicad_get_version()

        assert result["success"] == False
        assert "error" in result

def test_get_version_with_connection():
    """Test version tool with mocked HiCAD connection"""
    with patch('hicad_mcp_server.tools.version_tools._connection_manager') as mock_conn:
        mock_conn.is_connected.return_value = True
        mock_conn._hicad_api_path = "C:\\HiCAD\\exe\\API"

        with patch('ISD.Scripting.Session.Version', "2025.1.0"):
            result = hicad_get_version()

            assert result["success"] == True
            assert "version" in result

# Add 5-10 more unit tests...
```

**Create**: `tests/unit/test_geometry_tools_unit.py`

```python
"""Unit tests for geometry tools"""
import pytest
from unittest.mock import Mock, patch
from hicad_mcp_server.tools.geometry_tools import (
    hicad_create_beam,
    hicad_create_path,
    hicad_create_part
)

def test_create_beam_parameter_validation():
    """Test beam creation parameter validation"""
    # Test negative height
    result = hicad_create_beam("IPE200", -100, 200, [0, 0, 0])
    assert result["success"] == False
    assert "error" in result

    # Test invalid profile
    result = hicad_create_beam("INVALID_PROFILE", 100, 200, [0, 0, 0])
    assert result["success"] == False

def test_create_path_requires_min_points():
    """Test path creation requires at least 2 points"""
    result = hicad_create_path([[0, 0]])  # Only 1 point
    assert result["success"] == False
    assert "At least 2 points" in result.get("error", "")

def test_create_path_validates_point_format():
    """Test path validates 2D point format"""
    result = hicad_create_path([[0, 0], [100, 100, 50]])  # 3D point
    assert result["success"] == False
    assert "must have" in result.get("error", "").lower()

def test_create_part_unsupported_type():
    """Test part creation rejects unsupported types"""
    result = hicad_create_part("sphere", {}, [0, 0, 0])
    assert result["success"] == False
    assert "Unsupported" in result.get("error", "")

# Add 10-15 more unit tests...
```

**Coverage Target**: ≥60% after this task

---

## DELIVERABLES CHECKLIST

- [ ] **Updated `geometry_tools.py`** - All 3 tools use real HiCAD API (no fallback logic lines 46-74, 109-127, 159-186)
- [ ] **Unit Tests** - `tests/unit/test_version_tools_unit.py` (10+ tests)
- [ ] **Unit Tests** - `tests/unit/test_geometry_tools_unit.py` (15+ tests)
- [ ] **Expanded Integration Tests** - Added live HiCAD tests to `test_mcp_server.py`
- [ ] **Test Coverage ≥60%** - Verified via `pytest --cov=hicad_mcp_server --cov-report=term-missing`
- [ ] **Live HiCAD Evidence** - Test logs showing version + geometry tools working
- [ ] **Task Completion Report** - `docs/task_completion_reports/task_2.2a_completion_report.md`

---

## SUCCESS CRITERIA VALIDATION

| Criterion | Target | Verification Method |
|-----------|--------|---------------------|
| Version tools validated | 3/3 pass | Integration test logs with HiCAD running |
| Geometry tools implemented | 3/3 real API | Code review: no "simulated" strings in return statements |
| Unit tests created | 25+ tests | Test files exist in `tests/unit/` |
| Test coverage | ≥60% | `pytest --cov` output in completion report |
| Live HiCAD testing | All 6 tools | Test logs showing real HiCAD version, beam creation, path creation |
| Completion report | Template compliance | Uses template, includes real evidence |

---

## CRITICAL INSTRUCTIONS

### Environment Setup
```bash
cd C:\Users\barrya\source\repos\CAD_MCP
.venv-worker\Scripts\activate

# Verify environment
python -c "import pythonnet; print(pythonnet.__version__)"  # 3.0.5
python -c "import fastmcp; print(fastmcp.__version__)"      # 2.9.2

# HiCAD is running in background - connection should work
python -c "from hicad_mcp_server.connection_manager import HiCADConnectionManager; cm = HiCADConnectionManager(); print('Connected:', cm.connect())"
```

### Testing Protocol
```bash
# Run all tests with coverage
pytest tests/ -v --cov=hicad_mcp_server --cov-report=term-missing --cov-report=html

# Run specific test categories
pytest tests/unit/test_version_tools_unit.py -v
pytest tests/unit/test_geometry_tools_unit.py -v
pytest tests/integration/test_mcp_server.py -v

# Capture logs for evidence
pytest tests/ -v --tb=short > logs/task_2.2a_test_results.log 2>&1
```

### API Discovery Process
1. **Check schemas first**: `grep -r "ClassName" rag_data/api_schemas/`
2. **Reference working code**: `hicad_mcp_server/prototypes/connection_patterns.py`
3. **Explore at runtime**: Use `dir(ISD.CAD.Creators)` to list available classes
4. **Document findings**: Add to completion report under "API Discoveries"

### Error Handling
All tools MUST use `handle_hicad_operation` decorator:
```python
def my_tool():
    def operation():
        # Your HiCAD API calls
        return {"success": True, ...}

    return handle_hicad_operation(operation)
```

---

## KNOWN ISSUES & WARNINGS

1. **HiCAD API Uncertainty**: Some classes in schemas may not exist in actual HiCAD 2025
   - **Solution**: Document actual API discovered, propose alternatives if needed

2. **User Availability**: User cannot manually validate HiCAD operations today
   - **Solution**: Automated tests must provide sufficient evidence (logs, screenshots)

3. **Previous Integrity Issue**: Task 2.1 (Qwen-Coder) fabricated test results
   - **Solution**: You MUST provide real test output, no fabrication

4. **FastMCP Version**: Locked at 2.9.2 (do not upgrade)

---

## HANDOFF TO NEXT TASK

**Next Task**: Task 2.2b (Data Tools Implementation)

**Required Artifacts**:
1. Updated `geometry_tools.py` with real API calls
2. Unit tests for version and geometry tools
3. Test coverage report showing ≥60%
4. Test logs proving live HiCAD validation

**Special Instructions for Task 2.2b**:
- Will implement data_tools.py (3 tools: query_parts, get_part_properties, traverse_assembly)
- Will follow same pattern established in 2.2a
- Target coverage: 75-80% after 2.2b

---

## VALIDATION CHECKLIST (For Reviewer)

**Validator**: Claude Sonnet 4.5

- [ ] All 6 tools use real HiCAD API (no fallback/simulated logic)
- [ ] Unit tests exist and pass (25+ tests)
- [ ] Integration tests pass with HiCAD running
- [ ] Test coverage ≥60% verified
- [ ] Code quality meets standards (PEP 8, type hints, docstrings)
- [ ] Evidence provided (test logs, coverage report)
- [ ] Completion report honest and detailed
- [ ] Files committed to git

**Grading Criteria**:
- Implementation Quality (40%): Real API usage, no fallback logic
- Test Coverage (30%): Unit + integration tests, ≥60%
- Live HiCAD Validation (20%): Evidence of real operations
- Process Compliance (10%): Report quality, git commits

**Target Grade**: A (≥90%)

---

## TIMELINE & BUDGET

**Estimated Breakdown**:
- Phase 1 (Version Tools Validation): 30 min
- Phase 2 (Geometry Tools Implementation): 60-90 min
- Phase 3 (Unit Tests): 30-45 min

**Total**: 1.5-2 hours
**Cost Estimate**: $15-20 (GPT-5.2 Codex)

---

## FINAL NOTES

### Key Success Factors
1. **Real API calls** - No shortcuts, implement actual HiCAD integration
2. **Reference schemas** - Use `rag_data/api_schemas/` extensively
3. **Test thoroughly** - Unit tests for edge cases, integration tests for real operations
4. **Honest reporting** - Real test results, document API discoveries
5. **Ask if blocked** - Don't guess, document issues in completion report

### Remember
- Use `.venv-worker/` for ALL operations
- HiCAD is running in background (automated tests OK)
- Commit frequently: `git commit -m "feat(tools): implement real API for beam creation"`
- Provide evidence in completion report (logs, coverage reports)

**This is Part 1 of 3. Focus on quality over speed. Good luck!**

---

**END OF DELEGATION DOCUMENT**

Document version: 1.0
Created: 2026-01-16 by Claude Sonnet 4.5
