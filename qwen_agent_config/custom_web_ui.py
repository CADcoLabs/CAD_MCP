"""
Custom WebUI wrapper for the HiCAD assistant.
"""

from __future__ import annotations

import os
import pprint
import re
from pathlib import Path
from typing import Dict, List, Optional, Union, Callable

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
html, body {
  height: 100%;
  margin: 0;
  overflow: hidden !important;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
}

.gradio-container,
.gradio-container > .wrap,
.gradio-container > .contain,
.gradio-container > .container,
.gradio-container > .main {
  height: 100%;
  max-height: 100%;
  overflow: hidden;
  padding: 0;
  box-sizing: border-box;
}

.layout-root {
  height: 100vh;
  max-height: 100vh;
  overflow: hidden;
  min-height: 0;
  align-items: stretch;
  background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
}

.chat-column {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  gap: 0;
  background: rgba(255, 255, 255, 0.02);
  border-right: 1px solid rgba(255, 255, 255, 0.1);
}

.chatbot-holder {
  flex: 1 1 auto;
  min-height: 0;
  padding: 16px;
}

.chat-input-row {
  align-items: stretch;
  gap: 8px;
}

.chatbot-holder .gradio-container,
.chatbot-holder .gr-box {
  height: 100%;
}

.side-column {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  overflow: auto;
  background: rgba(255, 255, 255, 0.03);
  padding: 16px;
  gap: 16px;
}

.chat-panel {
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  min-height: 0;
  overflow: hidden;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.1);
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
}

.chatbot-fixed-height {
  min-height: 200px;
}

.chat-panel .bubble-wrap,
.chat-panel .panel-wrap {
  height: 100%;
  min-height: 0;
}

.chat-input {
  flex: 0 0 auto;
}

.input-row {
  align-items: center;
  gap: 8px;
  padding: 12px 16px 16px 16px;
  flex: 0 0 auto;
  background: rgba(255, 255, 255, 0.05);
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.upload-btn button,
.upload-btn .file-upload {
  height: 44px;
  min-width: 90px;
  padding: 0 16px;
  border-radius: 8px;
  font-weight: 500;
  font-size: 14px;
  transition: all 0.2s ease;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

.upload-btn button:hover,
.upload-btn .file-upload:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 6px rgba(0, 0, 0, 0.15);
}

.clear-btn button {
  min-width: 80px;
  height: 44px;
  padding: 0 16px;
  border-radius: 8px;
  font-weight: 500;
  font-size: 14px;
  transition: all 0.2s ease;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

.clear-btn button:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 6px rgba(0, 0, 0, 0.15);
}

.send-btn button {
  min-width: 96px;
  height: 44px;
  padding: 0 20px;
  border-radius: 8px;
  font-weight: 600;
  font-size: 14px;
  transition: all 0.2s ease;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.15);
}

.send-btn button:hover {
  transform: translateY(-1px);
  box-shadow: 0 6px 8px rgba(0, 0, 0, 0.2);
}

.send-btn button:active {
  transform: translateY(0);
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.15);
}

.status-wrapper {
  padding: 0;
  width: 100%;
}

.status-bar {
  display: flex;
  flex-direction: column;
  gap: 8px;
  align-items: stretch;
  margin: 0;
}

.status-pill {
  display: flex;
  align-items: center;
  gap: 10px;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 12px;
  padding: 12px 14px;
  min-width: 220px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  transition: all 0.2s ease;
}

.status-pill:hover {
  background: rgba(255, 255, 255, 0.12);
  border-color: rgba(255, 255, 255, 0.2);
  transform: translateX(2px);
}

.status-dot {
  width: 12px;
  height: 12px;
  border-radius: 9999px;
  display: inline-block;
  box-shadow: 0 0 8px currentColor;
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}

.status-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.status-label {
  font-weight: 600;
  font-size: 14px;
  color: #f1f5f9;
  letter-spacing: 0.01em;
}

.status-detail {
  font-size: 12px;
  color: #94a3b8;
  line-height: 1.4;
}

.status-refresh-btn {
  align-self: center;
  margin-left: auto;
  margin-top: 8px;
}

.status-refresh-btn button {
  height: 36px;
  padding: 0 16px;
  border-radius: 8px;
  font-weight: 500;
  font-size: 13px;
  transition: all 0.2s ease;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

.status-refresh-btn button:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 6px rgba(0, 0, 0, 0.15);
}

.token-counter {
  font-size: 13px;
  font-weight: 500;
  text-align: center;
  padding: 8px 16px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.1);
  margin: 0;
  transition: all 0.3s ease;
}

.token-counter-row {
  display: flex;
  justify-content: center;
  width: 100%;
  padding: 8px 16px 16px 16px;
  flex: 0 0 auto;
}

