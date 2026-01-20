"""
Sidecar client for the in-process HiCAD named pipe.

Protocol: newline-delimited JSON with a "command" key.
Pipe: \\\\.\\pipe\\hicad_mcp_sidecar
"""

from __future__ import annotations

import json
import threading
import time
from typing import Any, Dict, Optional, Protocol

DEFAULT_PIPE_NAME = "hicad_mcp_sidecar"
DEFAULT_PIPE_PATH = r"\\.\pipe\hicad_mcp_sidecar"


class PipeConnector(Protocol):
    """Simple connector interface for opening a pipe-like stream."""

    def open(self):  # pragma: no cover - interface stub
        raise NotImplementedError


class NamedPipeConnector:
    """Opens the Windows named pipe used by the HiCAD sidecar."""

    def __init__(self, pipe_path: str = DEFAULT_PIPE_PATH) -> None:
        self.pipe_path = pipe_path

    def open(self):
        return open(self.pipe_path, "r+b", buffering=0)


class SidecarError(Exception):
    """Base exception for sidecar client failures."""


class SidecarTimeout(SidecarError):
    """Raised when the sidecar does not respond in time."""


class SidecarConnectionError(SidecarError):
    """Raised when the pipe cannot be opened or used."""


class SidecarProtocolError(SidecarError):
    """Raised when the sidecar returns invalid or unexpected data."""

    def __init__(self, message: str, response_text: Optional[str] = None) -> None:
        super().__init__(message)
        self.response_text = response_text


class SidecarResponseError(SidecarError):
    """Raised when the sidecar responds with an error status."""

    def __init__(self, message: str, response: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.response = response or {}


class SidecarClient:
    """Client for sending commands to the in-process HiCAD sidecar."""

    def __init__(
        self,
        *,
        connector: Optional[PipeConnector] = None,
        pipe_path: str = DEFAULT_PIPE_PATH,
        connect_timeout: float = 2.0,
        response_timeout: float = 5.0,
        max_retries: int = 3,
        retry_delay: float = 0.2,
    ) -> None:
        self._connector = connector or NamedPipeConnector(pipe_path)
        self.connect_timeout = max(connect_timeout, 0.0)
        self.response_timeout = max(response_timeout, 0.0)
        self.max_retries = max(max_retries, 0)
        self.retry_delay = max(retry_delay, 0.0)

    def request(
        self,
        command: str,
        payload: Optional[Dict[str, Any]] = None,
        *,
        raise_on_error: bool = True,
        response_timeout: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Send a command to the sidecar and return the parsed response."""
        if not command or not str(command).strip():
            raise ValueError("command must be a non-empty string")

        message: Dict[str, Any] = {"command": command}
        if payload:
            message.update(payload)

        timeout = self.response_timeout if response_timeout is None else max(response_timeout, 0.0)
        response = self._send_with_retry(message, timeout)

        if raise_on_error:
            self._raise_if_error(response)

        return response

    def request_raw(
        self,
        command: str,
        payload: Optional[Dict[str, Any]] = None,
        *,
        response_timeout: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Send a command and return the raw response without raising on error."""
        return self.request(
            command,
            payload,
            raise_on_error=False,
            response_timeout=response_timeout,
        )

    def ping(self) -> Dict[str, Any]:
        return self.request("ping")

    def active_scene_status(self) -> Dict[str, Any]:
        return self.request("active_scene_status")

    def stop(self) -> Dict[str, Any]:
        return self.request("stop")

    def _send_with_retry(self, message: Dict[str, Any], response_timeout: float) -> Dict[str, Any]:
        last_error: Optional[Exception] = None
        max_attempts = self.max_retries + 1
        deadline = (
            time.monotonic() + self.connect_timeout if self.connect_timeout > 0.0 else None
        )

        for attempt in range(1, max_attempts + 1):
            try:
                return self._send_once(message, response_timeout)
            except (FileNotFoundError, OSError, SidecarConnectionError) as exc:
                last_error = exc
                if attempt >= max_attempts:
                    break
                if deadline is not None and time.monotonic() >= deadline:
                    break
                if self.retry_delay:
                    time.sleep(self.retry_delay)

        raise SidecarConnectionError(
            f"Failed to connect to sidecar after {max_attempts} attempts: {last_error}"
        ) from last_error

    def _send_once(self, message: Dict[str, Any], response_timeout: float) -> Dict[str, Any]:
        try:
            with self._connector.open() as pipe:
                self._write_message(pipe, message)
                raw = self._readline_with_timeout(pipe, response_timeout)
        except SidecarTimeout:
            raise
        except Exception as exc:  # pylint: disable=broad-except
            raise SidecarConnectionError(f"Pipe I/O failed: {exc}") from exc

        return self._parse_response(raw)

    @staticmethod
    def _write_message(pipe, message: Dict[str, Any]) -> None:
        encoded = (json.dumps(message) + "\n").encode("utf-8")
        pipe.write(encoded)
        pipe.flush()

    def _readline_with_timeout(self, pipe, timeout: float) -> bytes:
        if timeout <= 0:
            timeout = self.response_timeout

        result = {"data": b"", "error": None}

        def _reader():
            try:
                result["data"] = pipe.readline()
            except Exception as exc:  # pylint: disable=broad-except
                result["error"] = exc

        thread = threading.Thread(target=_reader, daemon=True)
        thread.start()
        thread.join(timeout)

        if thread.is_alive():
            try:
                pipe.close()
            except Exception:  # pragma: no cover - best effort cleanup
                pass
            raise SidecarTimeout("Timed out waiting for sidecar response")

        if result["error"] is not None:
            raise SidecarConnectionError(f"Pipe read failed: {result['error']}") from result["error"]

        return result["data"]

    @staticmethod
    def _parse_response(raw: Any) -> Dict[str, Any]:
        if raw is None:
            raise SidecarProtocolError("empty response from sidecar")

        if isinstance(raw, bytes):
            text = raw.decode("utf-8-sig", errors="replace").strip()
        else:
            text = str(raw).strip()

        if not text:
            raise SidecarProtocolError("empty response from sidecar")

        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise SidecarProtocolError("invalid JSON response from sidecar", text) from exc

        if not isinstance(data, dict):
            raise SidecarProtocolError("sidecar response must be a JSON object", text)

        status = data.get("status")
        if status is None:
            raise SidecarProtocolError("sidecar response missing status", text)

        normalized = dict(data)
        normalized["status"] = str(status).lower()
        return normalized

    @staticmethod
    def _raise_if_error(response: Dict[str, Any]) -> None:
        status = str(response.get("status", "")).lower()
        if status == "ok":
            return

        message = response.get("message") or response.get("error") or "sidecar returned error"
        exception = response.get("exception")
        if exception:
            message = f"{message} ({exception})"
        raise SidecarResponseError(message, response=response)
