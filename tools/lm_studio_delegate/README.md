# LM Studio Delegate MCP Server

**A bidirectional bridge for Claude Code ↔ LM Studio task delegation with structured validation workflow.**

## Overview

This MCP (Model Context Protocol) server enables Claude Code to delegate tasks to LM Studio's local LLM (Qwen3-4B-Instruct) and receive structured completion reports. It supports:

✅ **Two-way communication** - LM Studio can request help from Claude Code
✅ **File-based task persistence** - Full audit trail for all tasks
✅ **Direct API calls** - Quick queries without file overhead
✅ **Structured validation workflow** - Formal task specs and completion reports

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Claude Code                          │
│                  (Sonnet 4.5 in VS Code)                │
└────────────────┬────────────────────────────────────────┘
                 │
                 │ MCP Protocol (stdio)
                 ↓
┌─────────────────────────────────────────────────────────┐
│            LM Studio Delegate MCP Server                │
│                  (This Project)                         │
│                                                         │
│  Tools:                                                 │
│  • delegate_query()       - Quick API calls            │
│  • delegate_task()        - Formal task delegation     │
│  • get_task_status()      - Check task progress        │
│  • validate_task()        - Review completion reports  │
│  • list_help_requests()   - Two-way communication      │
│  • read_help_request()    - Read help from LM Studio   │
└────────────────┬────────────────────────────────────────┘
                 │
                 │ HTTP (OpenAI-compatible API)
                 ↓
