# Task 2.1: MCP Server Core Implementation - DELEGATION TO QWEN-CODER

**Created**: 2026-01-15
**Assigned To**: QWEN-CODER
**Validator**: Claude Sonnet 4.5
**Status**: READY TO START
**Priority**: **CRITICAL PATH** (Blocks Phase 3 & Phase 4)

---

## TASK OVERVIEW

**Objective**: Implement the core HiCAD MCP server using your reference-quality connection patterns from Task 1.3. Build MCP protocol handlers, tool registry, and integrate the singleton connection manager. Deploy 5-10 initial MCP tools demonstrating geometry creation, data queries, and file operations.

**Why Qwen-Coder**: You achieved **A+ (98.15%)** on Task 1.3 - the highest grade in the project. Your `connection_patterns.py` (447 lines, professional singleton with thread safety, retry logic, error handling) is the **foundation** for this MCP server. You understand the architecture intimately.

**Estimated Complexity**: **VERY HIGH** (MCP protocol implementation, tool registry architecture, connection lifecycle integration, error translation, async handlers, comprehensive testing)

**Expected Duration**: 2-3 sessions

---

## YOUR FOUNDATION: TASK 1.3 ACHIEVEMENTS

### What You Built (A+ Reference Quality)
Your Task 1.3 deliverables are **production-ready**:

1. ✅ **`connection_patterns.py`** (447 lines) - Professional singleton pattern
   - Thread-safe access (RLock)
   - State management (ConnectionState enum)
   - Retry logic with configurable parameters
   - Graceful error handling with HiCADConnectionError hierarchy
   - Health checks and reconnection

2. ✅ **6 API operations tested** (100% success rate) across 4 categories:
   - Version info (ISD.Scripting.Session.Version)
   - Geometry operations (creators, smart paths)
   - Data operations (attributes, properties)
   - Context management

3. ✅ **Comprehensive documentation**:
   - Connection setup guide (193 lines)
   - HiCAD 2020 vs 2025 compatibility report (142 lines)
   - Breaking changes & migration strategies documented

**Your Mission**: Turn this foundation into a fully-functional MCP server that Qwen-Agent can use to control HiCAD.

---

## CONTEXT FROM PREVIOUS TASKS

### Phase 1 Completion Status
- ✅ Task 1.1: API Discovery (Gemini 2.5 Pro - B-)
- ✅ Task 1.2: Schema Generation (GPT-5.2 Codex - A, 93.2%)
- ✅ Task 1.3: Connection Prototyping (**YOU** - **A+, 98.15%** ⭐)
- 🔄 Task 1.4: RAG Database Setup (Gemini 3 Pro - **in parallel**)

### Available Resources
**From Your Task 1.3**:
- `hicad_mcp_server/prototypes/connection_patterns.py` - **Your reference implementation**
- `hicad_mcp_server/prototypes/api_operation_tests.py` - Your test framework (7.8 KB)
- `docs/guides/hicad_connection_guide.md` - Your connection guide (193 lines)
- `docs/research/hicad_2020_vs_2025_compatibility.md` - Your compatibility report (142 lines)

**From Task 1.2** (GPT-5.2 Codex):
- `rag_data/api_schemas/*.json` - 17 JSON schemas (794 classes, 19,304 methods)
- Complete API reference for tool development

**From Task 1.1** (Gemini 2.5 Pro):
- `docs/research/hicad_api_discovery.md` - 30+ API capabilities documented
- High-priority tool recommendations

