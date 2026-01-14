#!/usr/bin/env python3
"""
LM Studio Delegate MCP Server
A bridge for Claude Code <-> LM Studio two-way communication with task validation workflow.

This MCP server provides tools for:
- Quick queries to LM Studio (no file overhead)
- Formal task delegation with completion reports
- Task status tracking and validation
- Two-way communication (LM Studio can request Claude's help)
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
import logging

# Third-party imports
try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import Tool, TextContent
    import httpx
except ImportError:
    print("ERROR: Required packages not installed.", file=sys.stderr)
    print("Install with: pip install mcp httpx", file=sys.stderr)
    sys.exit(1)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Path(__file__).parent / "mcp_server.log"),
        logging.StreamHandler(sys.stderr)
    ]
)
logger = logging.getLogger("lm-studio-delegate")

# Configuration
LM_STUDIO_URL = os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1")
TASKS_DIR = Path(os.getenv("TASKS_DIR", Path(__file__).parent / "tasks"))

# Ensure task directories exist
for subdir in ["pending", "in_progress", "completed", "help_requests"]:
    (TASKS_DIR / subdir).mkdir(parents=True, exist_ok=True)

# Initialize MCP server
app = Server("lm-studio-delegate")


class LMStudioClient:
    """Client for communicating with LM Studio's OpenAI-compatible API."""

    def __init__(self, base_url: str):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=120.0)

    async def query(self, prompt: str, max_tokens: int = 2000, temperature: float = 0.7) -> str:
        """Send a query to LM Studio and return the response."""
        try:
            response = await self.client.post(
                f"{self.base_url}/chat/completions",
                json={
                    "model": "local-model",  # LM Studio ignores this but required by API
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": max_tokens,
                    "temperature": temperature
                }
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except httpx.HTTPError as e:
            logger.error(f"LM Studio API error: {e}")
            return f"ERROR: Failed to connect to LM Studio: {e}"
        except Exception as e:
            logger.error(f"Unexpected error querying LM Studio: {e}")
            return f"ERROR: {e}"

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()


# Global LM Studio client
lm_client = LMStudioClient(LM_STUDIO_URL)


class TaskManager:
    """Manages task lifecycle: creation, execution, completion, validation."""

    @staticmethod
    def generate_task_id() -> str:
        """Generate a unique task ID."""
        return datetime.now().strftime("task_%Y%m%d_%H%M%S")

    @staticmethod
    def create_task_spec(task_id: str, task_description: str, context: str = "") -> Path:
        """Create a task specification file."""
        spec_path = TASKS_DIR / "pending" / f"{task_id}_spec.json"
        spec_data = {
            "task_id": task_id,
            "created_at": datetime.now().isoformat(),
            "status": "pending",
            "task_description": task_description,
            "context": context,
            "delegated_by": "Claude Code (Sonnet 4.5)",
            "assigned_to": "LM Studio (Qwen3-4B-Instruct)"
        }

        with open(spec_path, 'w', encoding='utf-8') as f:
            json.dump(spec_data, f, indent=2)

        logger.info(f"Created task spec: {spec_path}")
        return spec_path

    @staticmethod
    async def execute_task(task_id: str) -> str:
        """Execute a task by delegating to LM Studio."""
        spec_path = TASKS_DIR / "pending" / f"{task_id}_spec.json"

        if not spec_path.exists():
            return f"ERROR: Task spec not found: {spec_path}"

        # Move to in_progress
        in_progress_path = TASKS_DIR / "in_progress" / f"{task_id}_spec.json"
        spec_path.rename(in_progress_path)

        # Read task spec
        with open(in_progress_path, 'r', encoding='utf-8') as f:
            spec_data = json.load(f)

        # Build prompt for LM Studio
        prompt = f"""You are a coding assistant working on a task delegated by Claude Code.

**TASK ID**: {task_id}
**TASK DESCRIPTION**:
{spec_data['task_description']}

**CONTEXT**:
{spec_data.get('context', 'No additional context provided.')}

**YOUR JOB**:
1. Complete the task as described
2. Provide a completion report in the following format:

## Task Completion Report

**Task ID**: {task_id}
**Status**: SUCCESS / PARTIAL / FAILED
**Summary**: [2-3 sentence summary of what you did]

### Deliverables
- [List what you created/modified]

### Evidence
```
[Code snippets, file paths, or proof of completion]
```

### Issues Encountered
- [Any problems or blockers, or "None"]

### Validation Instructions
[Tell Claude Code how to verify your work]

**IMPORTANT**: If you need help from Claude Code, include a section:
### Help Requested
[Describe what you need help with]

Begin your work now."""

        # Delegate to LM Studio
        logger.info(f"Delegating task {task_id} to LM Studio...")
        response = await lm_client.query(prompt, max_tokens=4000, temperature=0.3)

        # Save completion report
        completion_path = TASKS_DIR / "completed" / f"{task_id}_completion.md"
        with open(completion_path, 'w', encoding='utf-8') as f:
            f.write(response)

        # Move spec to completed
        completed_spec_path = TASKS_DIR / "completed" / f"{task_id}_spec.json"
        in_progress_path.rename(completed_spec_path)

        # Update spec status
        spec_data['status'] = 'completed'
        spec_data['completed_at'] = datetime.now().isoformat()
        with open(completed_spec_path, 'w', encoding='utf-8') as f:
            json.dump(spec_data, f, indent=2)

        logger.info(f"Task {task_id} completed. Report saved to {completion_path}")

        # Check if help was requested
        if "### Help Requested" in response or "[REQUEST_CLAUDE_HELP" in response:
            help_request_path = TASKS_DIR / "help_requests" / f"{task_id}_help.json"
            with open(help_request_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "task_id": task_id,
                    "requested_at": datetime.now().isoformat(),
                    "help_content": response
                }, f, indent=2)
            logger.info(f"Help requested by LM Studio for task {task_id}")
            return f"Task {task_id} completed with HELP REQUEST. See: {help_request_path}\n\nCompletion report: {completion_path}"

        return f"Task {task_id} completed successfully.\n\nCompletion report: {completion_path}\n\nPreview:\n{response[:500]}..."

    @staticmethod
    def get_task_status(task_id: str) -> dict:
        """Get the current status of a task."""
        # Check all directories
        for status_dir in ["pending", "in_progress", "completed"]:
            spec_path = TASKS_DIR / status_dir / f"{task_id}_spec.json"
            if spec_path.exists():
                with open(spec_path, 'r', encoding='utf-8') as f:
                    return json.load(f)

        return {"error": f"Task {task_id} not found"}

    @staticmethod
    def validate_task(task_id: str, validation_result: str, comments: str = "") -> str:
        """Validate a completed task and create validation report."""
        completion_path = TASKS_DIR / "completed" / f"{task_id}_completion.md"

        if not completion_path.exists():
            return f"ERROR: Task {task_id} not found in completed tasks"

        # Create validation report
        validation_path = TASKS_DIR / "completed" / f"{task_id}_validation.md"
        validation_content = f"""# Validation Report: {task_id}

**Validated By**: Claude Code (Sonnet 4.5)
**Validation Date**: {datetime.now().isoformat()}
**Result**: {validation_result}

## Validator Comments
{comments if comments else "No additional comments."}

## Next Steps
{"✅ Task approved. Proceed with next steps." if validation_result == "PASS" else "❌ Task requires revision. See comments above."}
"""

        with open(validation_path, 'w', encoding='utf-8') as f:
            f.write(validation_content)

        logger.info(f"Validation report created for task {task_id}: {validation_result}")
        return f"Validation report created: {validation_path}\n\nResult: {validation_result}"

    @staticmethod
    def list_pending_help_requests() -> list:
        """List all pending help requests from LM Studio."""
        help_dir = TASKS_DIR / "help_requests"
        return [f.name for f in help_dir.glob("*.json")]


