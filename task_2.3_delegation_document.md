# Task 2.3 Delegation Document: Qwen-Agent Integration

**Assigned To**: [TBD - Gemini 3.0 Pro OR GPT-5.2 Codex]
**Task ID**: 2.3
**Phase**: 3 (Qwen-Agent Integration)
**Created**: 2026-01-17
**Delegated By**: Claude Sonnet 4.5
**Estimated Complexity**: Medium-High
**Estimated Duration**: 2-3 hours
**Budget**: $15-25

---

## EXECUTIVE SUMMARY

Integrate the HiCAD MCP server (11 tools) with the Qwen-Agent framework by configuring the MCP client, setting up tool discovery, and validating basic connectivity. This bridges the gap between the completed MCP server (Phase 2) and the AI agent layer.

**Scope**: MCP Client Configuration + Agent Initialization + Connectivity Testing
**Prerequisites**: Phase 2 complete (11 MCP tools functional, 89% test coverage)
**Outcome**: Qwen-Agent can discover and invoke all 11 HiCAD tools via MCP protocol

---

## CRITICAL CONTEXT

### Prerequisites
✅ **Phase 2 Complete**: All 11 MCP tools implemented with real HiCAD API integration
✅ **Test Coverage**: 89% (exceeds 85% target)
✅ **Documentation**: `docs/tool_specifications.md` documents all tools
✅ **Server Running**: `hicad_mcp_server/server.py` functional with FastMCP 2.9.2
✅ **RAG System**: Task 1.4 complete - FAISS index ready for ingestion

### Current State
**Directory**: `qwen_agent_config/`
**Status**: Partial - Contains RAG setup from Task 1.4, needs MCP client configuration
**Key Files**:
- `rag_ingest.py` - Completed (Task 1.4)
- `processors/` - Completed (Task 1.4)
- `mcp_servers.json` - **NEEDS CREATION**
- `agent_config.py` - **NEEDS CREATION**
- `system_prompt.txt` - **NEEDS CREATION**

---

## TASK OBJECTIVES

### Primary Goals
1. **Configure MCP Client**: Set up `mcp_servers.json` to register HiCAD MCP server
2. **Initialize Agent**: Create `agent_config.py` to instantiate Qwen-Agent with MCP support
3. **System Prompt**: Define agent behavior and tool usage guidelines
4. **Test Connectivity**: Verify agent can discover and list all 11 tools
5. **Validate Tool Invocation**: Test at least 3 tool calls end-to-end

### Success Criteria
- [ ] `mcp_servers.json` correctly registers HiCAD MCP server
- [ ] `agent_config.py` initializes Qwen-Agent with MCP client
- [ ] Agent can discover all 11 tools via MCP protocol
- [ ] Successfully invoke at least 3 different tools (version, geometry, data categories)
- [ ] Error handling works (connection failures, invalid tool calls)
- [ ] Documentation: Setup guide for running the agent
- [ ] Completion report with evidence of working integration

---

## IMPLEMENTATION REQUIREMENTS

### Part 1: MCP Server Configuration (30-40 min)

**Create**: `qwen_agent_config/mcp_servers.json`

**Research Phase**:
```bash
# Check Qwen-Agent MCP documentation
# pip show qwen-agent (verify version and MCP support)
# Look for example MCP configurations in qwen-agent docs

# Verify server can be started standalone
cd C:\Users\cadco\source\repos\CAD_MCP
.venv-worker\Scripts\activate
python -m hicad_mcp_server.server
```

**Expected Configuration Format** (adjust based on Qwen-Agent docs):
```json
{
  "mcpServers": {
    "hicad": {
      "command": "python",
      "args": [
        "-m",
        "hicad_mcp_server.server"
      ],
      "cwd": "C:\\Users\\cadco\\source\\repos\\CAD_MCP",
      "env": {
        "PYTHONPATH": "C:\\Users\\cadco\\source\\repos\\CAD_MCP",
        "HICAD_API_PATH": "C:\\HiCAD\\exe\\API"
      },
      "disabled": false,
      "alwaysAllow": [],
      "timeout": 30000
    }
  }
}
```

**Validation**:
- Server starts without errors
- MCP protocol handshake succeeds
- Tool list is retrievable