**Environment**:
- ✅ HiCAD 2025: `C:\HiCAD\` (64 API DLLs verified)
- ✅ Python 3.12.3 with `.venv` (pythonnet 3.0.5, fastmcp 2.9.2)
- ✅ All dependencies installed and verified

---

## TASK OBJECTIVES

### Primary Goals
1. **MCP Server Implementation**: Build production MCP server using FastMCP or official Python MCP SDK
2. **Connection Integration**: Integrate your `connection_patterns.py` singleton into MCP server lifecycle
3. **Tool Registry**: Implement 5-10 MCP tools with proper schemas and error handling
4. **Protocol Handlers**: Implement MCP protocol methods (`list_tools`, `call_tool`, `list_resources`)
5. **Error Translation**: Map HiCAD exceptions to MCP error responses
6. **Testing**: Write integration tests for connection + tools
7. **Documentation**: Architecture docs and tool development patterns

### Initial Tool Set (5-10 Tools Required)

**Tier 1: Foundation Tools** (Must implement):
1. `hicad_get_version` - Returns HiCAD version info (you already tested this)
2. `hicad_get_session_info` - Returns session state and connection health
3. `hicad_list_assemblies` - Lists loaded assemblies (debugging tool)

**Tier 2: Geometry Tools** (Choose 2-3):
4. `hicad_create_beam` - Create I-beam or similar structural element
5. `hicad_create_path` - Create 2D path (SmartPath2D)
6. `hicad_create_part` - Create basic part from parameters

**Tier 3: Data/Query Tools** (Choose 2-3):
7. `hicad_query_parts` - Query parts with filters
8. `hicad_get_part_properties` - Get AttributeSet for part
9. `hicad_traverse_assembly` - Walk product structure tree

**Tier 4: File Operations** (Choose 1-2):
10. `hicad_import_file` - Import STEP/DXF/DWG file
11. `hicad_export_file` - Export to various formats

**Priority**: Focus on Tier 1 (all 3) + Tier 2 (2-3 tools) = 5-6 tools minimum. Tier 3-4 are bonus.

---

## DELIVERABLES CHECKLIST

### Code Deliverables
- [ ] **MCP Server Core**: `hicad_mcp_server/server.py`
  - FastMCP or official MCP SDK setup
  - Server initialization with your connection manager
  - Lifecycle hooks (startup, shutdown, health checks)
  - Logging configuration

- [ ] **Connection Manager Integration**: `hicad_mcp_server/connection_manager.py`
  - Refactor your `connection_patterns.py` for production
  - Add MCP server lifecycle hooks
  - Connection pooling (if needed)
  - Thread-safe singleton access

- [ ] **Tool Registry**: `hicad_mcp_server/tools/`
  - `__init__.py` - Tool registration system
  - `version_tools.py` - Version/session info tools (Tier 1)
  - `geometry_tools.py` - Geometry creation tools (Tier 2)
  - `data_tools.py` - Query/data tools (Tier 3 - optional)
  - `file_tools.py` - Import/export tools (Tier 4 - optional)

- [ ] **Error Translation**: `hicad_mcp_server/error_mapper.py`
  - Update your prototype error mapper for MCP
  - Map HiCAD exceptions to MCP error codes
  - User-friendly error messages

- [ ] **Integration Tests**: `tests/integration/test_mcp_server.py`
  - Server startup/shutdown tests
  - Connection lifecycle tests
  - Tool execution tests (5+ tools)
  - Error handling tests

- [ ] **Configuration**: `hicad_mcp_server/config.py`
  - Server configuration (host, port, logging)
  - Connection parameters (retry, timeout)
  - Environment variable support (.env)

### Documentation Deliverables
- [ ] **Completion Report**: `docs/task_completion_reports/task_2.1_completion_report.md`
  - **CRITICAL**: Use `task_completion_report_template.md` format (ALL 14 sections)
  - Reference Task 0.1 as A+ example
  - Reference your Task 1.3 as A+ reference standard

- [ ] **Server Architecture**: `docs/architecture/mcp_server_architecture.md`
  - System architecture diagram
  - Connection lifecycle flow
  - Tool execution flow
  - Error handling flow
  - Threading model

- [ ] **Tool Development Guide**: `docs/guides/mcp_tool_development.md`
  - How to add new MCP tools
  - Tool schema format
  - Testing patterns
  - Error handling best practices
  - Code templates

- [ ] **API Reference**: `docs/api/mcp_server_api.md`
  - List all implemented tools
  - Parameter schemas
  - Return value formats
  - Error codes
  - Usage examples

### Testing Evidence
- [ ] **Test Output Logs**: Include in completion report
- [ ] **Tool Execution Examples**: Demonstrate each tool working
- [ ] **Error Scenario Tests**: Show graceful error handling
- [ ] **Performance Metrics**: Response times for simple operations

---

## SUCCESS CRITERIA

### Quantitative Criteria
1. ✅ MCP server starts successfully and responds to protocol requests
2. ✅ ≥5 MCP tools implemented and registered
3. ✅ ≥90% of tool calls succeed in integration tests
4. ✅ Connection manager integrates without breaking Task 1.3 patterns
5. ✅ Completion report uses template format (14/14 sections)

### Qualitative Criteria
1. ✅ Server architecture is maintainable and extensible
2. ✅ Error messages are clear and actionable
3. ✅ Tool schemas are well-documented
4. ✅ Code quality meets project standards (type hints, docstrings, PEP 8)
5. ✅ Documentation enables Task 2.2 (Additional Tools) development

---

## TECHNICAL CONSTRAINTS

### MCP Framework Decision
**Choose one**:
1. **FastMCP** (Recommended - already in requirements.txt):
   - Simpler API, faster setup
   - Good for custom servers
   - Less boilerplate

2. **Official Python MCP SDK**:
   - More comprehensive
   - Better for complex servers
   - More examples available

**Your Decision**: Document choice with justification in completion report.

### Connection Manager Lifecycle

**Critical Design Decision**: How does the connection manager integrate with MCP server lifecycle?

**Options**:
1. **Singleton with Server Hooks**:
   - Initialize connection on server startup
   - Keep connection alive for server lifetime
   - Reconnect on errors

2. **Lazy Initialization**:
   - Connect on first tool call
   - Connection stays alive until shutdown

3. **Per-Request Connections**:
   - Connect for each tool call
   - Disconnect after response
   - (Probably too slow - avoid unless necessary)

**Recommendation**: Use Option 1 (Singleton with Server Hooks) - matches your Task 1.3 design.

### Error Handling Strategy

**HiCAD Exception → MCP Error Translation**:
- `HiCADConnectionError` → MCP connection error
- `HiCADAPIError` → MCP tool execution error
- `HiCADTimeoutError` → MCP timeout error
- Unknown exceptions → MCP internal error with details

### Threading Model

**Important**: MCP servers handle concurrent requests. Your connection manager uses `RLock` (thread-safe). Ensure:
- Connection manager is thread-safe (✅ you already did this)
- Tool execution is thread-safe
- No race conditions in tool registry

---

## LESSONS LEARNED FROM PREVIOUS TASKS

### Your Task 1.3 Excellence (A+ - 98.15%)
✅ **Process Compliance**: 150% deliverables (9/6 = bonus files)
✅ **Code Quality**: Professional singleton, thread safety, retry logic, error handling
✅ **Documentation**: Outstanding (335 lines total across 2 docs)
✅ **Communication**: Clear, comprehensive, actionable

**What Made It A+**:
- Exceeded requirements systematically
- Production-ready code quality
- Comprehensive testing (6 operations, 100% success)
- Excellent documentation with migration strategies

**Apply to Task 2.1**:
- Maintain this standard
- Focus on extensibility (easy to add tools)
- Document architecture decisions clearly
- Provide code templates for next tasks

### From Other Tasks
- **Task 1.2** (Codex - A, 93.2%): Excellent implementation, honest reporting
- **Task 1.1** (Gemini - B-, 80.7%): Good research, poor process compliance

### Mandatory Template Compliance
✅ **YOU MUST**:
1. Read `task_completion_report_template.md` BEFORE starting work
2. Review `docs/task_completion_reports/task_0.1_completion_report.md` (A+ reference)
3. Review your `docs/task_completion_reports/task_1.3_completion_report.md` (A+ reference)
4. Complete ALL 14 sections (see checklist below)

---

## TECHNICAL GUIDANCE

### MCP Server Skeleton (FastMCP Example)

```python
# hicad_mcp_server/server.py
from fastmcp import FastMCP
from .connection_manager import HiCADConnectionManager
from .tools import register_all_tools
import logging