┌─────────────────────────────────────────────────────────┐
│                     LM Studio                           │
│              (http://localhost:1234/v1)                 │
│                                                         │
│           Qwen3-4B-Instruct (System 1 Speed)            │
└─────────────────────────────────────────────────────────┘
```

---

## Installation

### Prerequisites

1. **LM Studio** installed and running with a model loaded
   - Download: https://lmstudio.ai/
   - Recommended model: Qwen3-4B-Instruct
   - Ensure server is running on `http://localhost:1234/v1`

2. **Python 3.10+** installed

3. **Claude Code** CLI installed

### Setup Steps

#### 1. Install Python Dependencies

```bash
cd C:\Users\barrya\source\repos\LM_Studio_Delegate
pip install -r requirements.txt
```

#### 2. Verify LM Studio is Running

Open LM Studio and:
- Load Qwen3-4B-Instruct (or any other model)
- Start the server (Local Server tab)
- Verify it's running on port 1234

Test connectivity:
```bash
curl http://localhost:1234/v1/models
```

#### 3. MCP Configuration (Already Done!)

The file `C:\Users\barrya\.claude\mcp_config.json` has already been created with:

```json
{
  "mcpServers": {
    "lm-studio-delegate": {
      "command": "python",
      "args": ["C:\\Users\\barrya\\source\\repos\\LM_Studio_Delegate\\mcp_server.py"],
      "env": {
        "LM_STUDIO_URL": "http://localhost:1234/v1",
        "TASKS_DIR": "C:\\Users\\barrya\\source\\repos\\LM_Studio_Delegate\\tasks"
      },
      "disabled": false
    }
  }
}
```

#### 4. Restart Claude Code

After installation, restart your Claude Code session to load the MCP server.

---

## Usage

### Quick Query (No Files)

For simple, fast queries without task tracking:

```markdown
Claude, use delegate_query to ask LM Studio: "Write a Python function to parse JSON"
```

**Use cases:**
- Code snippets
- Quick questions
- Format conversions
- Simple explanations

---

### Formal Task Delegation (With Validation)

For tasks requiring structured completion reports:

```markdown
Claude, delegate this task to LM Studio:

Task: Create a simple HTTP server in Python
Context: Should listen on port 8080 and return "Hello World"
```

**Workflow:**
1. Claude creates task spec → `tasks/pending/task_XXXXXX_spec.json`
2. LM Studio receives task and works on it
3. LM Studio writes completion report → `tasks/completed/task_XXXXXX_completion.md`
4. Claude validates the report
5. Claude creates validation report → `tasks/completed/task_XXXXXX_validation.md`

**Use cases:**
- File creation/modification
- Test generation
- Simple scripts
- Structured coding tasks

---

### Two-Way Communication

If LM Studio encounters a problem, it can request help:

**In completion report:**
```markdown
### Help Requested
I'm stuck on implementing the authentication logic.
How should I handle JWT token validation?
```

**Claude checks for help:**
```markdown
Claude, check for help requests from LM Studio
```

Claude reads the help request and can provide guidance.

---

## Available Tools

### 1. `delegate_query`
**Purpose**: Quick queries without file overhead
**Parameters**:
- `prompt` (required): Question or task for LM Studio
- `max_tokens` (optional): Response length limit (default: 2000)

**Example**:
```
delegate_query("Write a regex to validate email addresses")
```

---

### 2. `delegate_task`
**Purpose**: Formal task delegation with completion report
**Parameters**:
- `task_description` (required): Detailed task description
- `context` (optional): Additional context, file paths, requirements

**Example**:
```
delegate_task(
  task_description="Create a Python script that reads a CSV and outputs JSON",
  context="CSV has columns: name, age, email. Output should be pretty-printed."
)
```

**Returns**: Task ID and completion report location

---

### 3. `get_task_status`
**Purpose**: Check task progress
**Parameters**:
- `task_id` (required): The task ID to check

**Returns**: JSON with task status (pending/in_progress/completed)

---

### 4. `validate_task`
**Purpose**: Validate completed task and create validation report
**Parameters**:
- `task_id` (required): Task to validate
- `validation_result` (required): "PASS" or "FAIL"
- `comments` (optional): Validation feedback

**Example**:
```
validate_task(
  task_id="task_20260114_120000",
  validation_result="PASS",
  comments="All tests passed. Code follows PEP 8 standards."
)
```

---

### 5. `list_help_requests`
**Purpose**: List pending help requests from LM Studio
**Parameters**: None

**Returns**: List of help request files

---

### 6. `read_help_request`
**Purpose**: Read a specific help request
**Parameters**:
- `task_id` (required): Task ID of help request

**Returns**: JSON with help request details

---

## File Structure

```
LM_Studio_Delegate/
├── mcp_server.py              # Main MCP server (DO NOT MODIFY while running)
├── config.json                # Configuration settings
├── requirements.txt           # Python dependencies
├── README.md                  # This file
├── mcp_server.log            # Server logs (auto-generated)
├── tasks/                     # Task lifecycle folders
│   ├── pending/              # Tasks waiting to be executed
│   ├── in_progress/          # Tasks currently being worked on
│   ├── completed/            # Finished tasks with reports
│   └── help_requests/        # LM Studio → Claude help requests
└── templates/                 # Reference templates
    ├── task_spec_template.json
    └── completion_report_template.md
```

---

## Task Lifecycle

```
1. CREATE TASK
   Claude: delegate_task(...)
   Result: tasks/pending/task_XXX_spec.json

2. EXECUTE TASK
   MCP Server: Moves to in_progress/
   LM Studio: Processes task
   Result: tasks/completed/task_XXX_completion.md

3. VALIDATE TASK
   Claude: Reviews completion report
   Claude: validate_task(task_id, "PASS", "comments")
   Result: tasks/completed/task_XXX_validation.md

4. NEXT STEPS
   If PASS → Proceed with workflow
   If FAIL → Create new task with corrections
```

---

## Configuration

### Environment Variables

Set in `C:\Users\barrya\.claude\mcp_config.json`:

- `LM_STUDIO_URL`: LM Studio API endpoint (default: `http://localhost:1234/v1`)
- `TASKS_DIR`: Task storage directory (default: `./tasks`)

### config.json Settings

```json
{
  "lm_studio": {
    "url": "http://localhost:1234/v1",
    "timeout_seconds": 120,
    "default_temperature": 0.7,
    "default_max_tokens": 2000
  },
  "tasks": {
    "auto_execute": false,
    "retain_completed_tasks": true
  },
  "logging": {
    "level": "INFO",
    "file": "mcp_server.log"
  }
}
```

---

## Troubleshooting

### Server won't start

**Problem**: `ERROR: Required packages not installed`
**Solution**: Run `pip install -r requirements.txt`

---

### Can't connect to LM Studio

**Problem**: `ERROR: Failed to connect to LM Studio`
**Solutions**:
1. Verify LM Studio is running: `curl http://localhost:1234/v1/models`
2. Check LM Studio port (should be 1234)
3. Ensure a model is loaded in LM Studio
4. Check firewall settings

---

### Tasks stuck in "in_progress"

**Problem**: Task never completes
**Solutions**:
1. Check `mcp_server.log` for errors
2. Verify LM Studio didn't crash
3. Manually move task back to pending:
   ```bash
   move tasks\in_progress\task_XXX_spec.json tasks\pending\
   ```

---

### MCP server not showing up in Claude Code

**Problem**: Tools not available
**Solutions**:
1. Verify `mcp_config.json` exists in `C:\Users\barrya\.claude\`
2. Restart Claude Code CLI
3. Check server logs: `tasks\mcp_server.log`
4. Test server manually:
   ```bash
   python mcp_server.py
   ```

---

## Integration with HiCAD Project

**IMPORTANT**: This is a **separate development tool**, NOT part of the HiCAD MCP server project.

| Aspect | LM Studio Delegate | HiCAD MCP Server |
|--------|-------------------|------------------|
| **Purpose** | Dev meta-tool for multi-agent workflow | Production HiCAD automation |
| **Location** | `LM_Studio_Delegate/` | `CAD_MCP/hicad_mcp_server/` |
| **Used by** | Claude Code (development) | Qwen-Agent (production) |
| **Consumer** | You + Claude Code | End users via Qwen3-7B |

**No conflicts** - They serve completely different purposes.

---

## Best Practices

### When to Use delegate_query vs delegate_task

**Use `delegate_query` for:**
- ✅ Code snippets < 50 lines
- ✅ Quick questions
- ✅ Format conversions
- ✅ Simple explanations

**Use `delegate_task` for:**
- ✅ File creation/modification
- ✅ Multi-step operations
- ✅ Anything requiring validation
- ✅ Tasks that might fail

---

### Writing Good Task Descriptions

**Good:**
```
Create a Python script named 'csv_to_json.py' that:
1. Reads 'input.csv' with columns: name, age, email
2. Converts to JSON array of objects
3. Writes to 'output.json' with pretty printing
4. Handles missing values as null
```

**Bad:**
```
Make a CSV converter
```

---

### Validation Criteria

Claude should validate by:
1. Reading the completion report
2. Checking if deliverables exist
3. Running verification commands
4. Confirming acceptance criteria met

**Example validation:**
```markdown
Task: Create hello_world.py

Claude validation:
1. ✅ File exists: hello_world.py
2. ✅ Runs without errors: python hello_world.py
3. ✅ Output matches: "Hello, World!"
4. ✅ Code follows PEP 8

Result: PASS
```

---

## Logs and Debugging

### Server Logs

Location: `mcp_server.log`

**Useful for:**
- Task execution timeline
- LM Studio API errors
- MCP protocol issues

**Example log entry:**
```
2026-01-14 12:00:00 - lm-studio-delegate - INFO - Created task spec: tasks/pending/task_20260114_120000_spec.json
2026-01-14 12:00:01 - lm-studio-delegate - INFO - Delegating task task_20260114_120000 to LM Studio...
2026-01-14 12:00:15 - lm-studio-delegate - INFO - Task task_20260114_120000 completed.
```

---

## Security Considerations

⚠️ **Local Only**: This server is designed for local development
⚠️ **No Authentication**: LM Studio API has no auth (localhost only)
⚠️ **File Access**: Server can read/write to tasks directory

**Recommendations:**
- Only run on trusted local machine
- Don't expose LM Studio port to network
- Review task descriptions before delegation

---

## Advanced Usage

### Custom Prompts for LM Studio

The server builds prompts automatically, but you can influence LM Studio's behavior through the task description:

```
delegate_task(
  task_description="Create a Python script...",
  context="IMPORTANT: Use type hints. Follow PEP 8. Include docstrings."
)
```

---

### Batch Task Processing

Create multiple tasks sequentially:

```markdown
Claude, delegate these 3 tasks to LM Studio:
1. Create utils.py with helper functions
2. Create tests.py with unit tests
3. Create README.md with documentation
```

Claude will create, execute, and validate each in order.

---

### Help Request Workflow

**LM Studio → Claude communication:**

1. LM Studio encounters issue
2. LM Studio includes help request in completion report
3. Server detects help request marker
4. Server creates `help_requests/task_XXX_help.json`
5. Claude checks for help: `list_help_requests()`
6. Claude reads request: `read_help_request(task_id)`
7. Claude provides guidance (via new task or direct response)

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2026-01-14 | Initial release |

---

## License

This is a development tool for the HiCAD AI Assistant project. Not for redistribution.

---

## Support

**Issues?** Contact the project maintainer or check:
- `mcp_server.log` for server errors
- LM Studio console for model errors
- `tasks/completed/` for completion reports

---

**END OF README**

Built with ❤️ for seamless Claude Code ↔ LM Studio workflows.