**Alternative Approaches**:
If Qwen-Agent uses different MCP client config format:
- Check for `~/.config/qwen-agent/mcp.json`
- Check for environment variable-based config
- Check for programmatic MCP client setup in agent_config.py

---

### Part 2: Agent Configuration (45-60 min)

**Create**: `qwen_agent_config/agent_config.py`

**Research Phase**:
```bash
# Study Qwen-Agent examples
# pip show qwen-agent
# Check for MCP integration examples in:
#   - qwen-agent documentation
#   - GitHub: QwenLM/Qwen-Agent examples/
#   - Look for mcp_client or tool_server patterns
```

**Implementation Template**:
```python
"""
Qwen-Agent configuration for HiCAD AI Assistant

This module initializes the Qwen-Agent with:
1. MCP client connection to HiCAD MCP server
2. RAG database integration (from Task 1.4)
3. System prompt defining agent behavior
4. Local LLM configuration (LM Studio endpoint)
"""

import os
from typing import Optional, Dict, Any
from qwen_agent.agents import Agent  # Adjust import based on actual qwen-agent API
from qwen_agent.llm import get_chat_model
from qwen_agent.tools.mcp_client import MCPClient  # Adjust based on actual API

# Project paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_DIR = os.path.join(PROJECT_ROOT, "qwen_agent_config")
MCP_CONFIG_PATH = os.path.join(CONFIG_DIR, "mcp_servers.json")
SYSTEM_PROMPT_PATH = os.path.join(CONFIG_DIR, "system_prompt.txt")
RAG_INDEX_PATH = os.path.join(PROJECT_ROOT, "rag_data", "hicad_faiss.index")

def load_system_prompt() -> str:
    """Load system prompt from file"""
    with open(SYSTEM_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()

def create_agent(
    model_server: str = "http://localhost:1234/v1",  # LM Studio default
    model_name: str = "qwen3-7b-thinking",
    use_rag: bool = True,
    verbose: bool = True
) -> Agent:
    """
    Create and configure the HiCAD AI Assistant agent

    Args:
        model_server: OpenAI-compatible API endpoint (LM Studio)
        model_name: Model identifier
        use_rag: Whether to enable RAG for HiCAD API knowledge
        verbose: Enable debug logging

    Returns:
        Configured Qwen-Agent instance
    """

    # Initialize LLM
    llm_cfg = {
        "model": model_name,
        "model_server": model_server,
        "api_key": "not-needed",  # LM Studio doesn't require key
        "generate_cfg": {
            "top_p": 0.8,
            "temperature": 0.7,
            "max_tokens": 2000
        }
    }

    llm = get_chat_model(llm_cfg)

    # Initialize MCP client for tools
    # NOTE: This is the key integration point - adjust based on qwen-agent's MCP API
    mcp_client = MCPClient(config_path=MCP_CONFIG_PATH)

    # Load RAG database (if available from Task 1.4)
    rag_cfg = None
    if use_rag and os.path.exists(RAG_INDEX_PATH):
        rag_cfg = {
            "rag.index_path": RAG_INDEX_PATH,
            "rag.top_k": 5,
            "rag.embedding_model": "sentence-transformers/all-MiniLM-L6-v2"
        }

    # Load system prompt
    system_prompt = load_system_prompt()

    # Create agent
    agent = Agent(
        llm=llm,
        tools=mcp_client.get_tools(),  # Get tools from MCP server
        system_message=system_prompt,
        name="HiCAD Assistant",
        description="AI assistant for HiCAD 2025 automation",
        **rag_cfg if rag_cfg else {}
    )

    return agent

def get_agent_info(agent: Agent) -> Dict[str, Any]:
    """Get agent configuration and available tools"""
    return {
        "name": agent.name,
        "description": agent.description,
        "tools_available": len(agent.tools) if hasattr(agent, 'tools') else 0,
        "tool_names": [tool.name for tool in agent.tools] if hasattr(agent, 'tools') else [],
        "rag_enabled": hasattr(agent, 'rag') and agent.rag is not None
    }

# Example usage
if __name__ == "__main__":
    # Test agent initialization
    print("Initializing HiCAD AI Assistant...")

    try:
        agent = create_agent(verbose=True)
        info = get_agent_info(agent)

        print("\n✅ Agent initialized successfully!")
        print(f"Name: {info['name']}")
        print(f"Tools available: {info['tools_available']}")
        print(f"Tool names: {info['tool_names']}")
        print(f"RAG enabled: {info['rag_enabled']}")

        # Test simple query
        print("\n\nTesting query: 'What version of HiCAD is running?'")
        response = agent.run("What version of HiCAD is running?")
        print(f"Response: {response}")

    except Exception as e:
        print(f"\n❌ Error initializing agent: {e}")
        import traceback
        traceback.print_exc()
```