# Initialize MCP server
mcp = FastMCP("HiCAD MCP Server", version="0.1.0")

# Connection manager singleton
connection_manager = None

@mcp.on_startup
async def startup():
    """Initialize HiCAD connection on server startup."""
    global connection_manager
    logging.info("Starting HiCAD MCP Server...")
    connection_manager = HiCADConnectionManager.get_instance()
    connection_manager.connect()
    logging.info("HiCAD connection established")

@mcp.on_shutdown
async def shutdown():
    """Cleanup on server shutdown."""
    global connection_manager
    if connection_manager:
        connection_manager.disconnect()
    logging.info("HiCAD MCP Server shutdown complete")

# Register tools
register_all_tools(mcp, connection_manager)

if __name__ == "__main__":
    mcp.run()
```

### Tool Registration Pattern

```python
# hicad_mcp_server/tools/version_tools.py
from fastmcp import Context, Tool

def register_version_tools(mcp, connection_manager):
    @mcp.tool()
    def hicad_get_version(context: Context) -> str:
        """Get HiCAD version information.

        Returns:
            str: HiCAD version string
        """
        try:
            session = connection_manager.get_session()
            version = session.Version
            return f"HiCAD {version}"
        except Exception as e:
            return f"Error: {str(e)}"

    @mcp.tool()
    def hicad_get_session_info(context: Context) -> dict:
        """Get current HiCAD session information.

        Returns:
            dict: Session state, connection health, loaded assemblies
        """
        # Implementation here
        pass
