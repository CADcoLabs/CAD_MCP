"""
Qwen-Agent configuration for HiCAD AI Assistant

This module initializes the Qwen-Agent with:
1. MCP client connection to HiCAD MCP server
2. RAG database integration (from Task 1.4)
3. System prompt defining agent behavior
4. Local LLM configuration (LM Studio endpoint)
"""

import os
import json
import logging
from typing import Optional, Dict, Any, List
from qwen_agent.agents import Assistant
from qwen_agent.tools import MCPManager
from qwen_agent_config.hicad_rag_memory import HiCADRAGMemory

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Project paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_DIR = os.path.join(PROJECT_ROOT, "qwen_agent_config")
MCP_CONFIG_PATH = os.path.join(CONFIG_DIR, "mcp_servers.json")
SYSTEM_PROMPT_PATH = os.path.join(CONFIG_DIR, "system_prompt.txt")
RAG_INDEX_PATH = os.path.join(PROJECT_ROOT, "rag_data", "hicad_faiss.index")

def load_system_prompt() -> str:
    """Load system prompt from file"""
    if os.path.exists(SYSTEM_PROMPT_PATH):
        with open(SYSTEM_PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "You are a helpful assistant."

def expand_env_vars(obj: Any) -> Any:
    """Recursively expand environment variables in config objects"""
    if isinstance(obj, str):
        return os.path.expandvars(obj)
    elif isinstance(obj, dict):
        return {k: expand_env_vars(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [expand_env_vars(item) for item in obj]
    else:
        return obj

def create_agent(
    model_server: str = "http://localhost:1234/v1",  # LM Studio default
    model_name: str = "qwen3-7b-thinking",
    use_rag: bool = True,
    use_mcp: bool = True,
    allow_mcp_failure: bool = True,
    verbose: bool = True
) -> Assistant:
    """
    Create and configure the HiCAD AI Assistant agent

    Args:
        model_server: OpenAI-compatible API endpoint (LM Studio)
        model_name: Model identifier
        use_rag: Whether to enable RAG for HiCAD API knowledge
        use_mcp: Whether to load MCP tools
        allow_mcp_failure: Continue without MCP tools if MCP fails to load
        verbose: Enable debug logging

    Returns:
        Configured Qwen-Agent Assistant instance
    """
    if verbose:
        logger.setLevel(logging.DEBUG)

    # 1. Initialize MCP Tools
    mcp_tools = []
    if use_mcp and os.path.exists(MCP_CONFIG_PATH):
        try:
            with open(MCP_CONFIG_PATH, "r") as f:
                mcp_config = json.load(f)

            # Expand environment variables in config paths
            mcp_config = expand_env_vars(mcp_config)

            logger.info(f"Loading MCP config from {MCP_CONFIG_PATH}")
            mcp_manager = MCPManager()
            # initConfig returns a list of tool instances
            mcp_tools = mcp_manager.initConfig(mcp_config)
            logger.info(f"Loaded {len(mcp_tools)} MCP tools: {[t.name for t in mcp_tools]}")
        except Exception as e:
            logger.error(f"Failed to load MCP tools: {e}")
            if not allow_mcp_failure:
                raise
    else:
        if use_mcp:
            logger.warning(f"MCP config not found at {MCP_CONFIG_PATH}")

    # 2. Configure LLM
    llm_cfg = {
        "model": model_name,
        "model_server": model_server,
        "api_key": "not-needed",
        "generate_cfg": {
            "top_p": 0.8,
            "temperature": 0.7,
            "max_tokens": 2000,
            "repetition_penalty": 1.05,
        }
    }

    # 3. Configure RAG (Knowledge Base)
    # Qwen-Agent can use a custom knowledge base with pre-built FAISS index
    # We load the HiCAD RAG database built from Task 2.4

    rag_cfg = None
    rag_memory = None
    if use_rag:
        rag_config_path = os.path.join(CONFIG_DIR, "rag_config.json")
        if os.path.exists(rag_config_path):
            rag_memory = HiCADRAGMemory(rag_config_path)
            if rag_memory.available:
                logger.info("HiCAD RAG memory initialized")
            else:
                logger.warning("HiCAD RAG memory unavailable: %s", rag_memory.load_error)
        else:
            logger.warning(f"RAG config not found at {rag_config_path}")

    # 4. Load System Prompt
    system_prompt = load_system_prompt()

    runtime_status_lines = []
    if rag_memory is not None:
        rag_status = "available" if rag_memory.available else f"unavailable ({rag_memory.load_error})"
        runtime_status_lines.append(f"- RAG: {rag_status}")
    else:
        runtime_status_lines.append("- RAG: disabled")

    if mcp_tools:
        runtime_status_lines.append(f"- MCP tools loaded: {len(mcp_tools)}")
    else:
        runtime_status_lines.append("- MCP tools loaded: 0")

    if runtime_status_lines:
        status_block = "\nRuntime startup status:\n" + "\n".join(runtime_status_lines)
        system_prompt = f"{system_prompt}\n\n{status_block}"

    # 5. Create Agent
    agent = Assistant(
        llm=llm_cfg,
        function_list=mcp_tools,  # Pass MCP tools here
        system_message=system_prompt,
        name="HiCAD Assistant",
        description="AI assistant for HiCAD 2025 automation",
        rag_cfg=rag_cfg
    )

    if rag_memory is not None:
        agent.mem = rag_memory

    return agent

def get_agent_info(agent: Assistant) -> Dict[str, Any]:
    """Get agent configuration and available tools"""
    tools = agent.function_map.keys() if hasattr(agent, 'function_map') else []

    rag_index_file = os.path.join(PROJECT_ROOT, "rag_data", "qwen_rag.index")
    rag_enabled = os.path.exists(rag_index_file)
    rag_available = False
    rag_error = None
    rag_top_k = None

    mem = getattr(agent, "mem", None)
    if isinstance(mem, HiCADRAGMemory):
        rag_enabled = True
        rag_available = mem.available
        rag_error = mem.load_error
        rag_top_k = mem.top_k

    return {
        "name": agent.name,
        "description": agent.description,
        "tools_available": len(tools),
        "tool_names": list(tools),
        "rag_enabled": rag_enabled,
        "rag_available": rag_available,
        "rag_error": rag_error,
        "rag_top_k": rag_top_k,
        "rag_index_path": rag_index_file if rag_enabled else None
    }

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
        
        # We don't run a query here to avoid hanging if no LLM server is up
        # unless we mock it.

    except Exception as e:
        print(f"\n❌ Error initializing agent: {e}")
        import traceback
        traceback.print_exc()