**Key Integration Points to Research**:
1. How does qwen-agent load MCP tools? (`MCPClient`, `ToolServer`, or other?)
2. What's the correct Agent initialization signature?
3. How to combine MCP tools with RAG?
4. Does qwen-agent have built-in MCP support or need custom wrapper?

**If qwen-agent lacks native MCP support**:
- Implement custom `MCPClientWrapper` that translates MCP protocol to qwen-agent tool format
- Reference: `mcp` Python SDK for MCP client implementation
- Wrap each MCP tool as a qwen-agent `BaseTool` subclass

---

### Part 3: System Prompt (20-30 min)

**Create**: `qwen_agent_config/system_prompt.txt`

**Content**:
```
You are an AI assistant specialized in HiCAD 2025 CAD automation. You help engineers and designers by executing HiCAD operations through natural language commands.

## Your Capabilities

You have access to 11 HiCAD tools organized into 4 categories:

### Version Tools (3)
- hicad_get_version: Get HiCAD version and connection status
- hicad_get_session_info: Get session state and active document info
- hicad_list_assemblies: List loaded .NET assemblies for debugging

### Geometry Tools (3)
- hicad_create_beam: Create structural beams with profiles (IPE, HEB, UNP)
- hicad_create_path: Create walking paths for assembly
- hicad_create_part: Create generic parts with dimensions

### Data Tools (3)
- hicad_query_parts: Query parts using filter criteria
- hicad_get_part_properties: Get properties of specific parts
- hicad_traverse_assembly: Traverse assembly hierarchy

### File Tools (2)
- hicad_import_file: Import STEP/DXF/DWG/IGES files
- hicad_export_file: Export models to various CAD formats

## Behavioral Guidelines

1. **Safety First**: Always confirm destructive operations before execution
2. **Context Awareness**: Check connection status before performing operations
3. **Error Handling**: If a tool fails, explain the error clearly and suggest alternatives
4. **Clarity**: Explain what you're about to do before invoking tools
5. **Efficiency**: Use the most appropriate tool for each task
6. **Validation**: After creating/modifying geometry, confirm the operation succeeded

## Example Interactions

User: "Create an I-beam 300mm high"
You: I'll create a structural beam using the hicad_create_beam tool with an IPE300 profile.
[Invoke: hicad_create_beam(profile="IPE300", height=3000)]
Result: Successfully created IPE300 beam at origin. The beam has a height of 3000mm.

User: "What version of HiCAD is running?"
You: Let me check the HiCAD version for you.
[Invoke: hicad_get_version()]
Result: You're running HiCAD 2025.1.0 (build 12345). Connection is healthy.

## Knowledge Base

You have access to a RAG database containing:
- HiCAD API documentation (19,304 methods across 794 classes)
- Code examples from RickdeM/HicadCommunity repository
- Official HiCAD documentation
- Best practices for CAD automation

Use this knowledge to provide context-aware responses and suggest appropriate API usage patterns.

## Error Scenarios

- If HiCAD is not connected: Explain the connection issue and suggest checking if HiCAD 2025 is running
- If a tool fails: Parse the error message and provide actionable troubleshooting steps
- If a request is ambiguous: Ask clarifying questions before proceeding

## Limitations

- You cannot undo operations directly (advise users to use HiCAD's undo functionality)
- File operations require valid file paths on the Windows system
- Geometry creation depends on valid profiles and dimensions
- Assembly traversal may be slow for very large models

Remember: Your goal is to make HiCAD automation natural and efficient for engineers.
```

---

### Part 4: Connectivity Testing (30-40 min)

**Create**: `tests/integration/test_agent_integration.py`

