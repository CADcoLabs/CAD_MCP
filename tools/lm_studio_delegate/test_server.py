#!/usr/bin/env python3
"""
Quick test script to verify the MCP server can be imported and basic structure is valid.
"""

import sys
from pathlib import Path

def test_imports():
    """Test that all required imports work."""
    print("Testing imports...")
    try:
        from mcp.server import Server
        from mcp.server.stdio import stdio_server
        from mcp.types import Tool, TextContent
        import httpx
        import json
        import asyncio
        print("[OK] All imports successful")
        return True
    except ImportError as e:
        print(f"[FAIL] Import failed: {e}")
        return False

def test_file_structure():
    """Test that all required files and directories exist."""
    print("\nTesting file structure...")
    base_dir = Path(__file__).parent

    required_files = [
        "mcp_server.py",
        "config.json",
        "requirements.txt",
        "README.md"
    ]

    required_dirs = [
        "tasks/pending",
        "tasks/in_progress",
        "tasks/completed",
        "tasks/help_requests",
        "templates"
    ]

    all_good = True

    for file in required_files:
        file_path = base_dir / file
        if file_path.exists():
            print(f"[OK] {file}")
        else:
            print(f"[FAIL] {file} - NOT FOUND")
            all_good = False

    for dir in required_dirs:
        dir_path = base_dir / dir
        if dir_path.exists() and dir_path.is_dir():
            print(f"[OK] {dir}/")
        else:
            print(f"[FAIL] {dir}/ - NOT FOUND")
            all_good = False

    return all_good

def test_server_syntax():
    """Test that the server file has valid Python syntax."""
    print("\nTesting server syntax...")
    try:
        import mcp_server
        print("[OK] Server syntax valid")
        return True
    except Exception as e:
        print(f"[FAIL] Server syntax error: {e}")
        return False

def test_lm_studio_connectivity():
    """Test if LM Studio is reachable (optional)."""
    print("\nTesting LM Studio connectivity (optional)...")
    try:
        import httpx
        import asyncio

        async def check_connection():
            client = httpx.AsyncClient(timeout=5.0)
            try:
                response = await client.get("http://localhost:1234/v1/models")
                return response.status_code == 200
            except Exception:
                return False
            finally:
                await client.aclose()

        is_connected = asyncio.run(check_connection())
        if is_connected:
            print("[OK] LM Studio is running and reachable")
        else:
            print("[WARN]  LM Studio not reachable (this is OK if not running yet)")
        return True
    except Exception as e:
        print(f"[WARN]  Could not test LM Studio connectivity: {e}")
        return True  # Non-critical

def main():
    """Run all tests."""
    print("=" * 60)
    print("LM Studio Delegate MCP Server - Basic Tests")
    print("=" * 60)

    tests = [
        ("Imports", test_imports),
        ("File Structure", test_file_structure),
        ("Server Syntax", test_server_syntax),
        ("LM Studio Connectivity", test_lm_studio_connectivity)
    ]

    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"[FAIL] Test '{name}' crashed: {e}")
            results.append((name, False))

    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)

    for name, result in results:
        status = "[OK] PASS" if result else "[FAIL] FAIL"
        print(f"{status} - {name}")

    all_passed = all(result for _, result in results[:3])  # Ignore LM Studio test

    if all_passed:
        print("\n[OK] All critical tests passed! Server is ready to use.")
        print("\nNext steps:")
        print("1. Start LM Studio with a model loaded")
        print("2. Restart Claude Code to load the MCP server")
        print("3. Use 'delegate_query' or 'delegate_task' tools")
        return 0
    else:
        print("\n[FAIL] Some tests failed. Check the output above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
