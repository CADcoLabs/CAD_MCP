"""
Unit tests for token counter functionality in custom_web_ui.py
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from qwen_agent_config.custom_web_ui import HiCADWebUI
from qwen_agent.llm.schema import CONTENT, ROLE, USER


def test_token_estimation_basic():
    """Test basic token estimation with simple message."""
    # Create a mock agent
    class MockAgent:
        name = "test"
        description = "test"
        system_message = "You are a helpful assistant."
        function_map = {}

    ui = HiCADWebUI(agent=MockAgent())

    # Test with simple message
    history = [
        {ROLE: USER, CONTENT: [{"text": "Hello, how are you?"}]},
    ]

    token_count = ui._estimate_tokens(history)
    assert token_count > 0, "Token count should be positive"
    assert token_count < 1000, "Token count for short message should be small"


def test_token_estimation_empty():
    """Test token estimation with empty history."""
    class MockAgent:
        name = "test"
        description = "test"
        system_message = "You are a helpful assistant."
        function_map = {}

    ui = HiCADWebUI(agent=MockAgent())

    token_count = ui._estimate_tokens([])
    assert token_count > 0, "Token count should include system prompt"


def test_token_estimation_long_conversation():
    """Test token estimation with longer conversation."""
    class MockAgent:
        name = "test"
        description = "test"
        system_message = "You are a helpful assistant."
        function_map = {}

    ui = HiCADWebUI(agent=MockAgent())

    # Create a longer conversation
    long_text = "This is a test message. " * 500  # ~2000 tokens
    history = [
        {ROLE: USER, CONTENT: [{"text": long_text}]},
    ]

    token_count = ui._estimate_tokens(history)
    assert token_count > 100, "Token count should be substantial for long message"


def test_token_counter_rendering():
    """Test token counter HTML rendering with color coding."""
    class MockAgent:
        name = "test"
        description = "test"
        system_message = "You are a helpful assistant."
        function_map = {}

    ui = HiCADWebUI(agent=MockAgent())

    # Test low token count (green)
    html_low = ui._render_token_counter(5000)
    assert "low" in html_low
    assert "5,000" in html_low
    assert "32,768" in html_low

    # Test medium token count (yellow)
    html_medium = ui._render_token_counter(25000)
    assert "medium" in html_medium
    assert "25,000" in html_medium

    # Test high token count (red)
    html_high = ui._render_token_counter(30000)
    assert "high" in html_high
    assert "30,000" in html_high


def test_max_context_tokens():
    """Verify MAX_CONTEXT_TOKENS constant is set correctly."""
    assert HiCADWebUI.MAX_CONTEXT_TOKENS == 32768, "Qwen context window should be 32768"


if __name__ == "__main__":
    print("Running token counter tests...")
    test_token_estimation_basic()
    print("[OK] test_token_estimation_basic passed")

    test_token_estimation_empty()
    print("[OK] test_token_estimation_empty passed")

    test_token_estimation_long_conversation()
    print("[OK] test_token_estimation_long_conversation passed")

    test_token_counter_rendering()
    print("[OK] test_token_counter_rendering passed")

    test_max_context_tokens()
    print("[OK] test_max_context_tokens passed")

    print("\nAll token counter tests passed!")