```

### Tool Schema Best Practices

Use JSON Schema for tool parameters:
```python
from pydantic import BaseModel, Field

class BeamParameters(BaseModel):
    profile: str = Field(..., description="Beam profile (e.g., 'IPE', 'HEB')")
    height: float = Field(..., description="Beam height in mm")
    length: float = Field(..., description="Beam length in mm")
    position: list[float] = Field([0, 0, 0], description="XYZ position")

@mcp.tool()
def hicad_create_beam(params: BeamParameters) -> dict:
    """Create a structural beam in HiCAD."""
    # Implementation using connection_manager
    pass
```

---

## VALIDATION PROCESS

### Validator: Claude Sonnet 4.5
When you complete this task, Sonnet 4.5 will validate:

1. **Deliverables**: All files present and in correct locations
2. **Success Criteria**: All 5 quantitative + 5 qualitative criteria met
3. **Template Compliance**: Completion report has all 14 sections
4. **Code Quality**: PEP 8, type hints, docstrings, test coverage
5. **MCP Protocol**: Server responds correctly to MCP requests
6. **Tool Functionality**: All tools execute successfully in integration tests

### Grading Rubric (From AI_PERFORMANCE_LOG.md)
- **Research/Coding Quality (40%)**: Server architecture, tool quality, connection integration
- **Process Compliance (30%)**: Template adherence, documentation, deliverables
- **Tool Use (15%)**: MCP framework usage, pythonnet integration, testing methodology
- **Communication (15%)**: Architecture docs, API reference, tool development guide

**Target Grade**: A (≥93%) - Match or exceed your Task 1.3 performance

---

## GETTING STARTED CHECKLIST

Before you begin:

1. **Read Context**:
   - [ ] `project_genesis.md` - Project constitution (MUST READ at session start)
   - [ ] `AI_coding_standards.md` - Behavioral rules (MUST READ at session start)
   - [ ] `SessionHandoff.md` - Current project state
   - [ ] Your `docs/task_completion_reports/task_1.3_completion_report.md` - Your A+ work
   - [ ] `task_completion_report_template.md` - Your report template

2. **Review Your Foundation**:
   - [ ] Read your `hicad_mcp_server/prototypes/connection_patterns.py` (447 lines)
   - [ ] Review your `api_operation_tests.py` for tool inspiration
   - [ ] Read your connection guide and compatibility report
   - [ ] Understand your singleton pattern, retry logic, error handling

3. **Choose MCP Framework**:
   - [ ] Research FastMCP vs official Python MCP SDK
   - [ ] Make decision based on requirements
   - [ ] Document choice with justification

4. **Design Server Architecture**:
   - [ ] Plan connection manager integration
   - [ ] Design tool registry structure
   - [ ] Plan error translation mapping
   - [ ] Create architecture diagram

5. **Implement Core Server**:
   - [ ] Create `server.py` with lifecycle hooks
   - [ ] Refactor `connection_patterns.py` → `connection_manager.py`
   - [ ] Implement tool registry system
   - [ ] Add error translation layer

6. **Implement Tools (5+ Required)**:
   - [ ] Tier 1 tools (version, session, assemblies) - 3 tools
   - [ ] Tier 2 tools (geometry) - 2-3 tools
   - [ ] Tool schemas with proper validation
   - [ ] Error handling for each tool

7. **Write Tests**:
   - [ ] Integration tests for server lifecycle
   - [ ] Integration tests for each tool
   - [ ] Error scenario tests
   - [ ] Performance tests (response times)

8. **Complete Documentation**:
   - [ ] Completion report (14/14 sections)
   - [ ] Server architecture doc with diagrams
   - [ ] Tool development guide
   - [ ] API reference for all tools

9. **Validation Prep**:
   - [ ] Run all tests (100% pass rate)
   - [ ] Code quality checks (black, mypy, ruff)
   - [ ] Collect evidence (logs, test output, examples)
   - [ ] Git commits with proper messages

---

## PROJECT STANDARDS REMINDER

### File Management (From AI_coding_standards.md)
- ❌ **NEVER DELETE FILES** - Move to `DELETED/` folder
- ❌ **NO PY FILES IN ROOT** - Use proper directory structure
- ✅ Organize code in `hicad_mcp_server/` subdirectories

### Code Standards
- **Python**: PEP 8, type hints, Google-style docstrings
- **Testing**: ≥85% coverage (pytest + pytest-cov)
- **Error Handling**: Graceful failures with clear messages
- **Logging**: Use Python `logging` module (not print statements)

### Git Commits
Use Conventional Commits format:
- `feat(server): Add MCP server core with FastMCP`
- `feat(tools): Add geometry creation tools`
- `test(integration): Add server lifecycle tests`
- `docs(architecture): Add server architecture diagram`

---

## OPEN QUESTIONS FOR YOU TO RESOLVE

1. **MCP Framework**: FastMCP vs official Python MCP SDK?
   - Evaluate both options
   - Document decision with pros/cons
   - Justify choice in completion report

2. **Tool Priority**: Which 5-10 tools to implement first?
   - Balance user value vs implementation complexity
   - Focus on demonstrating different API categories
   - Document tool selection rationale

3. **Connection Pooling**: Single connection vs pool?
   - Your singleton pattern assumes single connection
   - Is connection pooling needed for MCP server?
   - Document decision

4. **Error Granularity**: How detailed should MCP error responses be?
   - Balance security (don't expose internals) vs debugging (helpful messages)
   - Document error message strategy

5. **Async vs Sync**: Should tool execution be async?
   - MCP protocol supports async
   - HiCAD API may be synchronous
   - Document threading/async strategy

---

## CRITICAL SUCCESS FACTORS

### 1. Preserve Your Task 1.3 Quality
Your connection patterns are **reference quality**. Don't regress:
- Keep singleton pattern
- Keep thread safety (RLock)
- Keep retry logic
- Keep error handling hierarchy
- Add MCP-specific enhancements

### 2. Extensibility is Key
Task 2.2 (Additional Tools) will add 10+ more tools. Make it easy:
- Clear tool registration pattern
- Reusable error handling
- Code templates in documentation
- Minimal boilerplate per tool

### 3. Production-Ready from Day One
This isn't a prototype - this is the foundation:
- Proper logging (not print statements)
- Comprehensive error handling
- Configuration via .env files
- Health checks and monitoring hooks

### 4. Documentation Excellence
Your Task 1.3 docs were outstanding. Match that:
- Architecture diagrams (use ASCII art or describe clearly)
- Code examples for every pattern
- Clear troubleshooting sections
- Integration points documented

---

## COST OPTIMIZATION NOTE

**Why You Were Chosen**: You achieved A+ (98.15%) on Task 1.3 - the highest grade in the project. You built the foundation this server needs. You understand the architecture intimately. This task is a natural extension of your work.

**Budget Context**: Project targets $100-120 for 6-week development. This is the **critical path** task (blocks Phase 3 Testing and Phase 4 Integration). Expected to take 2-3 sessions.

**Parallel Work**: Gemini 3 Pro is working on Task 1.4 (RAG Database) simultaneously. No dependencies between tasks.

---

## NEXT TASK PREVIEW

After Task 2.1 validation passes:
- **Task 2.2**: Additional MCP Tools (10-15 more tools) - May delegate to GLM 4.7
- **Task 3.1**: Integration Testing (End-to-end workflows) - TBD

**Why Your Work Matters**: Every future tool will use your server architecture and connection manager. Quality here multiplies across the entire project.

---

## QUESTIONS OR BLOCKERS?

If you encounter:
- **MCP framework issues** → Try alternative framework, document attempts
- **Connection integration problems** → Review your Task 1.3 code, check lifecycle hooks
- **Tool execution failures** → Test with your `api_operation_tests.py` patterns first
- **Performance issues** → Profile, optimize, document findings

**Communication Protocol**: Update completion report with status as you progress. If task spans multiple sessions, update `SessionHandoff.md`.

---

## FINAL CHECKLIST BEFORE SUBMISSION

Before marking this task complete:

- [ ] MCP server starts and responds to protocol requests
- [ ] ≥5 tools implemented and tested
- [ ] Connection manager integrated (singleton pattern preserved)
- [ ] Error translation layer working
- [ ] Integration tests passing (≥90% success rate)
- [ ] Completion report complete (14/14 sections)
- [ ] Architecture documentation with diagrams
- [ ] Tool development guide with templates
- [ ] API reference for all tools
- [ ] All code committed with proper commit messages
- [ ] Evidence provided (test logs, examples)
- [ ] Code quality checks passing (black, mypy, ruff)
- [ ] Performance metrics collected (<5s for simple operations)

---

**END OF TASK 2.1 DELEGATION**

**Assigned To**: Qwen-Coder
**Validator**: Claude Sonnet 4.5
**Expected Grade**: A (≥93%) - Match your Task 1.3 excellence
**Estimated Duration**: 2-3 sessions
**Priority**: **CRITICAL PATH** - Blocks Phase 3 & Phase 4

**You built the foundation in Task 1.3. Now build the server on top of it. Your A+ quality is the project standard. Maintain it!**

---

## SPECIAL NOTES FOR THIS TASK

### Why This Task is Critical Path
- Blocks Phase 3 (Testing) - Can't test workflows without server
- Blocks Phase 4 (Integration) - Can't integrate with Qwen-Agent without server
- Foundation for all future tools (Task 2.2, 2.3, etc.)

### Risk Mitigation
If you encounter **show-stopping issues**:
1. Document the blocker clearly with evidence
2. Attempt 3+ different approaches
3. Escalate to Sonnet 4.5 with detailed analysis
4. DO NOT fabricate solutions or success

Honest reporting is more valuable than false success claims.

### Success Visualization
When done, the server should:
- Start with one command: `python hicad_mcp_server/server.py`
- Respond to MCP protocol requests
- Execute tools reliably
- Handle errors gracefully
- Be ready for 10+ more tools in Task 2.2

**Your Task 1.3 proved you can do this. Now scale it up! 🚀**
