"""
HiCAD-specific RAG memory adapter for Qwen-Agent.

This plugs the local FAISS index into the Assistant's knowledge injection path.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from qwen_agent.llm.schema import ASSISTANT, Message, USER
from qwen_agent.utils.utils import extract_text_from_message

from qwen_agent_config.rag_ingest import HiCADRAG

logger = logging.getLogger(__name__)


class HiCADRAGMemory:
    """Minimal memory implementation that queries the local HiCAD RAG index."""

    def __init__(
        self,
        rag_config_path: str,
        *,
        top_k: Optional[int] = None,
        include_types: Optional[List[str]] = None,
        exclude_types: Optional[List[str]] = None,
        max_chars: int = 1600,
        rag: Optional[HiCADRAG] = None,
        load_index: bool = True,
    ) -> None:
        self.rag_config_path = rag_config_path
        self.top_k = top_k or self._load_top_k_from_config(rag_config_path)
        self.include_types = include_types
        self.exclude_types = exclude_types
        self.max_chars = max(max_chars, 200)

        self._rag = rag or HiCADRAG(rag_config_path)
        self._available = False
        self._load_error: Optional[str] = None
        self._checked = False
        self._logged_unavailable = False

        # Compatibility with FnCallAgent._call_tool
        self.system_files: List[str] = []

        if load_index:
            self._ensure_loaded()

    @property
    def available(self) -> bool:
        return self._available

    @property
    def load_error(self) -> Optional[str]:
        return self._load_error

    def run(self, messages: List[Message], lang: str = "en", **kwargs):
        for rsp in self._run(messages=messages, lang=lang, **kwargs):
            yield rsp

    def _run(self, messages: List[Message], lang: str = "en", **_kwargs):
        normalized = self._normalize_messages(messages)
        query = self._extract_query(normalized, lang=lang)
        if not query:
            yield [Message(role=ASSISTANT, content="", name="memory")]
            return

        if not self._available:
            self._ensure_loaded()
        if not self._available:
            if self._load_error and not self._logged_unavailable:
                logger.warning("RAG index unavailable: %s", self._load_error)
                self._logged_unavailable = True
            yield [Message(role=ASSISTANT, content="", name="memory")]
            return

        try:
            results = self._rag.query(
                query,
                top_k=self.top_k,
                include_types=self.include_types,
                exclude_types=self.exclude_types,
            )
        except Exception as exc:  # pylint: disable=broad-except
            self._available = False
            self._load_error = str(exc)
            if not self._logged_unavailable:
                logger.warning("RAG query failed: %s", self._load_error)
                self._logged_unavailable = True
            yield [Message(role=ASSISTANT, content="", name="memory")]
            return
        knowledge = self._build_knowledge(results)
        content = json.dumps(knowledge, ensure_ascii=False)
        yield [Message(role=ASSISTANT, content=content, name="memory")]

    @staticmethod
    def _normalize_messages(messages: List[Message]) -> List[Message]:
        normalized: List[Message] = []
        for msg in messages:
            if isinstance(msg, Message):
                normalized.append(msg)
            elif isinstance(msg, dict):
                normalized.append(Message(**msg))
            else:
                raise TypeError(f"Unsupported message type: {type(msg).__name__}")
        return normalized

    def _extract_query(self, messages: List[Message], lang: str) -> str:
        for msg in reversed(messages):
            if msg.role == USER:
                return extract_text_from_message(msg, add_upload_info=False, lang=lang)
        return ""

    def _ensure_loaded(self) -> None:
        self._checked = True
        if not self._index_files_exist():
            self._available = False
            self._load_error = "RAG index files not found"
            return
        try:
            self._rag.load()
            self._available = True
            self._load_error = None
        except Exception as exc:  # pylint: disable=broad-except
            self._available = False
            self._load_error = str(exc)

    def _index_files_exist(self) -> bool:
        index_path = getattr(self._rag, "index_path", None)
        meta_path = getattr(self._rag, "meta_path", None)
        if index_path is None or meta_path is None:
            return False
        return Path(index_path).exists() and Path(meta_path).exists()

    def _build_knowledge(self, results: Iterable[Dict]) -> List[Dict]:
        knowledge: List[Dict] = []
        for result in results or []:
            meta = result.get("metadata") if isinstance(result, dict) else {}
            if not isinstance(meta, dict):
                meta = {}
            source = meta.get("source") or "HiCAD_RAG"
            snippet = self._format_snippet(meta)
            if not snippet:
                continue
            knowledge.append({"url": source, "text": [snippet]})
        return knowledge

    def _format_snippet(self, meta: Dict) -> str:
        lines: List[str] = []
        doc_type = meta.get("type")
        if doc_type:
            lines.append(f"Type: {doc_type}")
        class_name = meta.get("class_name")
        if class_name:
            lines.append(f"Class: {class_name}")
        name = meta.get("name")
        if name and name != class_name:
            lines.append(f"Name: {name}")
        member = meta.get("member_name")
        if member:
            lines.append(f"Member: {member}")

        text = (meta.get("text_content") or "").strip()
        text = self._truncate(text)

        if lines and text:
            return "\n".join(lines) + "\n\n" + text
        if lines:
            return "\n".join(lines)
        return text

    def _truncate(self, text: str) -> str:
        if not text or len(text) <= self.max_chars:
            return text
        trimmed = text[: self.max_chars - 3].rstrip()
        return trimmed + "..."

    @staticmethod
    def _load_top_k_from_config(config_path: str) -> int:
        try:
            with open(config_path, "r", encoding="utf-8") as file:
                config = json.load(file)
            top_k = int(config.get("search", {}).get("top_k", 5))
            return max(top_k, 1)
        except Exception:  # pylint: disable=broad-except
            return 5
