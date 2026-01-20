"""
COM macro handshake probe for HiCADApp.HiCADApp.

Usage:
  python hicad_mcp_server/prototypes/com_macro_handshake.py
  python hicad_mcp_server/prototypes/com_macro_handshake.py --macro C:\\HiCAD\\sys\\Probe.mac --macro-method RunSpecific
"""

from __future__ import annotations

import argparse
import sys
from typing import Any, Optional


def _set_mac_string(app: Any, key: str, value: str) -> None:
    app.SetMacString(key, value)


def _get_mac_string(app: Any, key: str) -> Optional[str]:
    return app.GetMacString(key)


def _call_macro(app: Any, method: str, macro: str) -> Any:
    func = getattr(app, method, None)
    if func is None:
        raise AttributeError(f"HiCADApp.HiCADApp has no method '{method}'")
    return func(macro)


def main() -> int:
    parser = argparse.ArgumentParser(description="HiCAD COM macro handshake probe")
    parser.add_argument("--key", default="codex_probe", help="Macro string key to set/get")
    parser.add_argument("--value", default="ping", help="Value to set before reading back")
    parser.add_argument(
        "--macro",
        default="",
        help="Optional macro name or path to run after SetMacString",
    )
    parser.add_argument(
        "--macro-method",
        default="CallMac",
        choices=("CallMac", "Run", "RunSpecific"),
        help="COM method to invoke when --macro is provided",
    )

    args = parser.parse_args()

    try:
        import win32com.client  # type: ignore
    except Exception as exc:
        print(f"win32com.client import failed: {exc}")
        return 1

    try:
        app = win32com.client.Dispatch("HiCADApp.HiCADApp")
    except Exception as exc:
        print(f"Failed to create HiCADApp.HiCADApp COM object: {exc}")
        return 2

    try:
        _set_mac_string(app, args.key, args.value)
        read_back = _get_mac_string(app, args.key)
        print(f"SetMacString/GetMacString -> key={args.key!r} value={read_back!r}")
    except Exception as exc:
        print(f"Set/Get MacString failed: {exc}")
        return 3

    if args.macro:
        try:
            result = _call_macro(app, args.macro_method, args.macro)
            print(f"{args.macro_method}({args.macro!r}) -> {result!r}")
            read_back = _get_mac_string(app, args.key)
            print(f"Post-macro GetMacString -> key={args.key!r} value={read_back!r}")
        except Exception as exc:
            print(f"Macro call failed: {exc}")
            return 4

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
