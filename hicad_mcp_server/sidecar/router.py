"""
Sidecar routing helpers for executing tools inside the HiCAD process.
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

from ..connection_manager import HiCADAPIError, HiCADConnectionError, HiCADTimeoutError
from .client import (
    DEFAULT_PIPE_PATH,
    SidecarClient,
    SidecarConnectionError,
    SidecarError,
    SidecarProtocolError,
    SidecarResponseError,
    SidecarTimeout,
)


class SidecarRouter:
    """Routes tool calls to the in-process HiCAD sidecar when available."""

    def __init__(self) -> None:
        self._mode = os.getenv("HICAD_SIDECAR_MODE", "auto").strip().lower()
        if self._mode not in {"auto", "force", "off"}:
            self._mode = "auto"
        self._pipe_path = os.getenv("HICAD_SIDECAR_PIPE", DEFAULT_PIPE_PATH)

        self._connect_timeout = self._get_float_env(
            "HICAD_SIDECAR_CONNECT_TIMEOUT",
            2.0 if self._mode == "force" else 0.2,
        )
        self._response_timeout = self._get_float_env("HICAD_SIDECAR_RESPONSE_TIMEOUT", 30.0)
        self._max_retries = int(
            os.getenv("HICAD_SIDECAR_RETRIES", "3" if self._mode == "force" else "0")
        )
        self._retry_delay = self._get_float_env("HICAD_SIDECAR_RETRY_DELAY", 0.2)

        self._client: Optional[SidecarClient] = None

    @property
    def mode(self) -> str:
        return self._mode

    def execute_tool(
        self,
        tool_name: str,
        args: Dict[str, Any],
        *,
        timeout: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        """Execute a tool via sidecar and return its result dict."""
        if self._mode == "off":
            return None

        response_timeout = self._response_timeout if timeout is None else max(timeout, 0.0)

        try:
            payload: Dict[str, Any] = {"tool": tool_name, "args": args}
            if timeout is not None:
                payload["timeout"] = timeout
            response = self._client_instance().request(
                "tool",
                payload,
                response_timeout=response_timeout,
            )
        except SidecarConnectionError as exc:
            if self._mode == "force":
                raise HiCADConnectionError(f"Sidecar connection failed: {exc}") from exc
            return None
        except SidecarTimeout as exc:
            raise HiCADTimeoutError(f"Sidecar timed out: {exc}") from exc
        except (SidecarResponseError, SidecarProtocolError) as exc:
            raise HiCADAPIError(f"Sidecar error: {exc}") from exc
        except SidecarError as exc:
            raise HiCADAPIError(f"Sidecar failure: {exc}") from exc

        return response.get("result", response)

    def _client_instance(self) -> SidecarClient:
        if self._client is None:
            self._client = SidecarClient(
                pipe_path=self._pipe_path,
                connect_timeout=self._connect_timeout,
                response_timeout=self._response_timeout,
                max_retries=self._max_retries,
                retry_delay=self._retry_delay,
            )
        return self._client

    @staticmethod
    def _get_float_env(name: str, default: float) -> float:
        raw = os.getenv(name)
        if raw is None or not str(raw).strip():
            return default
        try:
            return float(raw)
        except ValueError:
            return default


_router: Optional[SidecarRouter] = None


def get_sidecar_router() -> SidecarRouter:
    """Return a shared sidecar router instance."""
    global _router
    if _router is None:
        _router = SidecarRouter()
    return _router
