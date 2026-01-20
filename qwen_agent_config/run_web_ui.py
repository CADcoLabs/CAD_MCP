"""
Launch the Qwen-Agent web UI with HiCAD RAG integration.
"""

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from qwen_agent_config.agent_config import create_agent
from qwen_agent_config.custom_web_ui import HiCADWebUI


def _get_env(name: str, default: str) -> str:
    value = os.environ.get(name)
    return value if value else default


def main() -> None:
    model_server = _get_env("LM_STUDIO_URL", "http://localhost:1234/v1")
    model_name = _get_env("LM_STUDIO_MODEL", "qwen3-4b-instruct-2507")
    host = _get_env("QWEN_UI_HOST", "127.0.0.1")
    port = int(_get_env("QWEN_UI_PORT", "7860"))
    use_mcp = _get_env("HICAD_USE_MCP", "1") != "0"

    agent = create_agent(
        model_server=model_server,
        model_name=model_name,
        use_rag=True,
        use_mcp=use_mcp,
        allow_mcp_failure=True,
        verbose=True,
    )

    ui = HiCADWebUI(
        agent,
        chatbot_config={
            "input.placeholder": "Ask about HiCAD, APIs, or workflows...",
            "agent.selector.label": "Agents",
            "agent.selector.info": "Select an agent",
            "plugins.label": "Plugins",
            "suggestions.label": "Suggested prompts",
        },
    )
    ui.run(server_name=host, server_port=port)


if __name__ == "__main__":
    main()