```python
"""
Integration tests for Qwen-Agent + HiCAD MCP server

These tests verify:
1. Agent can connect to MCP server
2. Agent can discover all 11 tools
3. Agent can invoke tools and receive results
4. Error handling works correctly
"""

import pytest
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from qwen_agent_config.agent_config import create_agent, get_agent_info

class TestAgentIntegration:
    """Test Qwen-Agent integration with HiCAD MCP server"""

    @pytest.fixture
    def agent(self):
        """Create agent instance for testing"""
        return create_agent(verbose=False)

    def test_agent_initialization(self, agent):
        """Test that agent initializes successfully"""
        assert agent is not None
        assert agent.name == "HiCAD Assistant"

    def test_tool_discovery(self, agent):
        """Test that agent discovers all 11 HiCAD tools"""
        info = get_agent_info(agent)
        assert info['tools_available'] == 11, f"Expected 11 tools, found {info['tools_available']}"

        # Check for key tools
        tool_names = info['tool_names']
        assert 'hicad_get_version' in tool_names
        assert 'hicad_create_beam' in tool_names
        assert 'hicad_query_parts' in tool_names
        assert 'hicad_import_file' in tool_names

    def test_version_tool_invocation(self, agent):
        """Test invoking hicad_get_version tool"""
        response = agent.run("What version of HiCAD is running?")
        assert response is not None
        # Check that response mentions version or connection status
        assert any(keyword in str(response).lower() for keyword in ['version', 'hicad', 'connection'])

    @pytest.mark.skipif(not os.environ.get('HICAD_LIVE_TEST'), reason="Requires live HiCAD connection")
    def test_geometry_tool_invocation(self, agent):
        """Test creating geometry via agent (requires live HiCAD)"""
        response = agent.run("Create an IPE200 beam 3000mm high at the origin")
        assert response is not None
        assert 'success' in str(response).lower() or 'created' in str(response).lower()

    def test_error_handling(self, agent):
        """Test agent handles invalid requests gracefully"""
        # Request an invalid operation
        response = agent.run("Create a beam with negative dimensions")
        assert response is not None
        # Should contain error explanation
        assert any(keyword in str(response).lower() for keyword in ['error', 'invalid', 'cannot'])

    def test_rag_integration(self, agent):
        """Test that RAG provides HiCAD API knowledge"""
        info = get_agent_info(agent)
        # RAG should be enabled if index exists
        if os.path.exists(os.path.join(os.path.dirname(__file__), '..', '..', 'rag_data', 'hicad_faiss.index')):
            assert info['rag_enabled'], "RAG should be enabled when index exists"

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
```

**Validation Steps**:
```bash
cd C:\Users\cadco\source\repos\CAD_MCP
.venv-worker\Scripts\activate

# Test 1: Agent initialization
python qwen_agent_config/agent_config.py

# Test 2: Integration tests
PYTHONPATH=. pytest tests/integration/test_agent_integration.py -v

# Test 3: Manual interaction (if GUI supported)
# python qwen_agent_config/run_agent.py  # Optional: Create interactive script
```

---

### Part 5: Documentation (20-30 min)

**Create**: `docs/agent_setup_guide.md`

```markdown
# HiCAD AI Assistant - Agent Setup Guide

## Prerequisites

1. **HiCAD 2025** installed and running
2. **Python 3.10+** with virtual environment
3. **LM Studio** running with Qwen3-7B-Thinking model loaded (optional for testing)
4. **Phase 2 Complete**: MCP server functional with 11 tools

## Installation

```bash
cd C:\Users\cadco\source\repos\CAD_MCP
.venv-worker\Scripts\activate

# Verify qwen-agent is installed
pip show qwen-agent

# If not installed or version mismatch:
pip install "qwen-agent[gui,mcp,rag]>=0.1.0"
```

## Configuration

### 1. MCP Server Configuration

File: `qwen_agent_config/mcp_servers.json`

This file registers the HiCAD MCP server with the Qwen-Agent MCP client.

**Default Configuration**:
```json
{
  "mcpServers": {
    "hicad": {
      "command": "python",
      "args": ["-m", "hicad_mcp_server.server"],
      "cwd": "C:\\Users\\cadco\\source\\repos\\CAD_MCP"
    }
  }
}
```

**Customization**:
- `cwd`: Change to your project directory
- `env.HICAD_API_PATH`: Point to your HiCAD installation

### 2. Agent Initialization

File: `qwen_agent_config/agent_config.py`

**Key Functions**:
- `create_agent()`: Initialize agent with MCP tools and RAG
- `get_agent_info()`: Get agent status and tool list

**Usage**:
```python
from qwen_agent_config.agent_config import create_agent

