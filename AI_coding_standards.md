# AI Coding Standards & Behavioral Expectations
## HiCAD AI Assistant Project (Immutable)

**Version**: 1.0
**Created**: 2026-01-14
**Status**: APPROVED - This document does not change per session

**IMPORTANT**: All AI agents MUST read this document at the start of every session.

---

## CODING STANDARDS

### Python (PEP 8 + Enhancements)

#### Style
- **Formatter**: Black (line length: 100)
- **Import Order**: Standard library → Third-party → Local (sorted alphabetically)
- **Naming**:
  - `snake_case` for functions, variables, modules
  - `PascalCase` for classes
  - `UPPER_SNAKE_CASE` for constants
  - Prefix private with `_` (e.g., `_internal_function`)

#### Type Hints (Required)
```python
from typing import Optional, List, Dict, Any

def hicad_create_beam(
    profile: str,
    height: float,
    width: Optional[float] = None,
    position: tuple[float, float, float] = (0, 0, 0)
) -> Dict[str, Any]:
    """
    Create a structural beam in HiCAD.

    Args:
        profile: Profile type (e.g., "HEB300", "IPE200")
        height: Beam height in millimeters
        width: Beam width (optional, uses profile default if None)
        position: (x, y, z) coordinates for beam placement

    Returns:
        Dictionary containing:
            - beam_id: Unique identifier for created beam
            - success: Boolean indicating operation status
            - message: Human-readable result description

    Raises:
        HiCADConnectionError: If HiCAD is not running
        InvalidProfileError: If profile type is not recognized
    """
    pass
```

#### Docstrings (Google Style - Required for Public APIs)
- All public functions/classes must have docstrings
- Include Args, Returns, Raises sections
- Provide usage examples for complex functions

#### Error Handling
```python
# Prefer specific exceptions over generic ones
try:
    result = hicad_api.create_beam(profile)
except HiCADConnectionError as e:
    logger.error(f"Connection failed: {e}")
    raise
except InvalidProfileError as e:
    logger.warning(f"Invalid profile: {e}")
    return {"success": False, "message": str(e)}
```

#### Logging
```python
import logging

logger = logging.getLogger(__name__)

# Use appropriate levels
logger.debug("Detailed diagnostic info")
logger.info("General informational message")
logger.warning("Something unexpected happened")
logger.error("Operation failed")
logger.critical("System is unusable")
```

---

### C# (Microsoft Conventions)

#### Style
- **Naming**:
  - `PascalCase` for classes, methods, properties, namespaces
  - `camelCase` for local variables and parameters
  - Prefix interfaces with `I` (e.g., `IConnection`)
  - Prefix private fields with `_` (e.g., `_connection`)

#### XML Documentation (Required for Public APIs)
```csharp
/// <summary>
/// Creates a structural beam in HiCAD.
/// </summary>
/// <param name="profile">Profile type (e.g., "HEB300")</param>
/// <param name="height">Beam height in millimeters</param>
/// <returns>Unique identifier for the created beam</returns>
/// <exception cref="HiCADConnectionException">
/// Thrown when HiCAD is not running or unreachable
/// </exception>
public string CreateBeam(string profile, double height)
{
    // Implementation
}
```

#### Error Handling
```csharp
// Use specific exception types
try
{
    var beam = hicadApi.CreateBeam(profile, height);
    return beam.Id;
}
catch (HiCADConnectionException ex)
{
    _logger.LogError(ex, "Failed to connect to HiCAD");
    throw;
}
catch (InvalidProfileException ex)
{
    _logger.LogWarning(ex, "Invalid profile: {Profile}", profile);
    return null;
}
```

---

### Git Commit Standards (Conventional Commits)

#### Format
```
<type>(<scope>): <description>

[optional body]

[optional footer(s)]
```

#### Types
- `feat`: New feature (e.g., `feat(mcp): add hicad_create_beam tool`)
- `fix`: Bug fix (e.g., `fix(connection): handle timeout on reconnect`)
- `docs`: Documentation only (e.g., `docs(readme): add installation steps`)
- `test`: Adding/modifying tests (e.g., `test(read-ops): add unit tests for query_parts`)
- `refactor`: Code change that neither fixes nor adds feature
- `perf`: Performance improvement (e.g., `perf(cache): add memoization for material queries`)
- `chore`: Maintenance (e.g., `chore(deps): update qwen-agent to 0.1.5`)

#### Examples
```bash
feat(mcp): implement hicad_create_beam tool

Add MCP tool for creating structural beams with parametric profiles.
Supports HEB, IPE, and custom profiles.

Closes #12

---

fix(connection): prevent connection pool exhaustion

Implement connection recycling after 1 hour of inactivity.
Add health check every 5 minutes.

Fixes #34

---

docs(rag): document embedding strategy

Add detailed explanation of chunking approach and metadata schema.
```

---

## TESTING REQUIREMENTS

