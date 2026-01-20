"""
Sidecar diagnostics runner.

Validates sidecar env flags, pipe connectivity, and tool routing.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict

from ..connection_manager import HiCADAPIError, HiCADConnectionError, HiCADTimeoutError
from .client import SidecarClient, SidecarError
from .fake_server import FakePipeConnector, FakeSidecarServer
from .router import SidecarRouter


def _print_kv(label: str, value: Any) -> None:
    print(f"{label}: {value}")


def _parse_json(value: str) -> Dict[str, Any]:
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("JSON value must be an object")
    return parsed


def _fake_handler(command: str | None, payload: Dict[str, Any]) -> Dict[str, Any]:
    if command == "tool":
        return {
            "status": "ok",
            "result": {
                "tool": payload.get("tool"),
                "args": payload.get("args", {}),
            },
        }
    return FakeSidecarServer._default_handler(command, payload)


def run_diagnostics(args: argparse.Namespace) -> int:
    router = SidecarRouter()
    _print_kv("HICAD_SIDECAR_MODE", os.getenv("HICAD_SIDECAR_MODE", "auto"))
    _print_kv("HICAD_SIDECAR_PIPE", os.getenv("HICAD_SIDECAR_PIPE", ""))
    _print_kv("HICAD_SIDECAR_CONNECT_TIMEOUT", os.getenv("HICAD_SIDECAR_CONNECT_TIMEOUT", ""))
    _print_kv("HICAD_SIDECAR_RESPONSE_TIMEOUT", os.getenv("HICAD_SIDECAR_RESPONSE_TIMEOUT", ""))
    _print_kv("HICAD_SIDECAR_RETRIES", os.getenv("HICAD_SIDECAR_RETRIES", ""))
    _print_kv("HICAD_SIDECAR_RETRY_DELAY", os.getenv("HICAD_SIDECAR_RETRY_DELAY", ""))
    _print_kv("router.mode", router.mode)

    if args.fake:
        server = FakeSidecarServer(handler=_fake_handler)
        client = SidecarClient(connector=FakePipeConnector(server=server))
        router._client = client
        _print_kv("pipe", "fake")
    else:
        client = router._client_instance()
        _print_kv("pipe", "named pipe")

    failures = 0

    for label, call in (
        ("ping", client.ping),
        ("active_scene_status", client.active_scene_status),
    ):
        try:
            response = call()
            _print_kv(label, f"ok ({response.get('status')})")
        except SidecarError as exc:
            failures += 1
            _print_kv(label, f"error ({exc})")

    if args.tool:
        try:
            result = router.execute_tool(args.tool, args.tool_args)
            if result is None:
                failures += 1
                _print_kv("tool", "skipped (sidecar not available)")
            else:
                _print_kv("tool", f"ok ({args.tool})")
                _print_kv("tool.result", result)
        except (HiCADConnectionError, HiCADTimeoutError, HiCADAPIError) as exc:
            failures += 1
            _print_kv("tool", f"error ({exc})")

    return 1 if failures else 0


def main() -> None:
    parser = argparse.ArgumentParser(description="HiCAD sidecar diagnostics")
    parser.add_argument("--fake", action="store_true", help="Use the in-memory fake sidecar server")
    parser.add_argument("--tool", help="Optional tool name to send via router")
    parser.add_argument(
        "--tool-args",
        default="{}",
        help="JSON object for tool arguments (default: {})",
    )
    parsed = parser.parse_args()

    tool_args: Dict[str, Any] = {}
    if parsed.tool:
        tool_args = _parse_json(parsed.tool_args)

    parsed.tool_args = tool_args
    sys.exit(run_diagnostics(parsed))


if __name__ == "__main__":
    main()
