"""
Launch the Qwen-Agent web UI with HiCAD RAG integration.
"""

import logging
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from qwen_agent_config.agent_config import create_agent
from qwen_agent_config.custom_web_ui import HiCADWebUI

logger = logging.getLogger(__name__)


def _get_env(name: str, default: str, fallback: str | None = None) -> str:
    value = os.environ.get(name)
    if value:
        return value
    if fallback:
        fallback_value = os.environ.get(fallback)
        if fallback_value:
            return fallback_value
    return default


def _warn_if_llm_unreachable(model_server: str, model_name: str) -> None:
    """Lightweight connectivity check so we fail fast with a helpful message."""
    url = model_server.rstrip("/") + "/models"
    try:
        response = httpx.get(url, timeout=3.0)
    except httpx.ConnectError as exc:
        logger.error(
            "Cannot reach LLM server at %s (%s). Start LM Studio (or your OpenAI-compatible server) and ensure the port matches LM_STUDIO_URL/LOCAL_LLM_HOST.",
            model_server,
            exc,
        )
        return
    except httpx.RequestError as exc:
        logger.error("LLM server check failed: %s", exc)
        return

    if response.status_code == 401:
        logger.warning(
            "LLM server at %s is reachable but requires an API key (401). Set LM_STUDIO_API_KEY or LOCAL_LLM_API_KEY if needed.",
            model_server,
        )
        return

    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        logger.warning("LLM server responded with %s when querying /models: %s", response.status_code, exc)
        return

    try:
        payload = response.json()
    except ValueError:
        logger.warning("LLM server at %s returned non-JSON for /models; continuing anyway.", model_server)
        return

    available_models = []
    if isinstance(payload, dict):
        available_models = [
            model.get("id") for model in payload.get("data", []) if isinstance(model, dict)
        ]

    if model_name and available_models and model_name not in available_models:
        logger.warning(
            "Requested model '%s' not found on the server. Available: %s",
            model_name,
            ", ".join(available_models),
        )


def main() -> None:
    load_dotenv()

    model_server = _get_env("LM_STUDIO_URL", "http://localhost:1234/v1", fallback="LOCAL_LLM_HOST")
    initial_model = _get_env("LM_STUDIO_MODEL", "qwen3-vl-4b-thinking", fallback="QWEN_MODEL_NAME")
    host = _get_env("QWEN_UI_HOST", "127.0.0.1")
    port = int(_get_env("QWEN_UI_PORT", "7860"))
    use_mcp = _get_env("HICAD_USE_MCP", "1") != "0"

    _warn_if_llm_unreachable(model_server, initial_model)

    # Create agent factory for model switching
    def agent_factory(model_name: str):
        return create_agent(
            model_server=model_server,
            model_name=model_name,
            use_rag=True,
            use_mcp=use_mcp,
            allow_mcp_failure=True,
            verbose=True,
        )

    # Create initial agent
    agent = agent_factory(initial_model)

    ui = HiCADWebUI(
        agent,
        chatbot_config={
            "input.placeholder": "Ask about HiCAD, APIs, or workflows...",
            "agent.selector.label": "Agents",
            "agent.selector.info": "Select an agent",
            "plugins.label": "Plugins",
            "suggestions.label": "Suggested prompts",
            "current_model": initial_model,
        },
        agent_factory=agent_factory,
    )
    ui.run(server_name=host, server_port=port)


if __name__ == "__main__":
    main()
