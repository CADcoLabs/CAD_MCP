#!/usr/bin/env python3
"""
Test script to validate HiCAD sketch creation API.
Connects to the McpSidecarScript named pipe and calls test_sketch_creation.

Prerequisites:
1. HiCAD must be running
2. McpSidecarScript must be loaded (via menu or startup)
3. A drawing must be open (File > New or open existing)

Usage:
    python test_sketch_api.py
"""

import json
import sys
import time

# Windows named pipe
PIPE_PATH = r'\\.\pipe\hicad_mcp_sidecar'


def send_command(pipe_handle, command_dict: dict, timeout: float = 30.0) -> dict:
    """Send a JSON command to the pipe and read the response."""
    import win32file
    import win32pipe
    import pywintypes

    command_json = json.dumps(command_dict) + '\n'
    command_bytes = command_json.encode('utf-8')

    # Write
    win32file.WriteFile(pipe_handle, command_bytes)

    # Read response
    response_bytes = b''
    while True:
        try:
            _, data = win32file.ReadFile(pipe_handle, 65536)
            response_bytes += data
            if b'\n' in response_bytes:
                break
        except pywintypes.error as e:
            if e.args[0] == 109:  # ERROR_BROKEN_PIPE
                break
            raise

    response_str = response_bytes.decode('utf-8-sig').strip()
    return json.loads(response_str)


def main():
    try:
        import win32file
        import win32pipe
    except ImportError:
        print("ERROR: pywin32 not installed. Run: pip install pywin32")
        sys.exit(1)

    print("=" * 60)
    print("HiCAD Sketch API Validation Test")
    print("=" * 60)
    print()

    # Connect to pipe
    print(f"Connecting to named pipe: {PIPE_PATH}")
    try:
        pipe_handle = win32file.CreateFile(
            PIPE_PATH,
            win32file.GENERIC_READ | win32file.GENERIC_WRITE,
            0,
            None,
            win32file.OPEN_EXISTING,
            0,
            None
        )
        win32pipe.SetNamedPipeHandleState(
            pipe_handle,
            win32pipe.PIPE_READMODE_MESSAGE,
            None,
            None
        )
        print("Connected to HiCAD sidecar pipe!")
    except Exception as e:
        print(f"ERROR: Could not connect to pipe: {e}")
        print()
        print("Make sure:")
        print("  1. HiCAD is running")
        print("  2. McpSidecarScript is loaded (Utilities > Scripts > McpSidecarScript)")
        print("  3. A drawing is open")
        sys.exit(1)

    # Test 1: Ping
    print()
    print("Test 1: Ping")
    print("-" * 40)
    response = send_command(pipe_handle, {"command": "ping"})
    print(f"Response: {json.dumps(response, indent=2)}")

    # Test 2: Active Scene Status
    print()
    print("Test 2: Active Scene Status")
    print("-" * 40)
    response = send_command(pipe_handle, {"command": "active_scene_status"})
    print(f"Response: {json.dumps(response, indent=2)}")

    if response.get("status") == "error":
        print()
        print("WARNING: No active scene. Please open a drawing in HiCAD first.")
        win32file.CloseHandle(pipe_handle)
        sys.exit(1)

    # Test 3: Sketch Creation
    print()
    print("Test 3: Sketch Creation (THE MAIN TEST)")
    print("-" * 40)
    command = {
        "command": "tool",
        "tool": "test_sketch_creation",
        "args": {},
        "timeout": 60.0
    }
    print(f"Sending: {json.dumps(command)}")
    print()

    response = send_command(pipe_handle, command, timeout=60.0)

    print("=" * 60)
    print("SKETCH CREATION RESULT")
    print("=" * 60)
    print(json.dumps(response, indent=2))

    # Summary
    print()
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)

    if response.get("status") == "ok":
        result = response.get("result", {})
        success = result.get("success", False)

        if success:
            print("SKETCH CREATION: SUCCESS")
            print(f"  Sketch Type: {result.get('sketch_type', 'unknown')}")
            print(f"  Has CreateAutoDimensions: {result.get('has_create_auto_dimensions', 'unknown')}")
            print(f"  Auto-Dimensions Result: {result.get('auto_dimensions_result', 'not tested')}")
            print()
            print("PLEASE CHECK HICAD UI:")
            print("  - Look for a sketch/path in the feature tree")
            print("  - The sketch should be a 100x50 rectangle at origin")
        else:
            print("SKETCH CREATION: FAILED")
            print(f"  Error: {result.get('error', 'unknown')}")
            if 'logs' in result:
                print("  Logs:")
                for log in result['logs']:
                    print(f"    - {log}")
    else:
        print("TOOL EXECUTION FAILED")
        print(f"  Status: {response.get('status')}")
        print(f"  Message: {response.get('message')}")

    # Cleanup
    win32file.CloseHandle(pipe_handle)
    print()
    print("Test complete.")


if __name__ == "__main__":
    main()
