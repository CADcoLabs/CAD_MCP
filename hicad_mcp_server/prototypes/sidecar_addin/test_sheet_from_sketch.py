#!/usr/bin/env python3
"""
Test script for sheet-from-sketch workflow (Task 2.6.1d - Session 38)

Prerequisites:
1. HiCAD must be running
2. A drawing must be open (File > New)
3. McpSidecarScript.dll must be loaded in HiCAD (Utilities > Scripts > McpSidecarScript)

Expected result:
- Sketch created (100x50mm rectangle)
- Sheet metal part created from sketch (2mm thickness)
- Part has FeatureProtocol enabled (visible in feature tree)
"""

import json
import sys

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

    print("=" * 80)
    print("Sheet-from-Sketch Workflow Test (Task 2.6.1d)")
    print("=" * 80)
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
        print("✓ Connected to HiCAD sidecar pipe!")
    except Exception as e:
        print(f"✗ ERROR: Could not connect to pipe: {e}")
        print()
        print("Make sure:")
        print("  1. HiCAD is running")
        print("  2. McpSidecarScript is loaded (Utilities > Scripts > McpSidecarScript)")
        print("  3. A drawing is open")
        sys.exit(1)

    # Test: Sheet from Sketch
    print()
    print("Executing: test_sheet_from_sketch")
    print("-" * 80)
    command = {
        "command": "tool",
        "tool": "test_sheet_from_sketch",
        "args": {},
        "timeout": 60.0
    }

    response = send_command(pipe_handle, command, timeout=60.0)

    print()
    print("=" * 80)
    print("RESULT")
    print("=" * 80)

    if response.get("status") == "ok":
        print("✓ Status: OK")
        print()

        if response.get("success"):
            print("✓ Test Result: SUCCESS")
            print()
            print(f"Sheet Type: {response.get('sheet_type', 'N/A')}")
            print(f"Has FeatureProtocol: {response.get('has_feature_protocol', False)}")
            print(f"Thickness: {response.get('thickness', 'N/A')} mm")
            print()
            print("Execution Log:")
            for log in response.get("logs", []):
                print(f"  - {log}")
            print()
            print("=" * 80)
            print("🎉 WORKFLOW VALIDATED!")
            print("=" * 80)
            print("Path2D → Sketch → SheetFromSketchCreator → Sheet Metal Part")
            print()
            print("Next steps:")
            print("1. Check HiCAD UI for the sheet metal part")
            print("2. Verify part appears in feature tree")
            print("3. Proceed to MCP tool implementation")
            win32file.CloseHandle(pipe_handle)
            return 0
        else:
            print("✗ Test Result: FAILED")
            print()
            print(f"Error: {response.get('error', 'Unknown error')}")
            print()
            if "logs" in response:
                print("Execution Log:")
                for log in response.get("logs", []):
                    print(f"  - {log}")
    else:
        print("✗ Status: ERROR")
        print(f"Message: {response.get('message', 'Unknown error')}")
        if "exception" in response:
            print(f"Exception: {response['exception']}")

    print()
    print("=" * 80)
    print("⚠️ WORKFLOW FAILED")
    print("=" * 80)
    print("Troubleshooting:")
    print("1. Ensure HiCAD is running with a drawing open")
    print("2. Verify McpSidecarScript.dll is loaded (Utilities > Scripts)")
    print("3. Check HiCAD's message window for errors")

    win32file.CloseHandle(pipe_handle)
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nTest interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
