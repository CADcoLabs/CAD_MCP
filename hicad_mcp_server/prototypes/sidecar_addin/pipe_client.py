"""
Simple helper to talk to the in-process HiCAD sidecar pipe.

Protocol: newline-delimited JSON with a "command" key.
Pipe: \\.\pipe\hicad_mcp_sidecar
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, Optional

PIPE_PATH = r"\\.\pipe\hicad_mcp_sidecar"


class SidecarTimeout(Exception):
    """Raised when the sidecar does not respond in time."""


def send_command(command: str, payload: Optional[Dict[str, Any]] = None, timeout: float = 5.0) -> Dict[str, Any]:
    """
    Send a command to the HiCAD sidecar.

    Args:
        command: Command name (e.g., "ping", "active_scene_status", "stop").
        payload: Optional extra fields to include in the JSON message.
        timeout: Seconds to wait for a connection/response.

    Returns:
        Parsed JSON response from the sidecar.
    """
    message: Dict[str, Any] = {"command": command}
    if payload:
        message.update(payload)

    deadline = time.time() + timeout
    last_error: Optional[Exception] = None

    while time.time() < deadline:
        try:
            with open(PIPE_PATH, "r+b", buffering=0) as pipe:
                encoded = (json.dumps(message) + "\n").encode("utf-8")
                pipe.write(encoded)
                pipe.flush()

                raw_bytes = pipe.readline()
                raw = raw_bytes.decode("utf-8-sig").strip()
                return json.loads(raw) if raw else {"status": "error", "message": "empty response"}
        except FileNotFoundError as exc:
            # Pipe not up yet; retry
            last_error = exc
            time.sleep(0.2)
            continue
        except json.JSONDecodeError as exc:
            return {"status": "error", "message": f"invalid JSON response: {exc}"}
        except Exception as exc:  # pylint: disable=broad-except
            last_error = exc
            time.sleep(0.2)

    raise SidecarTimeout(f"Timed out talking to sidecar pipe; last error: {last_error}")


if __name__ == "__main__":
    print("ping ->", send_command("ping"))
    print("active_scene_status ->", send_command("active_scene_status"))