# MCP Tool Handlers

@app.list_tools()
async def list_tools() -> list[Tool]:
    """List all available tools."""
    return [
        Tool(
            name="delegate_query",
            description="Send a quick query to LM Studio and get a direct response (no file overhead). Use for simple questions, code snippets, or format conversions.",
            inputSchema={
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "The prompt/question to send to LM Studio"
                    },
                    "max_tokens": {
                        "type": "integer",
                        "description": "Maximum tokens in response (default: 2000)",
                        "default": 2000
                    }
                },
                "required": ["prompt"]
            }
        ),
        Tool(
            name="delegate_task",
            description="Delegate a formal task to LM Studio with structured completion report. Use for coding tasks, file operations, or anything requiring validation.",
            inputSchema={
                "type": "object",
                "properties": {
                    "task_description": {
                        "type": "string",
                        "description": "Detailed description of the task to be completed"
                    },
                    "context": {
                        "type": "string",
                        "description": "Additional context, file paths, or requirements",
                        "default": ""
                    }
                },
                "required": ["task_description"]
            }
        ),
        Tool(
            name="get_task_status",
            description="Check the status of a delegated task (pending, in_progress, or completed).",
            inputSchema={
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "string",
                        "description": "The task ID to check"
                    }
                },
                "required": ["task_id"]
            }
        ),
        Tool(
            name="validate_task",
            description="Validate a completed task and create a validation report with PASS/FAIL result.",
            inputSchema={
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "string",
                        "description": "The task ID to validate"
                    },
                    "validation_result": {
                        "type": "string",
                        "description": "Validation result: PASS or FAIL",
                        "enum": ["PASS", "FAIL"]
                    },
                    "comments": {
                        "type": "string",
                        "description": "Validation comments and feedback",
                        "default": ""
                    }
                },
                "required": ["task_id", "validation_result"]
            }
        ),
        Tool(
            name="list_help_requests",
            description="List all pending help requests from LM Studio (two-way communication).",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="read_help_request",
            description="Read a specific help request from LM Studio.",
            inputSchema={
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "string",
                        "description": "The task ID of the help request"
                    }
                },
                "required": ["task_id"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool calls."""
    try:
        if name == "delegate_query":
            prompt = arguments["prompt"]
            max_tokens = arguments.get("max_tokens", 2000)
            response = await lm_client.query(prompt, max_tokens)
            return [TextContent(type="text", text=response)]

        elif name == "delegate_task":
            task_description = arguments["task_description"]
            context = arguments.get("context", "")

            # Create task spec
            task_id = TaskManager.generate_task_id()
            TaskManager.create_task_spec(task_id, task_description, context)

            # Execute task
            result = await TaskManager.execute_task(task_id)

            return [TextContent(
                type="text",
                text=f"Task delegated successfully!\n\n{result}"
            )]

        elif name == "get_task_status":
            task_id = arguments["task_id"]
            status = TaskManager.get_task_status(task_id)
            return [TextContent(type="text", text=json.dumps(status, indent=2))]

        elif name == "validate_task":
            task_id = arguments["task_id"]
            validation_result = arguments["validation_result"]
            comments = arguments.get("comments", "")

            result = TaskManager.validate_task(task_id, validation_result, comments)
            return [TextContent(type="text", text=result)]

        elif name == "list_help_requests":
            requests = TaskManager.list_pending_help_requests()
            if not requests:
                return [TextContent(type="text", text="No pending help requests.")]
            return [TextContent(type="text", text=f"Pending help requests:\n" + "\n".join(requests))]

        elif name == "read_help_request":
            task_id = arguments["task_id"]
            help_path = TASKS_DIR / "help_requests" / f"{task_id}_help.json"

            if not help_path.exists():
                return [TextContent(type="text", text=f"Help request for task {task_id} not found.")]

            with open(help_path, 'r', encoding='utf-8') as f:
                help_data = json.load(f)

            return [TextContent(type="text", text=json.dumps(help_data, indent=2))]

        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]

    except Exception as e:
        logger.error(f"Error in tool {name}: {e}", exc_info=True)
        return [TextContent(type="text", text=f"ERROR: {e}")]


async def main():
    """Run the MCP server."""
    logger.info("Starting LM Studio Delegate MCP Server...")
    logger.info(f"LM Studio URL: {LM_STUDIO_URL}")
    logger.info(f"Tasks directory: {TASKS_DIR}")

    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    finally:
        asyncio.run(lm_client.close())
