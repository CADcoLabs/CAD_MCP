"""
Custom WebUI wrapper for the HiCAD assistant.
"""

from __future__ import annotations

import os
import pprint
import re
import time
from pathlib import Path
from typing import Dict, List, Optional, Union, Callable, Tuple, Any

from qwen_agent import Agent, MultiAgentHub
from qwen_agent.agents.user_agent import PENDING_USER_INPUT
from qwen_agent.gui.gradio_utils import format_cover_html
from qwen_agent.gui.utils import (
    convert_fncall_to_text,
    convert_history_to_chatbot,
    get_avatar_image,
)
from qwen_agent.llm.base import ModelServiceError
from qwen_agent.llm.schema import CONTENT, FILE, NAME, ROLE, USER, Message
from qwen_agent.log import logger
from qwen_agent.utils.utils import print_traceback

CUSTOM_CSS = """
/* ============================================
   HiCAD Assistant - Modern Full-Height UI
   ============================================ */

/* Root & Body - Full viewport height */
html, body {
  height: 100%;
  margin: 0;
  overflow: hidden !important;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  background: #0a0e1a;
}

/* Gradio container overrides */
.gradio-container,
.gradio-container > .wrap,
.gradio-container > .contain,
.gradio-container > .container,
.gradio-container > .main {
  height: 100% !important;
  max-height: 100% !important;
  overflow: hidden !important;
  padding: 0 !important;
  box-sizing: border-box !important;
  margin: 0 auto !important;
  max-width: 100vw !important;
  width: 100% !important;
  display: flex !important;
  justify-content: center !important;
  align-items: stretch !important;
}

/* ============================================
   Layout Root - Main Container
   ============================================ */
.layout-root {
  height: 100vh !important;
  max-height: 100vh !important;
  width: 100% !important;
  max-width: 100vw !important;
  overflow: hidden !important;
  min-height: 0 !important;
  align-items: stretch !important;
  background: linear-gradient(145deg, #0d1117 0%, #161b22 50%, #0d1117 100%);
  position: relative;
  margin: 0 auto !important;
}

/* Subtle grid pattern overlay */
.layout-root::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-image:
    linear-gradient(rgba(255, 255, 255, 0.02) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.02) 1px, transparent 1px);
  background-size: 50px 50px;
  pointer-events: none;
  z-index: 0;
}

/* ============================================
   Chat Column - Left Panel
   ============================================ */
.chat-column {
  display: flex !important;
  flex-direction: column !important;
  height: 100% !important;
  min-height: 0 !important;
  gap: 0 !important;
  background: rgba(13, 17, 23, 0.6) !important;
  border-right: 1px solid rgba(48, 54, 61, 0.5) !important;
  position: relative;
  z-index: 1;
  backdrop-filter: blur(10px);
}

/* Chatbot holder - Main chat area */
.chatbot-holder {
  flex: 1 1 auto !important;
  min-height: 0 !important;
  padding: 20px !important;
  overflow: hidden !important;
}

.chatbot-holder .gradio-container,
.chatbot-holder .gr-box {
  height: 100% !important;
  min-height: 0 !important;
}

/* Chat panel - Chatbot styling */
.chat-panel {
  display: flex !important;
  flex-direction: column !important;
  flex: 1 1 auto !important;
  min-height: 0 !important;
  overflow: hidden !important;
  border-radius: 16px !important;
  background: rgba(22, 27, 34, 0.8) !important;
  border: 1px solid rgba(48, 54, 61, 0.6) !important;
  box-shadow:
    0 8px 32px rgba(0, 0, 0, 0.4),
    inset 0 1px 0 rgba(255, 255, 255, 0.05) !important;
  backdrop-filter: blur(20px);
}

.chatbot-fixed-height {
  min-height: 200px !important;
}

.chat-panel .bubble-wrap,
.chat-panel .panel-wrap {
  height: 100% !important;
  min-height: 0 !important;
}

/* ============================================
   Input Controls
   ============================================ */
.input-row {
  align-items: center !important;
  gap: 12px !important;
  padding: 16px 20px 20px 20px !important;
  flex: 0 0 auto !important;
  background: rgba(13, 17, 23, 0.8) !important;
  border-top: 1px solid rgba(48, 54, 61, 0.5) !important;
  backdrop-filter: blur(10px);
}

.chat-input {
  flex: 0 0 auto !important;
}

/* Token counter row */
.token-counter-row {
  display: flex !important;
  justify-content: center !important;
  width: 100% !important;
  padding: 0 20px 20px 20px !important;
  flex: 0 0 auto !important;
  background: rgba(13, 17, 23, 0.8) !important;
}

/* Token counter */
.token-counter {
  font-size: 13px !important;
  font-weight: 500 !important;
  text-align: center !important;
  padding: 0 20px !important;
  margin: 0 !important;
  height: 44px !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  overflow: hidden !important;
}

.token-counter.low {
  color: #3fb950 !important;
}

.token-counter.medium {
  color: #d29922 !important;
}

.token-counter.high {
  color: #f85149 !important;
  animation: warning-pulse 1.5s ease-in-out infinite !important;
}

@keyframes warning-pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.8; transform: scale(1.02); }
}

/* ============================================
   Buttons
   ============================================ */
/* Send button */
.send-btn button {
  min-width: 100px !important;
  height: 48px !important;
  padding: 0 24px !important;
  border-radius: 10px !important;
  font-weight: 600 !important;
  font-size: 14px !important;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
  box-shadow:
    0 4px 12px rgba(56, 139, 253, 0.3),
    0 2px 4px rgba(0, 0, 0, 0.2) !important;
  background: linear-gradient(135deg, #388bfd 0%, #1f6feb 100%) !important;
  border: 1px solid rgba(56, 139, 253, 0.5) !important;
}

.send-btn button:hover {
  transform: translateY(-2px) !important;
  box-shadow:
    0 8px 20px rgba(56, 139, 253, 0.4),
    0 4px 8px rgba(0, 0, 0, 0.3) !important;
  background: linear-gradient(135deg, #4dabf7 0%, #339af0 100%) !important;
}

.send-btn button:active {
  transform: translateY(0) !important;
  box-shadow:
    0 2px 8px rgba(56, 139, 253, 0.3),
    0 1px 2px rgba(0, 0, 0, 0.2) !important;
}

/* Clear button */
.clear-btn button {
  min-width: 85px !important;
  height: 44px !important;
  padding: 0 18px !important;
  border-radius: 10px !important;
  font-weight: 500 !important;
  font-size: 14px !important;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2) !important;
  background: rgba(48, 54, 61, 0.8) !important;
  border: 1px solid rgba(110, 118, 129, 0.5) !important;
  color: #c9d1d9 !important;
}

.clear-btn button:hover {
  transform: translateY(-1px) !important;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
  background: rgba(65, 72, 81, 0.9) !important;
  border-color: rgba(139, 148, 158, 0.6) !important;
}

/* Upload button */
.upload-btn button,
.upload-btn .file-upload {
  height: 44px !important;
  min-width: 95px !important;
  padding: 0 18px !important;
  border-radius: 10px !important;
  font-weight: 500 !important;
  font-size: 14px !important;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2) !important;
  background: rgba(48, 54, 61, 0.8) !important;
  border: 1px solid rgba(110, 118, 129, 0.5) !important;
  color: #c9d1d9 !important;
}

.upload-btn button:hover,
.upload-btn .file-upload:hover {
  transform: translateY(-1px) !important;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
  background: rgba(65, 72, 81, 0.9) !important;
  border-color: rgba(139, 148, 158, 0.6) !important;
}

/* ============================================
   Side Column - Right Sidebar
   ============================================ */
.side-column {
  display: flex !important;
  flex-direction: column !important;
  height: 100% !important;
  min-height: 0 !important;
  overflow-y: auto !important;
  overflow-x: hidden !important;
  background: rgba(13, 17, 23, 0.4) !important;
  padding: 20px !important;
  gap: 20px !important;
  position: relative;
  z-index: 1;
  backdrop-filter: blur(10px);
}

/* Custom scrollbar for sidebar */
.side-column::-webkit-scrollbar {
  width: 8px;
}

.side-column::-webkit-scrollbar-track {
  background: rgba(22, 27, 34, 0.5);
  border-radius: 4px;
}

.side-column::-webkit-scrollbar-thumb {
  background: rgba(48, 54, 61, 0.8);
  border-radius: 4px;
}

.side-column::-webkit-scrollbar-thumb:hover {
  background: rgba(65, 72, 81, 0.9);
}

/* ============================================
   Model Selector
   ============================================ */
.model-selector-wrapper {
  margin-bottom: 0 !important;
}

.model-selector-wrapper > div {
  background: rgba(22, 27, 34, 0.8) !important;
  border: 1px solid rgba(48, 54, 61, 0.6) !important;
  border-radius: 12px !important;
  padding: 14px !important;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2) !important;
}

.model-selector-wrapper > div:hover {
  background: rgba(30, 36, 43, 0.9) !important;
  border-color: rgba(88, 166, 255, 0.4) !important;
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.3) !important;
}

.model-selector-wrapper label {
  color: #f0f6fc !important;
  font-weight: 600 !important;
  font-size: 14px !important;
  letter-spacing: 0.02em !important;
}

.model-selector-wrapper .info {
  color: #8b949e !important;
  font-size: 12px !important;
}

/* ============================================
   Status Panel
   ============================================ */
.status-wrapper {
  padding: 0 !important;
  width: 100% !important;
}

.status-bar {
  display: flex !important;
  flex-direction: column !important;
  gap: 10px !important;
  align-items: stretch !important;
  margin: 0 !important;
}

.status-pill {
  display: flex !important;
  align-items: center !important;
  gap: 12px !important;
  background: rgba(22, 27, 34, 0.8) !important;
  border: 1px solid rgba(48, 54, 61, 0.6) !important;
  border-radius: 12px !important;
  padding: 14px 16px !important;
  min-width: 220px !important;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2) !important;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
}

.status-pill:hover {
  background: rgba(30, 36, 43, 0.9) !important;
  border-color: rgba(88, 166, 255, 0.3) !important;
  transform: translateX(4px) !important;
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.3) !important;
}

.status-dot {
  width: 14px !important;
  height: 14px !important;
  border-radius: 9999px !important;
  display: inline-block !important;
  box-shadow: 0 0 12px currentColor !important;
  animation: pulse 2s ease-in-out infinite !important;
  flex-shrink: 0 !important;
}

@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.7; transform: scale(0.95); }
}

.status-text {
  display: flex !important;
  flex-direction: column !important;
  gap: 3px !important;
  flex: 1 !important;
}

.status-label {
  font-weight: 600 !important;
  font-size: 14px !important;
  color: #f0f6fc !important;
  letter-spacing: 0.02em !important;
}

.status-detail {
  font-size: 12px !important;
  color: #8b949e !important;
  line-height: 1.4 !important;
}

/* Status refresh button */
.status-refresh-btn {
  align-self: center !important;
  margin-left: auto !important;
  margin-top: 10px !important;
}

.status-refresh-btn button {
  height: 38px !important;
  padding: 0 18px !important;
  border-radius: 10px !important;
  font-weight: 500 !important;
  font-size: 13px !important;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2) !important;
  background: rgba(48, 54, 61, 0.8) !important;
  border: 1px solid rgba(110, 118, 129, 0.5) !important;
  color: #c9d1d9 !important;
}

.status-refresh-btn button:hover {
  transform: translateY(-1px) !important;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
  background: rgba(65, 72, 81, 0.9) !important;
  border-color: rgba(139, 148, 158, 0.6) !important;
}

/* ============================================
   Logos & Info Section
   ============================================ */
.logos-info-section {
  text-align: center !important;
  padding: 0 !important;
  background: rgba(22, 27, 34, 0.8) !important;
  border: 1px solid rgba(48, 54, 61, 0.6) !important;
  border-radius: 16px !important;
  padding: 24px 20px !important;
  box-shadow:
    0 8px 24px rgba(0, 0, 0, 0.3),
    inset 0 1px 0 rgba(255, 255, 255, 0.05) !important;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
  backdrop-filter: blur(20px);
}

.logos-info-section:hover {
  background: rgba(30, 36, 43, 0.9) !important;
  border-color: rgba(88, 166, 255, 0.3) !important;
  transform: translateY(-4px) !important;
  box-shadow:
    0 12px 32px rgba(0, 0, 0, 0.4),
    inset 0 1px 0 rgba(255, 255, 255, 0.08) !important;
}

/* Logo container - Stacked layout */
.logo-container {
  display: flex !important;
  flex-direction: column !important;
  align-items: center !important;
  justify-content: center !important;
  gap: 15px !important;
  margin-bottom: 20px !important;
  position: relative !important;
  min-height: 140px !important;
}

/* Mullets logo - Top layer */
.mullets-logo {
  max-width: 100% !important;
  height: auto !important;
  max-height: 70px !important;
  object-fit: contain !important;
  filter: drop-shadow(0 4px 8px rgba(0, 0, 0, 0.3)) !important;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
  position: relative !important;
  z-index: 2 !important;
  margin-bottom: 0 !important;
}

.mullets-logo:hover {
  transform: scale(1.08) translateY(-2px) !important;
  filter: drop-shadow(0 8px 16px rgba(0, 0, 0, 0.4)) !important;
}

/* ISD logo - Bottom layer */
.isd-logo {
  max-width: 100% !important;
  height: auto !important;
  max-height: 60px !important;
  object-fit: contain !important;
  filter: drop-shadow(0 4px 8px rgba(0, 0, 0, 0.3)) !important;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
  position: relative !important;
  z-index: 1 !important;
  margin-top: 0 !important;
}

.isd-logo:hover {
  transform: scale(1.08) translateY(-2px) !important;
  filter: drop-shadow(0 8px 16px rgba(0, 0, 0, 0.4)) !important;
}

/* Agent title */
.agent-title {
  font-size: 18px !important;
  font-weight: 700 !important;
  color: #f0f6fc !important;
  line-height: 1.4 !important;
  letter-spacing: 0.03em !important;
  margin-bottom: 6px !important;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.3) !important;
}

/* Agent subtitle */
.agent-subtitle {
  font-size: 13px !important;
  font-weight: 400 !important;
  color: #8b949e !important;
  line-height: 1.5 !important;
}

/* HiCAD icon wrapper */
.hicad-icon-wrapper {
  display: flex !important;
  justify-content: center !important;
  margin-bottom: 10px !important;
}

.hicad-icon {
  width: 48px !important;
  height: 48px !important;
  object-fit: contain !important;
}

/* ============================================
   Responsive Design
   ============================================ */
@media (max-width: 1200px) {
  .layout-root {
    flex-direction: column !important;
  }
  
  .chat-column {
    border-right: none !important;
    border-bottom: 1px solid rgba(48, 54, 61, 0.5) !important;
  }
  
  .side-column {
    max-height: 40vh !important;
  }
}

/* ============================================
   Additional Polish
   ============================================ */

/* Focus states for accessibility */
*:focus-visible {
  outline: 2px solid rgba(56, 139, 253, 0.6) !important;
  outline-offset: 2px !important;
}

/* Smooth transitions for all interactive elements */
button, .file-upload, select, input {
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
}

/* Text selection color */
::selection {
  background: rgba(56, 139, 253, 0.3) !important;
  color: #f0f6fc !important;
}

/* ============================================
   Pre-Ask Mode: Panel Creation Dialogs
   ============================================ */

.pre_ask_modal {
  position: fixed;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  background: linear-gradient(135deg, rgba(22, 27, 34, 0.98) 0%, rgba(30, 36, 43, 0.98) 100%);
  border: 2px solid #388bfd;
  border-radius: 16px;
  padding: 32px;
  z-index: 2000;
  min-width: 450px;
  max-width: 600px;
  box-shadow:
    0 25px 50px rgba(0, 0, 0, 0.8),
    inset 0 1px 0 rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(20px);
}

.pre_ask_modal h2 {
  margin-top: 0;
  color: #f0f6fc;
  font-size: 18px;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.pre_ask_modal .option-item {
  padding: 12px 16px;
  margin: 8px 0;
  background: rgba(48, 54, 61, 0.6);
  border: 1px solid rgba(88, 166, 255, 0.2);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.pre_ask_modal .option-item:hover {
  background: rgba(48, 54, 61, 0.9);
  border-color: #388bfd;
}

.pre_ask_modal button {
  margin-top: 12px;
  padding: 10px 20px;
  border-radius: 8px;
  font-weight: 500;
  transition: all 0.25s;
}

/* Edge selection visual */
.edge-selection-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin: 20px 0;
  padding: 16px;
  background: rgba(13, 17, 23, 0.6);
  border-radius: 8px;
}

.edge-button {
  padding: 12px;
  text-align: center;
  border: 2px solid rgba(88, 166, 255, 0.3);
  border-radius: 8px;
  background: rgba(22, 27, 34, 0.8);
  color: #c9d1d9;
  cursor: pointer;
  transition: all 0.2s;
  font-weight: 500;
}

.edge-button:hover {
  border-color: #388bfd;
  background: rgba(48, 54, 61, 0.9);
}

.edge-button.selected {
  background: #388bfd;
  border-color: #388bfd;
  color: #ffffff;
}
"""


