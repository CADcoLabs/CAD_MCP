"""
Environment Verification Script for HiCAD AI Assistant
Checks that all required dependencies are installed and accessible.
"""

import sys

def check_package(package_name, import_name=None):
    """Check if a package is installed and importable."""
    if import_name is None:
        import_name = package_name

    try:
        __import__(import_name)
        print(f"[OK] {package_name}")
        return True
    except ImportError:
        print(f"[FAIL] {package_name} - NOT FOUND")
        return False

def main():
    print("=" * 60)
    print("HiCAD AI Assistant - Environment Verification")
    print("=" * 60)
    print(f"\nPython version: {sys.version}")
    print(f"Python executable: {sys.executable}")
    print("\nChecking required packages...\n")

    packages = [
        ("qwen-agent", "qwen_agent"),
        ("python-dotenv", "dotenv"),
        ("pythonnet", "clr"),
        ("fastmcp", "fastmcp"),
        ("mcp", "mcp"),
        ("pytest", "pytest"),
        ("pytest-cov", "pytest_cov"),
        ("pytest-asyncio", "pytest_asyncio"),
        ("black", "black"),
        ("mypy", "mypy"),
        ("ruff", "ruff"),
    ]

    results = []
    for pkg_name, import_name in packages:
        results.append(check_package(pkg_name, import_name))

    print("\n" + "=" * 60)
    success_count = sum(results)
    total_count = len(results)
    print(f"Result: {success_count}/{total_count} packages verified")

    if success_count == total_count:
        print("[SUCCESS] Environment is ready!")
        return 0
    else:
        print("[ERROR] Some packages are missing. Run: pip install -r requirements.txt")
        return 1

if __name__ == "__main__":
    exit(main())