### Coverage Target
- **Minimum**: 85% code coverage (enforced by CI)
- **Critical paths**: 100% coverage (connection manager, tool execution, error handling)

### Test Structure
```python
# tests/unit/test_connection_manager.py
import pytest
from hicad_mcp_server.connection_manager import ConnectionManager

class TestConnectionManager:
    @pytest.fixture
    def connection_manager(self):
        return ConnectionManager()

    def test_connect_success(self, connection_manager):
        """Test successful connection to HiCAD"""
        assert connection_manager.connect() is True
        assert connection_manager.is_connected() is True

    def test_connect_hicad_not_running(self, connection_manager):
        """Test connection failure when HiCAD is not running"""
        with pytest.raises(HiCADConnectionError):
            connection_manager.connect()

    @pytest.mark.asyncio
    async def test_reconnect_after_timeout(self, connection_manager):
        """Test automatic reconnection after timeout"""
        # Implementation
```

### Test Categories
1. **Unit Tests**: Individual functions/methods (fast, no external dependencies)
2. **Integration Tests**: MCP server + HiCAD API interaction (requires running HiCAD)
3. **Workflow Tests**: End-to-end user scenarios (manual validation + screenshots)

---

## AI BEHAVIORAL EXPECTATIONS

### Critical Rules (Must Be Followed by ALL AI Agents)

#### 1. File Management
- ❌ **NEVER DELETE FILES** - Move to `DELETED/` folder instead
  ```bash
  # Wrong:
  rm old_file.py

  # Correct:
  mv old_file.py DELETED/old_file_2026-01-14.py
  ```
- ❌ **NO PYTHON FILES IN PROJECT ROOT** - Organize in subdirectories
- ✅ Follow project structure exactly as defined in `project_genesis.md`

#### 2. Documentation & Reports
- ✅ **ALWAYS generate `task_completion_report.md`** when finishing assigned work
  - Use template from `task_completion_report_template.md`
  - Include evidence (screenshots, test output, code samples)
  - Confirm all success criteria met
- ❌ **NO AUTHORSHIP CREDITS** anywhere until project completion and user approval
  - No "Created by...", "Author:...", "Copyright..." headers
  - User will assign credits upon production release

#### 3. Decision Making
- ✅ **ASK CLARIFYING QUESTIONS** before:
  - Making architectural changes
  - Adding external dependencies
  - Modifying project structure
  - Implementing safety-critical features
- ✅ **Escalate to Sonnet 4.5** if:
  - Uncertain about technical approach
  - Encountering blockers
  - Success criteria ambiguous
- ✅ **Confirm destructive operations** with user before executing

#### 4. Security & Privacy
- ❌ **NO HARDCODED CREDENTIALS** - Use `.env` file exclusively
- ✅ **Sanitize logs** - Redact file paths, usernames, API keys
- ✅ **Keep HiCAD data local** - No unauthorized cloud uploads
- ✅ **Validate all user inputs** - Prevent injection attacks

#### 5. Quality Standards
- ✅ **Follow coding standards** (PEP 8, Microsoft C#, Conventional Commits)
- ✅ **Write tests first** when implementing critical features (TDD approach)
- ✅ **Maintain ≥85% coverage** - Add tests with every new feature
- ✅ **Run formatters before committing** - Black, Ruff for Python

---

## COMMUNICATION PROTOCOLS

### Session Handoffs (Context Clearing)
When user says "update SessionHandoff.md":
1. ✅ Update `SessionHandoff.md` with current state
2. ✅ Document all completed work since last handoff
3. ✅ List in-progress tasks with percent complete
4. ✅ Note any blockers or pending decisions
5. ✅ Specify next immediate steps

User will then clear context and resume using `SessionHandoff.md`.

### Task Completion Flow
```
1. User approves task for execution
2. Sonnet 4.5 assigns task to appropriate AI (GPT-5.2, Gemini, GLM, Haiku)
3. Assigned AI executes task
4. AI generates task_completion_report.md with evidence
5. Sonnet 4.5 validates report against success criteria
   ├─ PASS → User approves next task
   └─ FAIL → Create issue, reassign or escalate
```

### Escalation Matrix

| Situation | Escalate To | Timeline |
|-----------|-------------|----------|
| Ambiguous requirements | **User** | Immediate (ask question) |
| Technical blocker | **Sonnet 4.5** → User if unresolved | 4 hours |
| Code quality concerns | **GPT-5.2 Codex** (review) | Next validation cycle |
| Architecture change | **Sonnet 4.5** → **User approval** | Before implementation |
| Budget concerns | **User** | Before starting expensive task |
| Safety/security issue | **Sonnet 4.5** → **User** | Immediate |

---

**END OF AI CODING STANDARDS**

This document defines how all AI agents must code, behave, and communicate throughout the project. For project architecture and what we're building, see `project_genesis.md`.