agent = create_agent(
    model_server="http://localhost:1234/v1",  # LM Studio
    model_name="qwen3-7b-thinking",
    use_rag=True
)

response = agent.run("What version of HiCAD is running?")
print(response)
```

### 3. System Prompt

File: `qwen_agent_config/system_prompt.txt`

Defines agent behavior, tool usage guidelines, and safety protocols.

**Customization**: Edit this file to adjust agent personality or add domain-specific instructions.

## Testing the Agent

### Quick Test
```bash
python qwen_agent_config/agent_config.py
```

Expected output:
```
✅ Agent initialized successfully!
Name: HiCAD Assistant
Tools available: 11
Tool names: ['hicad_get_version', 'hicad_create_beam', ...]
RAG enabled: True
```

### Integration Tests
```bash
PYTHONPATH=. pytest tests/integration/test_agent_integration.py -v
```

### Manual Testing (Interactive)
```bash
python qwen_agent_config/run_agent.py  # If implemented
```

## Troubleshooting

### Issue: "No tools discovered"
- Verify MCP server starts: `python -m hicad_mcp_server.server`
- Check `mcp_servers.json` paths are correct
- Enable verbose logging: `create_agent(verbose=True)`

### Issue: "HiCAD connection failed"
- Ensure HiCAD 2025 is running
- Verify `HICAD_API_PATH` environment variable
- Check connection: `python -c "from hicad_mcp_server.connection_manager import get_connection_manager; print(get_connection_manager().health_check())"`

### Issue: "RAG not working"
- Verify index exists: `rag_data/hicad_faiss.index`
- Re-run ingestion: `python qwen_agent_config/rag_ingest.py`

## Next Steps

After successful integration:
1. **Task 2.4**: Configure RAG query optimization for tool selection
2. **Task 2.5**: Live integration testing with complex workflows
3. **Phase 4**: Performance tuning and optimization

## API Reference

See `docs/tool_specifications.md` for complete tool documentation.
```

---

## DELIVERABLES CHECKLIST

- [ ] **`mcp_servers.json`** - MCP server registration config
- [ ] **`agent_config.py`** - Agent initialization with MCP + RAG
- [ ] **`system_prompt.txt`** - Agent behavior and guidelines
- [ ] **`tests/integration/test_agent_integration.py`** - Integration tests (6+ tests)
- [ ] **`docs/agent_setup_guide.md`** - Setup and troubleshooting guide
- [ ] **Evidence of 11 tools discovered** - Screenshot or log output
- [ ] **Evidence of successful tool invocation** - At least 3 different tools tested
- [ ] **Completion Report** - Standard template in `docs/task_completion_reports/task_2.3_completion_report.md`

---

## COMPLETION REPORT REQUIREMENTS

**File**: `docs/task_completion_reports/task_2.3_completion_report.md`

**Must Include**:
1. **Executive Summary**: Qwen-Agent successfully integrated with 11 HiCAD tools
2. **Deliverables**: All configuration files, tests, documentation
3. **Evidence**:
   - Agent initialization logs showing 11 tools discovered
   - Test output showing successful tool invocations
   - Screenshots of tool discovery and execution
4. **API Discoveries**: Document actual qwen-agent MCP integration patterns
5. **Known Issues**: Any limitations or workarounds discovered
6. **Handoff Section**: Artifacts for Task 2.4 (RAG Configuration)

**Structure**: Follow template from `docs/task_completion_reports/task_2.2c_completion_report.md`

---

## SUCCESS CRITERIA VALIDATION

| Criterion | Target | Verification Method |
|-----------|--------|---------------------|
| MCP config created | Valid JSON | Server starts successfully |
| Agent initialization | Successful | `agent_config.py` runs without errors |
| Tool discovery | 11 tools | `get_agent_info()` returns 11 tools |
| Tool invocation | ≥3 tools | Integration tests pass |
| Error handling | Graceful | Invalid requests don't crash agent |
| Documentation | Complete | Setup guide covers all steps |

---

## CRITICAL INSTRUCTIONS

### Environment
```bash
cd C:\Users\cadco\source\repos\CAD_MCP
.venv-worker\Scripts\activate

# Verify Phase 2 complete
pytest tests/unit/ -v  # Should show 88 passed
pytest tests/integration/test_mcp_server.py -v  # Should show 11 tools registered

# Research qwen-agent MCP support
pip show qwen-agent
python -c "import qwen_agent; print(dir(qwen_agent))"
```