def _load_base_css() -> str:
    try:
        import qwen_agent.gui.web_ui as base_web_ui
    except Exception:
        return ""

    css_path = (
        Path(base_web_ui.__file__).resolve().parent / "assets" / "appBot.css"
    )
    try:
        return css_path.read_text(encoding="utf-8")
    except OSError:
        return ""


class HiCADWebUI:
    """A customized chatbot UI for the HiCAD assistant."""

    MAX_CONTEXT_TOKENS = 32768  # Qwen context window

    def __init__(
        self,
        agent: Union[Agent, MultiAgentHub, List[Agent]],
        chatbot_config: Optional[dict] = None,
        agent_factory: Optional[Callable[[str], Union[Agent, MultiAgentHub]]] = None,
    ) -> None:
        chatbot_config = chatbot_config or {}

        if isinstance(agent, MultiAgentHub):
            self.agent_list = [agent for agent in agent.nonuser_agents]
            self.agent_hub = agent
        elif isinstance(agent, list):
            self.agent_list = agent
            self.agent_hub = None
        else:
            self.agent_list = [agent]
            self.agent_hub = None

        self.agent_factory = agent_factory  # For reinitializing with different model
        self.current_model = chatbot_config.get("current_model", "qwen3-vl-4b-thinking")

        user_name = chatbot_config.get("user.name", "user")
        self.user_config = {
            "name": user_name,
            "avatar": chatbot_config.get(
                "user.avatar",
                get_avatar_image(user_name),
            ),
        }

        # Load HiCAD icon for agent avatar in chatbot
        hicad_icon_path = Path(__file__).resolve().parent.parent / "docs" / "images" / "HiCAD.ico"
        if hicad_icon_path.exists():
            hicad_avatar = str(hicad_icon_path)
        else:
            hicad_avatar = None

        self.agent_config_list = [
            {
                "name": agent.name,
                "avatar": chatbot_config.get(
                    "agent.avatar",
                    hicad_avatar if hicad_avatar else get_avatar_image(agent.name),
                ),
                "description": agent.description or "I'm a helpful assistant.",
            }
            for agent in self.agent_list
        ]

        self.input_placeholder = chatbot_config.get(
            "input.placeholder", "Ask about HiCAD, APIs, or workflows..."
        )
        self.prompt_suggestions = chatbot_config.get("prompt.suggestions", [])
        self.verbose = chatbot_config.get("verbose", False)

        self.labels = {
            "agent_selector_label": chatbot_config.get(
                "agent.selector.label", "Agents"
            ),
            "agent_selector_info": chatbot_config.get(
                "agent.selector.info", "Select an agent"
            ),
            "plugins_label": chatbot_config.get("plugins.label", "Plugins"),
            "suggestions_label": chatbot_config.get(
                "suggestions.label", "Suggested prompts"
            ),
        }

        # Phase 3: Pre-Ask Mode caching
        self._base_sheets_cache = None
        self._cache_timestamp = None
        self.CACHE_TTL = 900  # 15 minutes in seconds

        # Diagnostic logging
        self._log_file = Path(__file__).resolve().parent.parent / "logs" / "PANEL_CREATION_LOG.txt"
        self._log_to_file("="*80)
        self._log_to_file("HiCAD Panel Creation Diagnostic Log - Session Started")
        self._log_to_file("="*80)

    def _log_to_file(self, message: str) -> None:
        """Write diagnostic message to log file with timestamp."""
        try:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            log_line = f"[{timestamp}] {message}\n"
            with open(self._log_file, "a", encoding="utf-8") as f:
                f.write(log_line)
        except Exception as e:
            logger.warning(f"Failed to write diagnostic log: {e}")

    def _estimate_tokens(self, history: List[Message]) -> int:
        """Estimate token count from conversation history.

        Uses tiktoken if available, otherwise falls back to char/4 approximation.
        """
        try:
            import tiktoken
            encoding = tiktoken.get_encoding("cl100k_base")  # GPT-4 tokenizer (similar to Qwen)

            # Concatenate all message content
            full_text = ""
            for msg in history:
                content = msg.get(CONTENT, [])
                if isinstance(content, list):
                    for item in content:
                        if isinstance(item, dict) and "text" in item:
                            full_text += item["text"] + "\n"
                        elif isinstance(item, str):
                            full_text += item + "\n"
                elif isinstance(content, str):
                    full_text += content + "\n"

            # Add system prompt estimate (loaded from file)
            system_prompt = getattr(self.agent_list[0], "system_message", "")
            full_text = system_prompt + "\n" + full_text

            return len(encoding.encode(full_text))
        except ImportError:
            # Fallback: rough approximation (1 token ≈ 4 chars)
            full_text = ""
            for msg in history:
                content = msg.get(CONTENT, [])
                if isinstance(content, list):
                    for item in content:
                        if isinstance(item, dict) and "text" in item:
                            full_text += item["text"]
                        elif isinstance(item, str):
                            full_text += item
                elif isinstance(content, str):
                    full_text += content

            system_prompt = getattr(self.agent_list[0], "system_message", "")
            full_text = system_prompt + full_text

            return len(full_text) // 4

    def _render_token_counter(self, token_count: int) -> str:
        """Render token counter with color coding."""
        percentage = (token_count / self.MAX_CONTEXT_TOKENS) * 100

        if token_count < 20000:
            color_class = "low"
        elif token_count < 28000:
            color_class = "medium"
        else:
            color_class = "high"

        return (
            f'<div class="token-counter {color_class}">'
            f'Tokens: {token_count:,} / {self.MAX_CONTEXT_TOKENS:,} ({percentage:.1f}%)'
            f'</div>'
        )

    """
    Run the chatbot.

    Args:
        messages: The chat history.
    """

    def run(
        self,
        messages: List[Message] = None,
        share: bool = False,
        server_name: str = None,
        server_port: int = None,
        concurrency_limit: int = 10,
        enable_mention: bool = False,
        **kwargs,
    ):
        self.run_kwargs = kwargs

        from qwen_agent.gui.gradio_dep import gr, mgr, ms

        customTheme = gr.themes.Default(
            primary_hue=gr.themes.utils.colors.blue,
            radius_size=gr.themes.utils.sizes.radius_none,
        )

        base_css = _load_base_css()
        combined_css = f"{base_css}\n{CUSTOM_CSS}" if base_css else CUSTOM_CSS

        # Set custom favicon using base64 data URL (Gradio 5.x compatible)
        from pathlib import Path
        import base64
        favicon_path = Path(__file__).resolve().parent.parent / "docs" / "images" / "HiCAD.ico"
        custom_head = ""
        if favicon_path.exists():
            with open(favicon_path, "rb") as f:
                favicon_b64 = base64.b64encode(f.read()).decode()
                custom_head = f'<link rel="icon" type="image/x-icon" href="data:image/x-icon;base64,{favicon_b64}">'

        with gr.Blocks(
            css=combined_css,
            theme=customTheme,
            title="HiCAD Assistant",
            head=custom_head if custom_head else None,
        ) as demo:
            history = gr.State([])
            with ms.Application():
                with gr.Row(elem_classes="layout-root", equal_height=True):
                    with gr.Column(scale=9, elem_classes="chat-column"):
                        with gr.Column(elem_classes="chatbot-holder"):
                            chatbot = mgr.Chatbot(
                                value=convert_history_to_chatbot(messages=messages),
                                avatar_images=[
                                    self.user_config,
                                    self.agent_config_list,
                                ],
                                avatar_image_width=80,
                                flushing=False,
                                show_copy_button=True,
                                elem_classes="chat-panel chatbot-fixed-height",
                                latex_delimiters=[
                                    {"left": "\\(", "right": "\\)", "display": True},
                                    {
                                        "left": "\\begin{equation}",
                                        "right": "\\end{equation}",
                                        "display": True,
                                    },
                                    {
                                        "left": "\\begin{align}",
                                        "right": "\\end{align}",
                                        "display": True,
                                    },
                                    {
                                        "left": "\\begin{alignat}",
                                        "right": "\\end{alignat}",
                                        "display": True,
                                    },
                                    {
                                        "left": "\\begin{gather}",
                                        "right": "\\end{gather}",
                                        "display": True,
                                    },
                                    {
                                        "left": "\\begin{CD}",
                                        "right": "\\end{CD}",
                                        "display": True,
                                    },
                                    {"left": "\\[", "right": "\\]", "display": True},
                                ],
                            )

                        with gr.Row(elem_classes="input-row", equal_height=True):
                            input = gr.Textbox(
                                placeholder=self.input_placeholder,
                                lines=1,
                                max_lines=4,
                                autofocus=True,
                                elem_classes="chat-input",
                                show_label=False,
                                scale=12,
                            )
                            send_btn = gr.Button(
                                "Send",
                                variant="primary",
                                size="sm",
                                scale=1,
                                elem_classes="send-btn",
                            )

                        with gr.Row(elem_classes="token-counter-row"):
                            clear_btn = gr.Button(
                                "Clear",
                                variant="secondary",
                                size="sm",
                                scale=1,
                                elem_classes="clear-btn",
                            )
                            token_counter = gr.HTML(
                                value=self._render_token_counter(0),
                                elem_classes="token-counter",
                            )
                            uploader = gr.UploadButton(
                                "Upload",
                                file_count="multiple",
                                type="filepath",
                                variant="secondary",
                                elem_classes="upload-btn",
                                scale=1,
                            )

                    with gr.Column(scale=3, elem_classes="side-column"):
                        # Model selector
                        model_selector = gr.Dropdown(
                            choices=[
                                ("Qwen3 VL 4B Thinking (Default)", "qwen3-vl-4b-thinking"),
                                ("Qwen3 4B Instruct (Faster)", "qwen3-4b-instruct-2507"),
                            ],
                            value=self.current_model,
                            label="Model",
                            info="Select LLM model (clears conversation)",
                            interactive=True,
                            elem_classes="model-selector-wrapper",
                        )

                        status_html = gr.HTML(
                            value=self._render_status_html(self._probe_status()),
                            elem_classes="status-wrapper",
                        )
                        status_refresh = gr.Button(
                            "Refresh status",
                            variant="secondary",
                            size="sm",
                            elem_classes="status-refresh-btn",
                        )
                        status_refresh.click(
                            fn=self._refresh_status,
                            inputs=None,
                            outputs=status_html,
                            queue=False,
                        )
                        demo.load(self._refresh_status, None, status_html, queue=False)

                        if len(self.agent_list) > 1:
                            agent_selector = gr.Dropdown(
                                [
                                    (agent.name, i)
                                    for i, agent in enumerate(self.agent_list)
                                ],
                                label=self.labels["agent_selector_label"],
                                info=self.labels["agent_selector_info"],
                                value=0,
                                interactive=True,
                            )

                        agent_info_block = self._create_agent_info_block()

                        if self.prompt_suggestions:
                            gr.Examples(
                                label=self.labels["suggestions_label"],
                                examples=self.prompt_suggestions,
                                inputs=[input],
                            )

                    if len(self.agent_list) > 1:
                        agent_selector.change(
                            fn=self.change_agent,
                            inputs=[agent_selector],
                            outputs=[
                                agent_selector,
                                agent_info_block,
                            ],
                            queue=False,
                        )

                    def bind_send(trigger):
                        chain = trigger(
                            fn=self.add_text,
                            inputs=[input, uploader, chatbot, history],
                            outputs=[input, chatbot, history],
                            queue=False,
                        )
                        if len(self.agent_list) > 1 and enable_mention:
                            chain = chain.then(
                                self.add_mention,
                                [chatbot, agent_selector],
                                [chatbot, agent_selector],
                            ).then(
                                self.agent_run,
                                [chatbot, history, agent_selector],
                                [chatbot, history, agent_selector],
                            )
                        else:
                            chain = chain.then(
                                self.agent_run,
                                [chatbot, history],
                                [chatbot, history],
                            )
                        chain.then(self.flushed, None, [input])
                        chain.then(
                            fn=self.update_token_counter,
                            inputs=[history],
                            outputs=[token_counter],
                            queue=False,
                        )

                    bind_send(input.submit)
                    bind_send(send_btn.click)

                    clear_btn.click(
                        fn=self.clear_history,
                        inputs=None,
                        outputs=[chatbot, history, token_counter],
                        queue=False,
                    )

                    model_selector.change(
                        fn=self.switch_model,
                        inputs=[model_selector],
                        outputs=[chatbot, history, token_counter, model_selector],
                        queue=False,
                    )
            demo.load(None)

        # Get docs/images directory for allowed_paths
        from pathlib import Path
        docs_images_path = str(Path(__file__).resolve().parent.parent / "docs" / "images")

        demo.queue(default_concurrency_limit=concurrency_limit).launch(
            share=share,
            server_name=server_name,
            server_port=server_port,
            allowed_paths=[docs_images_path],
        )

    def change_agent(self, agent_selector):
        yield (
            agent_selector,
            self._create_agent_info_block(agent_selector),
        )

    def clear_history(self):
        """Clear chat history and reset the conversation."""
        return [], [], self._render_token_counter(0)

    def switch_model(self, selected_model: str):
        """Switch to a different model and reinitialize agent."""
        if not self.agent_factory:
            logger.warning("Cannot switch models: agent_factory not provided")
            return [], [], self._render_token_counter(0), selected_model

        logger.info(f"Switching model to: {selected_model}")
        try:
            # Reinitialize agent with new model
            new_agent = self.agent_factory(selected_model)

            # Update agent list
            if isinstance(new_agent, MultiAgentHub):
                self.agent_list = [agent for agent in new_agent.nonuser_agents]
                self.agent_hub = new_agent
            elif isinstance(new_agent, list):
                self.agent_list = new_agent
                self.agent_hub = None
            else:
                self.agent_list = [new_agent]
                self.agent_hub = None

            # Update agent config with HiCAD icon avatar
            hicad_icon_path = Path(__file__).resolve().parent.parent / "docs" / "images" / "HiCAD.ico"
            if hicad_icon_path.exists():
                hicad_avatar = str(hicad_icon_path)
            else:
                hicad_avatar = None

            self.agent_config_list = [
                {
                    "name": agent.name,
                    "avatar": self.user_config.get("avatar", hicad_avatar if hicad_avatar else get_avatar_image(agent.name)),
                    "description": agent.description or "I'm a helpful assistant.",
                }
                for agent in self.agent_list
            ]

            self.current_model = selected_model
            logger.info(f"Model switched successfully to {selected_model}")

            # Clear conversation and reset token counter
            return [], [], self._render_token_counter(0), selected_model

        except Exception as exc:
            logger.error(f"Failed to switch model: {exc}")
            # Keep current model on error
            return [], [], self._render_token_counter(0), self.current_model

    def update_token_counter(self, history: List[Message]) -> str:
        """Update token counter display based on current history."""
        token_count = self._estimate_tokens(history)
        return self._render_token_counter(token_count)

    def add_text(self, _input, _files, _chatbot, _history):
        text_value = _input if isinstance(_input, str) else getattr(_input, "text", "")
        _history.append(
            {
                ROLE: USER,
                CONTENT: [{"text": text_value}],
            }
        )

        if self.user_config[NAME]:
            _history[-1][NAME] = self.user_config[NAME]

        if _files:
            for f in _files if isinstance(_files, list) else [_files]:
                path = getattr(f, "name", None) or str(f)
                _history[-1][CONTENT].append({FILE: path})

        _chatbot.append([text_value, None])

        from qwen_agent.gui.gradio_dep import gr

        yield gr.update(value=None), _chatbot, _history

    def add_mention(self, _chatbot, _agent_selector):
        if len(self.agent_list) == 1:
            yield _chatbot, _agent_selector

        query_value = _chatbot[-1][0]
        if hasattr(query_value, "text"):
            query = query_value.text
        else:
            query = str(query_value or "")
        match = re.search(r"@\w+\b", query)
        if match:
            _agent_selector = self._get_agent_index_by_name(match.group()[1:])

        agent_name = self.agent_list[_agent_selector].name

        if ("@" + agent_name) not in query and self.agent_hub is None:
            new_query = "@" + agent_name + " " + query
            _chatbot[-1][0] = new_query

        yield _chatbot, _agent_selector

    def agent_run(self, _chatbot, _history, _agent_selector=None):
        if self.verbose:
            logger.info("agent_run input:\n" + pprint.pformat(_history, indent=2))

        self._log_to_file("--- AGENT_RUN CALLED ---")
        self._log_to_file(f"History entries: {len(_history)}")

        # === PHASE 3: PRE-ASK PANEL DETECTION ===
        last_user_message = self._extract_last_user_message(_history)
        self._log_to_file(f"Last user message: {last_user_message}")

        if self._detect_panel_request(last_user_message):
            logger.info(f"Panel creation detected: {last_user_message}")
            self._log_to_file(f"✓ PANEL DETECTED: {last_user_message}")

            # For MVP: Use default edges (top+bottom) and mock material selection
            # In future: Add full Gradio modal dialogs here
            default_edges = {'top': True, 'bottom': True, 'left': False, 'right': False}
            self._log_to_file(f"  Default edges: {default_edges}")

            # Get catalog and pick first material as default
            materials = self._get_base_sheets_catalog()
            selected_material = materials[0] if materials else None
            self._log_to_file(f"  Selected material: {selected_material}")

            # Append guidance to history to inform LLM
            self._append_material_and_edge_guidance(_history, selected_material, default_edges)
            self._log_to_file(f"  Guidance appended to history")

            # Show status in UI
            if not _chatbot[-1][1]:
                _chatbot[-1][1] = [None for _ in range(len(self.agent_list))]
            _chatbot[-1][1][0] = "Panel creation detected. Applying material: " + (
                selected_material['label'] if selected_material else "Generic thickness"
            )
            yield _chatbot, _history
        else:
            self._log_to_file(f"✗ Panel NOT detected in message")

        num_input_bubbles = len(_chatbot) - 1
        num_output_bubbles = 1
        _chatbot[-1][1] = [None for _ in range(len(self.agent_list))]

        agent_runner = self.agent_list[_agent_selector or 0]
        if self.agent_hub:
            agent_runner = self.agent_hub
        responses = []

        # Log history before agent execution
        self._log_to_file(f"BEFORE agent_runner.run() - History has {len(_history)} messages:")
        for i, msg in enumerate(_history):
            role = msg.get(ROLE, "?")
            content = msg.get(CONTENT, [])
            if isinstance(content, list):
                content_str = f"{len(content)} items"
                if content and isinstance(content[0], dict) and "text" in content[0]:
                    content_str += f" (first: {content[0]['text'][:80]}...)"
            else:
                content_str = str(content)[:80]
            self._log_to_file(f"  [{i}] role={role} content={content_str}")

        try:
            for responses in agent_runner.run(_history, **self.run_kwargs):
                if not responses:
                    continue
                if responses[-1][CONTENT] == PENDING_USER_INPUT:
                    logger.info("Interrupted. Waiting for user input!")
                    break

                # Log raw responses for diagnostics
                self._log_to_file(f"Response received: {len(responses)} items")
                for i, resp in enumerate(responses):
                    resp_role = resp.get(ROLE, "?")
                    resp_content = resp.get(CONTENT, "")
                    if isinstance(resp_content, str):
                        resp_content_str = resp_content[:100]
                    else:
                        resp_content_str = str(resp_content)[:100]
                    self._log_to_file(f"  [{i}] role={resp_role} content={resp_content_str}...")

                display_responses = convert_fncall_to_text(responses)
                if not display_responses:
                    self._log_to_file("  (no display_responses after convert_fncall_to_text)")
                    continue
                if display_responses[-1][CONTENT] is None:
                    self._log_to_file("  (display_responses[-1][CONTENT] is None)")
                    continue

                while len(display_responses) > num_output_bubbles:
                    _chatbot.append([None, None])
                    _chatbot[-1][1] = [None for _ in range(len(self.agent_list))]
                    num_output_bubbles += 1

                assert num_output_bubbles == len(display_responses)
                assert num_input_bubbles + num_output_bubbles == len(_chatbot)

                for i, rsp in enumerate(display_responses):
                    agent_index = self._get_agent_index_by_name(rsp[NAME])
                    _chatbot[num_input_bubbles + i][1][agent_index] = rsp[CONTENT]

                if len(self.agent_list) > 1:
                    _agent_selector = agent_index

                if _agent_selector is not None:
                    yield _chatbot, _history, _agent_selector
                else:
                    yield _chatbot, _history
        except Exception as exc:  # Surface LLM connection errors without crashing Gradio
            if self.verbose:
                logger.exception("agent_run failed", exc_info=exc)
            error_hint = "Model call failed. Verify your LM Studio / OpenAI-compatible server is running and LM_STUDIO_URL/LOCAL_LLM_HOST point to it."
            if isinstance(exc, ModelServiceError):
                error_hint = f"Model call failed: {exc}. Check your LLM server availability and LM_STUDIO_URL/LOCAL_LLM_HOST."

            _chatbot[num_input_bubbles][1] = [
                error_hint for _ in range(len(self.agent_list))
            ]

            if _agent_selector is not None:
                yield _chatbot, _history, _agent_selector
            else:
                yield _chatbot, _history
            return

        if responses:
            _history.extend(
                [res for res in responses if res[CONTENT] != PENDING_USER_INPUT]
            )

        if _agent_selector is not None:
            yield _chatbot, _history, _agent_selector
        else:
            yield _chatbot, _history

        if self.verbose:
            logger.info("agent_run response:\n" + pprint.pformat(responses, indent=2))

        self._log_to_file(f"agent_run COMPLETED - {len(responses)} responses")
        self._log_to_file("="*80)

    def flushed(self):
        from qwen_agent.gui.gradio_dep import gr

        return gr.update(interactive=True)

    def _get_agent_index_by_name(self, agent_name):
        if agent_name is None:
            return 0

        try:
            agent_name = agent_name.strip()
            for i, agent in enumerate(self.agent_list):
                if agent.name == agent_name:
                    return i
            return 0
        except Exception:
            print_traceback()
            return 0

    def _detect_panel_request(self, user_message: str) -> bool:
        """
        Detect if user is requesting panel creation using natural language patterns.

        Returns True if message contains panel creation intent.
        """
        if not user_message:
            return False

        msg_lower = user_message.lower()

        # Block queries - these should NOT trigger Pre-Ask
        query_keywords = ["what", "list", "show", "query", "display", "tell", "how many", "find"]
        if any(msg_lower.startswith(kw) for kw in query_keywords):
            return False

        # Block non-panel keywords
        non_panel_keywords = ["beam", "box", "cylinder", "cube", "extrusion", "hole", "path", "sweep"]
        if any(kw in msg_lower for kw in non_panel_keywords):
            return False

        # Panel creation keywords - must have at least one
        panel_keywords = ["panel", "sheet", "metal", "flange"]
        has_panel_keyword = any(kw in msg_lower for kw in panel_keywords)

        # Action keywords - must have at least one if no explicit panel keyword
        action_keywords = ["create", "make", "build", "add"]
        has_action = any(kw in msg_lower for kw in action_keywords)

        # Look for dimension patterns (handle 2D: 100x50 or 100x50x100 3D)
        # Only match 2D dimensions for panels
        dimension_pattern = r'\d+(?:\.\d+)?(?:\s*[xX×]|\s+by\s+)\d+(?:\.\d+)?(?!\d)'
        has_dimensions = bool(re.search(dimension_pattern, user_message))

        # Must have explicit panel keyword, or both action + dimensions
        return has_panel_keyword or (has_action and has_dimensions)

    def _extract_panel_params(self, user_message: str) -> Optional[Dict[str, Any]]:
        """
        Extract panel creation parameters from natural language.

        Returns dict with: width, height, thickness, position, name
        Or None if extraction fails.
        """
        if not user_message:
            return None

        params = {}
        msg_lower = user_message.lower()

        # Check if dimensions are in inches
        is_inches = 'inch' in msg_lower or 'in.' in msg_lower or '"' in user_message

        # Extract width x height
        # Patterns: "100x50", "100 x 50", "100 by 50", "100mm x 50mm", "100inch x 50inch"
        dim_patterns = [
            r'(\d+(?:\.\d+)?)\s*[xX×]\s*(\d+(?:\.\d+)?)',
            r'(\d+(?:\.\d+)?)\s+by\s+(\d+(?:\.\d+)?)',
        ]

        for pattern in dim_patterns:
            match = re.search(pattern, msg_lower)
            if match:
                w, h = float(match.group(1)), float(match.group(2))

                # Convert inches to mm if detected
                if is_inches:
                    w, h = w * 25.4, h * 25.4  # Convert inches to mm

                params['width'] = w
                params['height'] = h
                break

        # Extract thickness if specified
        # Look for thickness/gauge patterns
        thickness_patterns = [
            r'(\d+(?:\.\d+)?)\s*mm\s+thick',
            r'(?:thick|thickness)\s*[=:]*\s*(\d+(?:\.\d+)?)',
            r'(\d+(?:\.\d+)?)\s*(?:gauge|g)(?:\s|$)',
        ]

        for pattern in thickness_patterns:
            match = re.search(pattern, msg_lower)
            if match:
                thickness = float(match.group(1))
                if is_inches:
                    thickness *= 25.4
                params['thickness'] = thickness
                break

        return params if params else None

    def _extract_last_user_message(self, history: List[Message]) -> str:
        """Extract the text of the most recent user message from history."""
        if not history:
            return ""

        for msg in reversed(history):
            if msg.get(ROLE) == USER:
                content = msg.get(CONTENT, [])
                if isinstance(content, list):
                    for item in content:
                        if isinstance(item, dict) and "text" in item:
                            return item["text"]
                elif isinstance(content, str):
                    return content

        return ""

    def _get_base_sheets_catalog(self) -> Optional[List[Dict[str, Any]]]:
        """
        Query and cache BASE_SHEETS catalog.

        Returns list of catalog items with keys: ['standard_id', 'item_id', 'label']
        or None if query fails.
        """
        # Check cache validity
        if self._base_sheets_cache is not None:
            if self._cache_timestamp and (time.time() - self._cache_timestamp) < self.CACHE_TTL:
                return self._base_sheets_cache

        try:
            # Try to query via the agent's tools if available
            # For now, we return a mock catalog as a fallback
            # In production, this would call the MCP tool: hicad_query_catalog
            logger.info("Querying BASE_SHEETS catalog (fallback mock data)")

            # Mock catalog data for MVP testing
            mock_catalog = [
                {'standard_id': 1, 'item_id': 10, 'label': 'Steel 1.5mm', 'material': 'Steel', 'thickness': 1.5},
                {'standard_id': 1, 'item_id': 11, 'label': 'Steel 2.0mm', 'material': 'Steel', 'thickness': 2.0},
                {'standard_id': 1, 'item_id': 12, 'label': 'Steel 3.0mm', 'material': 'Steel', 'thickness': 3.0},
                {'standard_id': 2, 'item_id': 20, 'label': 'Aluminum 1.5mm', 'material': 'Aluminum', 'thickness': 1.5},
                {'standard_id': 2, 'item_id': 21, 'label': 'Aluminum 2.0mm', 'material': 'Aluminum', 'thickness': 2.0},
                {'standard_id': 3, 'item_id': 30, 'label': 'Copper 1.0mm', 'material': 'Copper', 'thickness': 1.0},
                {'standard_id': 3, 'item_id': 31, 'label': 'Copper 1.5mm', 'material': 'Copper', 'thickness': 1.5},
            ]

            # Cache the result
            self._base_sheets_cache = mock_catalog
            self._cache_timestamp = time.time()

            logger.info(f"Cached {len(mock_catalog)} materials from BASE_SHEETS")
            return self._base_sheets_cache

        except Exception as e:
            logger.warning(f"Failed to query BASE_SHEETS catalog: {e}")
            return None

    def _append_material_and_edge_guidance(
        self,
        history: List[Message],
        material: Optional[Dict[str, Any]],
        edges: Dict[str, bool]
    ) -> None:
        """
        Append system guidance to history to inform the LLM about user selections.

        This helps the agent include correct standard_id, item_id, thickness, and flanges in tool call.
        """
        guidance_lines = [
            "\n--- User Selection Guidance (for panel creation) ---",
        ]

        if material:
            thickness = material.get('thickness', '?')
            guidance_lines.append(
                f"Material: {material['label']} "
                f"(thickness={thickness}mm)"
            )
            guidance_lines.append(
                f"IMPORTANT: Use thickness={thickness} for the panel. "
                f"Do NOT use a different thickness value."
            )
        else:
            guidance_lines.append("Material: Generic thickness (no standard_id/item_id)")

        flange_edges = [k for k, v in edges.items() if v]
        if flange_edges:
            guidance_lines.append(f"Flanges on: {', '.join(flange_edges)}")
        else:
            guidance_lines.append("Flanges: None")

        guidance_text = "\n".join(guidance_lines)

        # Append as assistant message (context for the LLM about user selections)
        history.append({
            ROLE: "assistant",
            CONTENT: [{"text": guidance_text}],
        })

        logger.info(f"Appended guidance: {guidance_text}")

        # Diagnostic logging
        self._log_to_file(f"Guidance appended to history:")
        self._log_to_file(f"---BEGIN GUIDANCE---")
        for line in guidance_lines:
            self._log_to_file(f"  {line}")
        self._log_to_file(f"---END GUIDANCE---")

    def _create_agent_info_block(self, agent_index=0):
        from qwen_agent.gui.gradio_dep import gr
        from pathlib import Path
        import base64

        # Load logos
        project_root = Path(__file__).resolve().parent.parent
        mullets_logo = project_root / "docs" / "images" / "MulletsLogoSM.png"
        isd_logo = project_root / "docs" / "images" / "ISD_Group_HiCAD-1A.png"
        hicad_icon = project_root / "docs" / "images" / "HiCAD.ico"

        # Convert images to base64 data URIs for reliable loading
        mullets_data = ""
        isd_data = ""
        hicad_data = ""

        if mullets_logo.exists():
            with open(mullets_logo, "rb") as f:
                mullets_data = f"data:image/png;base64,{base64.b64encode(f.read()).decode()}"

        if isd_logo.exists():
            with open(isd_logo, "rb") as f:
                isd_data = f"data:image/png;base64,{base64.b64encode(f.read()).decode()}"

        if hicad_icon.exists():
            with open(hicad_icon, "rb") as f:
                hicad_data = f"data:image/x-icon;base64,{base64.b64encode(f.read()).decode()}"

        # Custom HTML with stacked logos (Mullets on top of ISD)
        html_content = '<div class="logos-info-section">'

        if mullets_data or isd_data:
            html_content += '<div class="logo-container">'

            # Mullets logo first (top layer)
            if mullets_data:
                html_content += f'<img src="{mullets_data}" alt="Mullets Aluminum" class="mullets-logo" />'

            # ISD logo second (bottom layer)
            if isd_data:
                html_content += f'<img src="{isd_data}" alt="ISD Group HiCAD" class="isd-logo" />'

            html_content += '</div>'

        # HiCAD icon above title
        if hicad_data:
            html_content += f'<div class="hicad-icon-wrapper"><img src="{hicad_data}" alt="HiCAD" class="hicad-icon" /></div>'

        html_content += '<div class="agent-title">HiCAD Assistant</div>'
        html_content += '<div class="agent-subtitle">AI assistant for HiCAD 2025 automation</div>'
        html_content += '</div>'

        return gr.HTML(html_content)

    def _create_agent_plugins_block(self, agent_index=0):
        from qwen_agent.gui.gradio_dep import gr

        agent_interactive = self.agent_list[agent_index]

        if agent_interactive.function_map:
            capabilities = [key for key in agent_interactive.function_map.keys()]
            return gr.CheckboxGroup(
                label="Plugins",
                value=capabilities,
                choices=capabilities,
                interactive=False,
            )

        return gr.CheckboxGroup(
            label="Plugins",
            value=[],
            choices=[],
            interactive=False,
        )

    def _probe_status(self) -> List[Dict[str, Union[str, bool]]]:
        """Return status entries for RAG/DB, MCP tools, and HiCAD sidecar."""
        primary_agent = self.agent_list[0] if self.agent_list else None

        entries: List[Dict[str, Union[str, bool]]] = []

        # RAG / Database
        mem = getattr(primary_agent, "mem", None) if primary_agent else None
        rag_available = getattr(mem, "available", False)
        rag_error = getattr(mem, "load_error", None)
        if rag_available:
            entries.append(
                {
                    "label": "Database",
                    "ok": True,
                    "detail": "RAG index loaded",
                }
            )
        else:
            detail = "Disabled"
            if rag_error:
                detail = f"Unavailable: {rag_error}"
            entries.append(
                {
                    "label": "Database",
                    "ok": False,
                    "detail": detail,
                }
            )

        # MCP tools
        tools = getattr(primary_agent, "function_map", {}) or {}
        tool_count = len(tools)
        if tool_count > 0:
            entries.append(
                {
                    "label": "MCP",
                    "ok": True,
                    "detail": f"{tool_count} tools loaded",
                }
            )
        else:
            entries.append(
                {
                    "label": "MCP",
                    "ok": False,
                    "detail": "No tools loaded (check HICAD_USE_MCP and config)",
                }
            )

        # HiCAD / Sidecar
        entries.append(self._probe_sidecar())

        return entries

    def _probe_sidecar(self) -> Dict[str, Union[str, bool]]:
        """Ping the sidecar to verify HiCAD reachability."""
        try:
            from hicad_mcp_server.sidecar.client import (
                DEFAULT_PIPE_PATH,
                SidecarClient,
                SidecarError,
            )
        except Exception as exc:
            return {
                "label": "HiCAD",
                "ok": False,
                "detail": f"Sidecar client unavailable: {exc}",
            }

        pipe_path = os.getenv("HICAD_SIDECAR_PIPE", DEFAULT_PIPE_PATH)
        connect_timeout = float(os.getenv("HICAD_SIDECAR_CONNECT_TIMEOUT", "1.0"))
        response_timeout = float(os.getenv("HICAD_SIDECAR_RESPONSE_TIMEOUT", "10.0"))
        max_retries = int(os.getenv("HICAD_SIDECAR_RETRIES", "1"))
        retry_delay = float(os.getenv("HICAD_SIDECAR_RETRY_DELAY", "0.2"))

        client = SidecarClient(
            pipe_path=pipe_path,
            connect_timeout=connect_timeout,
            response_timeout=response_timeout,
            max_retries=max_retries,
            retry_delay=retry_delay,
        )

        try:
            client.ping()
            scene = client.active_scene_status()
        except SidecarError as exc:
            return {
                "label": "HiCAD",
                "ok": False,
                "detail": f"Sidecar error: {exc}",
            }

        status_ok = str(scene.get("status", "")).lower() == "ok"
        has_scene = scene.get("hasScene")
        has_main = scene.get("hasMainAssembly")
        view = scene.get("activeViewExists")
        detail = f"Scene:{has_scene} MainAssembly:{has_main} View:{view}"
        return {
            "label": "HiCAD",
            "ok": status_ok,
            "detail": detail,
        }

    def _render_status_html(self, entries: List[Dict[str, Union[str, bool]]]) -> str:
        """Render status pills as HTML with colored dots."""
        pills = []
        for entry in entries:
            ok = entry.get("ok", False)
            color = "#16a34a" if ok else "#dc2626"
            label = entry.get("label", "Status")
            detail = entry.get("detail", "")
            pill = (
                '<div class="status-pill">'
                f'<span class="status-dot" style="background:{color};"></span>'
                '<div class="status-text">'
                f'<div class="status-label">{label}</div>'
                f'<div class="status-detail">{detail}</div>'
                "</div>"
                "</div>"
            )
            pills.append(pill)
        return f'<div class="status-bar">{"".join(pills)}</div>'

    def _refresh_status(self) -> str:
        """Gradio callback to refresh status bar."""
        return self._render_status_html(self._probe_status())