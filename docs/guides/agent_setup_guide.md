# HiCAD AI Assistant - Agent Setup Guide

## Prerequisites

1. **HiCAD 2025** installed and running
2. **Python 3.10+** with virtual environment (`.venv-worker`)
3. **LM Studio** running with Qwen3-7B-Thinking model loaded (optional for testing)
4. **Phase 2 Complete**: MCP server functional with 11 tools

## Installation

```bash
cd C:\Users\cadco\source\repos\CAD_MCP
.venv-worker\Scripts\activate

# Verify qwen-agent is installed
pip show qwen-agent

# If not installed or version mismatch:
# Note: Requires mcp>=1.24.0 and pydantic>=2.11.7 for compatibility
pip install "qwen-agent[gui,mcp,rag]>=0.0.31"
pip install "mcp>=1.24.0" "pydantic>=2.11.7"
```

## Configuration

### 1. MCP Server Configuration

File: `qwen_agent_config/mcp_servers.json`

This file registers the HiCAD MCP server with the Qwen-Agent MCP client.
**Crucial**: Use absolute paths with forward slashes `/` to avoid JSON escaping issues.

**Default Configuration**:
```json
{
  "mcpServers": {
    "hicad": {
      "command": "C:/Users/cadco/source/repos/CAD_MCP/.venv-worker/scripts/python.exe",
      "args": [
        "-m",
        "hicad_mcp_server.server",
        "--stdio"
      ],
      "cwd": "C:/Users/cadco/source/repos/CAD_MCP",
      "env": {
        "PYTHONPATH": "C:/Users/cadco/source/repos/CAD_MCP",
        "HICAD_API_PATH": "C:/HiCAD/exe/API"
      },
      "disabled": false,
      "timeout": 30000
    }
  }
}
```

**Customization**:
- `command`: Point to the `python.exe` in your virtual environment.
- `cwd`: Project root directory.
- `env.HICAD_API_PATH`: HiCAD API installation path.
- `args`: Must include `--stdio` for Qwen-Agent compatibility.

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
Tool names: ['hicad-hicad_get_version', 'hicad-hicad_create_beam', ...]
RAG enabled: False
```

### Integration Tests
```bash
PYTHONPATH=. pytest tests/integration/test_agent_integration.py -v
```

## Troubleshooting

### Issue: "Connection closed" or "Failed in initializing MCP tools"
- **Cause**: Server failed to start or crashed immediately.
- **Fix**: Check that `mcp_servers.json` has `--stdio` in args. Check `cwd` and `env` paths. Ensure HiCAD API path is correct.

### Issue: "FastMCP.run_stdio_async() got an unexpected keyword argument 'host'"
- **Cause**: Running in Stdio mode but passing host/port arguments.
- **Fix**: Ensure `--stdio` flag is passed and `server.py` logic handles it (implemented in Task 2.3).

### Issue: "No module named qwen_agent"
- **Cause**: Environment not activated or package missing.
- **Fix**: Activate `.venv-worker` and install requirements.

### Issue: "Dependency resolution exceeded maximum depth"
- **Cause**: Conflict between `qwen-agent` dependencies and `fastmcp`.
- **Fix**: Install `qwen-agent` first, then explicitly upgrade `mcp` and `pydantic`.

## Next Steps

1. **Task 2.4**: Configure RAG query optimization for tool selection.
2. **Task 2.5**: Live integration testing with complex workflows.