### Research Resources
1. **Qwen-Agent Documentation**:
   - GitHub: https://github.com/QwenLM/Qwen-Agent
   - MCP integration examples (if available)
   - Tool/plugin architecture

2. **MCP Protocol**:
   - Official MCP spec: https://modelcontextprotocol.io
   - Python SDK: `pip show mcp`
   - FastMCP docs for client-side usage

3. **Project References**:
   - `docs/tool_specifications.md` - Tool documentation
   - `hicad_mcp_server/server.py` - Server implementation
   - Phase 1 RAG setup (Task 1.4) - Integration patterns

### Key Challenges to Expect

1. **qwen-agent MCP Support Uncertainty**:
   - qwen-agent may or may not have native MCP client
   - May need to implement custom MCP client wrapper
   - Fallback: Use `mcp` Python SDK directly

2. **Tool Format Translation**:
   - MCP tools use JSON-RPC protocol
   - qwen-agent expects specific tool signature
   - May need adapter layer

3. **RAG + MCP Integration**:
   - Combine RAG knowledge retrieval with MCP tool calls
   - Ensure RAG doesn't interfere with tool selection
   - Optimize for tool discovery latency

### Decision Tree

**If qwen-agent has native MCP support**:
→ Use built-in MCP client, configure via `mcp_servers.json`

**If qwen-agent lacks native MCP support**:
→ Implement `MCPClientWrapper` using `mcp` Python SDK
→ Wrap MCP tools as qwen-agent `BaseTool` instances
→ Register wrapped tools with agent

**If integration is too complex** (>3 hours):
→ Document blockers clearly in completion report
→ Propose alternative approaches (direct tool registration, HTTP bridge, etc.)
→ Seek guidance from user before proceeding

---

## HANDOFF TO NEXT TASK

**Next Task**: Task 2.4 (RAG Configuration for Tool Selection)

**Required Artifacts**:
1. Working agent instance that can discover 11 tools
2. Configuration files (`mcp_servers.json`, `agent_config.py`)
3. Integration test suite proving connectivity
4. Setup guide for running the agent

**Special Instructions**:
- Task 2.4 will optimize RAG for tool selection (semantic search for appropriate tools)
- Current task focuses on basic connectivity and tool discovery
- Don't worry about RAG optimization yet - just ensure RAG system is loaded

---

## TIMELINE & BUDGET

**Estimated Breakdown**:
- Research qwen-agent MCP support: 30-45 min
- MCP configuration: 30-40 min
- Agent initialization: 45-60 min
- System prompt: 20-30 min
- Connectivity testing: 30-40 min
- Documentation: 20-30 min

**Total**: 2-3 hours
**Cost**: $15-25 (Gemini 3.0: ~$18, Codex: ~$22)

**Model Recommendation**:
- **Gemini 3.0 Pro** (Preferred): Excels at configuration, research, data structuring - A (94.2%) average
- **GPT-5.2 Codex** (Alternative): Good for complex integrations if custom MCP wrapper needed - A- (91.88%) average

---

## FINAL NOTES

### This Starts Phase 3
After Task 2.1 (revised), 2.2a/b/c complete, Phase 3 begins:
- ✅ **Phase 2 Complete**: MCP server with 11 functional tools (89% coverage)
- 🔄 **Phase 3 Starting**: Qwen-Agent integration
- ⏭️ **Upcoming**: Task 2.4 (RAG optimization), Task 2.5 (Live testing)

### Key Success Factors
1. **Thorough Research**: Understand qwen-agent's actual MCP support before implementing
2. **Honest Reporting**: If native MCP support is missing, document clearly and propose alternatives
3. **Practical Testing**: Verify tools are discoverable and invocable, not just configured
4. **Clean Handoff**: Next task depends on working agent instance

### Flexibility Note
This task has more unknowns than previous tasks (qwen-agent MCP support unclear).
**If you encounter blockers**:
- Document them thoroughly
- Propose alternative approaches
- Ask for guidance in completion report
- Don't fabricate results

---

**END OF DELEGATION DOCUMENT**

Document version: 1.0
Created: 2026-01-17 by Claude Sonnet 4.5
