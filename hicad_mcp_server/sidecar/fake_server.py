"""
In-memory sidecar server and pipe connector for tests.
"""

from __future__ import annotations

import json
import queue
import threading
import time
from typing import Any, Callable, Dict, Optional, Tuple


def _parse_message(raw: str) -> Tuple[Optional[str], Dict[str, Any]]:
    command = None
    payload: Dict[str, Any] = {}
    raw = raw.strip() if raw is not None else ""

    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            payload = data
            command = data.get("command")
    except json.JSONDecodeError:
        command = raw or None

    if command is not None:
        command = str(command).strip().lower()
    return command, payload


class FakeSidecarServer:
    """Simple in-memory sidecar responder for tests."""

    def __init__(self, handler: Optional[Callable[[Optional[str], Dict[str, Any]], Any]] = None) -> None:
        self._handler = handler or self._default_handler

    def handle_raw(self, raw_message: str) -> str:
        command, payload = _parse_message(raw_message)
        response = self._handler(command, payload)
        return self._serialize_response(response, command)

    @staticmethod
    def _default_handler(command: Optional[str], _payload: Dict[str, Any]) -> Dict[str, Any]:
        if command == "ping":
            return {"status": "ok", "message": "pong"}
        if command == "active_scene_status":
            return {"status": "ok", "hasScene": True, "hasMainAssembly": False, "activeViewExists": True}
        if command == "stop":
            return {"status": "ok", "message": "stopping"}
        return {"status": "error", "message": f"unknown command '{command}'"}

    @staticmethod
    def _serialize_response(response: Any, command: Optional[str]) -> str:
        if isinstance(response, str):
            return response

        if response is None:
            response = {"status": "error", "message": f"no response for '{command}'"}
        elif not isinstance(response, dict):
            response = {"status": "error", "message": f"invalid response type: {type(response).__name__}"}

        return json.dumps(response)


class FakePipeConnector:
    """Connector that returns a fake pipe backed by FakeSidecarServer."""

    def __init__(
        self,
        *,
        server: Optional[FakeSidecarServer] = None,
        open_failures: int = 0,
        response_delay: float = 0.0,
        no_response: bool = False,
        raw_response: Optional[str] = None,
    ) -> None:
        self.server = server or FakeSidecarServer()
        self.open_failures = max(open_failures, 0)
        self.response_delay = max(response_delay, 0.0)
        self.no_response = no_response
        self.raw_response = raw_response
        self.open_attempts = 0

    def open(self):
        self.open_attempts += 1
        if self.open_failures > 0:
            self.open_failures -= 1
            raise FileNotFoundError("fake pipe not ready")
        return _FakePipe(
            server=self.server,
            response_delay=self.response_delay,
            no_response=self.no_response,
            raw_response=self.raw_response,
        )


class _FakePipe:
    def __init__(
        self,
        *,
        server: FakeSidecarServer,
        response_delay: float,
        no_response: bool,
        raw_response: Optional[str],
    ) -> None:
        self._server = server
        self._response_delay = response_delay
        self._no_response = no_response
        self._raw_response = raw_response
        self._buffer = bytearray()
        self._responses: "queue.Queue[bytes]" = queue.Queue()
        self._closed = threading.Event()

    def write(self, data: bytes) -> int:
        self._buffer.extend(data)
        while b"\n" in self._buffer:
            line, _, rest = self._buffer.partition(b"\n")
            self._buffer = bytearray(rest)
            self._enqueue_response(line)
        return len(data)

    def flush(self) -> None:
        return None

    def readline(self) -> bytes:
        while not self._closed.is_set():
            try:
                response = self._responses.get(timeout=0.05)
                return response
            except queue.Empty:
                continue
        return b""

    def close(self) -> None:
        self._closed.set()

    def _enqueue_response(self, line: bytes) -> None:
        if self._no_response:
            return

        raw = line.decode("utf-8-sig", errors="replace")
        if self._raw_response is not None:
            response = self._raw_response
        else:
            response = self._server.handle_raw(raw)

        def _put():
            if self._closed.is_set():
                return
            payload = response.encode("utf-8") if isinstance(response, str) else bytes(response)
            if not payload.endswith(b"\n"):
                payload += b"\n"
            self._responses.put(payload)

        if self._response_delay:
            threading.Thread(target=self._delayed_put, args=(_put,), daemon=True).start()
        else:
            _put()

    def _delayed_put(self, put_fn: Callable[[], None]) -> None:
        time.sleep(self._response_delay)
        put_fn()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False