.token-counter.low {
  color: #4ade80;
  background: rgba(74, 222, 128, 0.1);
  border-color: rgba(74, 222, 128, 0.3);
}

.token-counter.medium {
  color: #fbbf24;
  background: rgba(251, 191, 36, 0.1);
  border-color: rgba(251, 191, 36, 0.3);
}

.token-counter.high {
  color: #f87171;
  background: rgba(248, 113, 113, 0.1);
  border-color: rgba(248, 113, 113, 0.3);
  animation: warning-pulse 1.5s ease-in-out infinite;
}

@keyframes warning-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}

.model-selector-wrapper {
  margin-bottom: 0;
}

.model-selector-wrapper > div {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 10px;
  padding: 12px;
  transition: all 0.2s ease;
}

.model-selector-wrapper > div:hover {
  background: rgba(255, 255, 255, 0.12);
  border-color: rgba(255, 255, 255, 0.2);
}

.model-selector-wrapper label {
  color: #f1f5f9;
  font-weight: 600;
  font-size: 14px;
  letter-spacing: 0.01em;
}

.model-selector-wrapper .info {
  color: #94a3b8;
  font-size: 12px;
}

.logos-info-section {
  text-align: center;
  padding: 0;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  padding: 20px 16px;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
  transition: all 0.3s ease;
}

.logos-info-section:hover {
  background: rgba(255, 255, 255, 0.08);
  border-color: rgba(255, 255, 255, 0.15);
  transform: translateY(-2px);
  box-shadow: 0 8px 12px -1px rgba(0, 0, 0, 0.15), 0 4px 6px -1px rgba(0, 0, 0, 0.1);
}

.logo-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.mullets-logo {
  max-width: 100%;
  height: auto;
  max-height: 80px;
  object-fit: contain;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.2));
  transition: all 0.3s ease;
}

.mullets-logo:hover {
  transform: scale(1.05);
  filter: drop-shadow(0 4px 8px rgba(0, 0, 0, 0.3));
}

.isd-logo {
  max-width: 100%;
  height: auto;
  max-height: 55px;
  object-fit: contain;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.2));
  transition: all 0.3s ease;
}

.isd-logo:hover {
  transform: scale(1.05);
  filter: drop-shadow(0 4px 8px rgba(0, 0, 0, 0.3));
}

.agent-title {
  font-size: 16px;
  font-weight: 700;
  color: #f1f5f9;
  line-height: 1.5;
  letter-spacing: 0.02em;
  margin-bottom: 4px;
}

.agent-subtitle {
  font-size: 13px;
  font-weight: 400;
  color: #94a3b8;
  line-height: 1.4;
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

        with gr.Blocks(
            css=combined_css,
            theme=customTheme,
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

        num_input_bubbles = len(_chatbot) - 1
        num_output_bubbles = 1
        _chatbot[-1][1] = [None for _ in range(len(self.agent_list))]

        agent_runner = self.agent_list[_agent_selector or 0]
        if self.agent_hub:
            agent_runner = self.agent_hub
        responses = []
        try:
            for responses in agent_runner.run(_history, **self.run_kwargs):
                if not responses:
                    continue
                if responses[-1][CONTENT] == PENDING_USER_INPUT:
                    logger.info("Interrupted. Waiting for user input!")
                    break

                display_responses = convert_fncall_to_text(responses)
                if not display_responses:
                    continue
                if display_responses[-1][CONTENT] is None:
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

    def _create_agent_info_block(self, agent_index=0):
        from qwen_agent.gui.gradio_dep import gr
        from pathlib import Path
        import base64

        # Load logos
        project_root = Path(__file__).resolve().parent.parent
        mullets_logo = project_root / "docs" / "images" / "MulletsLogoSM.png"
        isd_logo = project_root / "docs" / "images" / "ISD_Group_HiCAD-1A.png"

        # Convert images to base64 data URIs for reliable loading
        mullets_data = ""
        isd_data = ""

        if mullets_logo.exists():
            with open(mullets_logo, "rb") as f:
                mullets_data = f"data:image/png;base64,{base64.b64encode(f.read()).decode()}"

        if isd_logo.exists():
            with open(isd_logo, "rb") as f:
                isd_data = f"data:image/png;base64,{base64.b64encode(f.read()).decode()}"

        # Custom HTML with logos and text
        html_content = '<div class="logos-info-section">'

        if mullets_data or isd_data:
            html_content += '<div class="logo-container">'

            if mullets_data:
                html_content += f'<img src="{mullets_data}" alt="Mullets Aluminum" class="mullets-logo" />'

            if isd_data:
                html_content += f'<img src="{isd_data}" alt="ISD Group HiCAD" class="isd-logo" />'

            html_content += '</div>'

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
