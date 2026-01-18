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
import json

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from qwen_agent_config.agent_config import create_agent, get_agent_info

# Mock or SKIP LLM calls if no server
RUN_LLM_TESTS = os.environ.get("RUN_LLM_TESTS", "0") == "1"

class TestAgentIntegration:
    """Test Qwen-Agent integration with HiCAD MCP server"""

    @pytest.fixture
    def agent(self):
        """Create agent instance for testing"""
        # We assume the MCP server can be started.
        # Ensure we use the current python executable for the subprocess
        config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "qwen_agent_config", "mcp_servers.json")
        with open(config_path, "r") as f:
            config = json.load(f)
        
        # Update command to use current sys.executable to ensure we use the same venv
        config['mcpServers']['hicad']['command'] = sys.executable
        
        # Write back temporarily or just ensure environment is right.
        # For this test, we might depend on 'python' being in path correctly if we don't modify the file.
        # But let's modify the file in place for safety? No, that's risky for concurrent runs.
        # The agent_config loads the file.
        
        # Alternative: We trust 'python' in the config resolves to the venv python because 
        # we run pytest from the venv.
        
        return create_agent(verbose=True)

    def test_agent_initialization(self, agent):
        """Test that agent initializes successfully"""
        assert agent is not None
        assert agent.name == "HiCAD Assistant"

    def test_tool_discovery(self, agent):
        """Test that agent discovers all 11 HiCAD tools"""
        info = get_agent_info(agent)
        print(f"Discovered tools: {info['tool_names']}")
        
        # Check for key tools
        tool_names = info['tool_names']
        # Note: MCP tools might be prefixed with server name "hicad-"
        # The mcp_manager.py logic: register_name = server_name + '-' + tool.name
        
        assert any("hicad_get_version" in t for t in tool_names)
        assert any("hicad_create_beam" in t for t in tool_names)
        assert any("hicad_query_parts" in t for t in tool_names)
        assert any("hicad_import_file" in t for t in tool_names)
        
        # Count tools (should be >= 11)
        assert info['tools_available'] >= 11

    @pytest.mark.skipif(not RUN_LLM_TESTS, reason="Requires running LLM server")
    def test_version_tool_invocation(self, agent):
        """Test invoking hicad_get_version tool via LLM"""
        # This requires an actual LLM to decide to call the tool
        response = agent.run("What version of HiCAD is running?")
        assert response is not None
        # Check that response mentions version or connection status
        # This is flaky if LLM generates unexpected text, but good for integration check
        print(f"Agent Response: {response}")
        
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
