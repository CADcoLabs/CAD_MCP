# Virtual Environment Setup Guide

## Overview
The project uses a Python virtual environment (`.venv`) to isolate dependencies and ensure consistent development across all AI agents and developers.

## Quick Start

### Activating the Virtual Environment

**Windows (PowerShell):**
```powershell
.venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**
```cmd
.venv\Scripts\activate.bat
```

**Unix/Linux/Mac:**
```bash
source .venv/bin/activate
```

### Verifying the Environment

After activation, verify all dependencies are installed:

```bash
python tools/verify_environment.py
```

Expected output:
```
============================================================
HiCAD AI Assistant - Environment Verification
============================================================

Python version: 3.12.3
Python executable: C:\Users\barrya\source\repos\CAD_MCP\.venv\Scripts\python.exe

Checking required packages...

[OK] qwen-agent
[OK] python-dotenv
[OK] pythonnet
[OK] fastmcp
[OK] mcp
[OK] pytest
[OK] pytest-cov
[OK] pytest-asyncio
[OK] black
[OK] mypy
[OK] ruff

============================================================
Result: 11/11 packages verified
[SUCCESS] Environment is ready!
```

## Installed Packages

### Core Dependencies
- **qwen-agent** (0.0.31) - AI agent framework with built-in MCP and RAG support
- **python-dotenv** (1.2.1) - Environment configuration management
- **pythonnet** (3.0.5) - .NET interop for HiCAD API (confirmed by Task 1.1)

### MCP Server
- **fastmcp** (2.9.2) - MCP server framework
- **mcp** (1.9.4) - MCP protocol implementation

### Testing & Quality Assurance
- **pytest** (9.0.2) - Testing framework
- **pytest-cov** (7.0.0) - Coverage reporting
- **pytest-asyncio** (1.3.0) - Async test support
- **black** (25.12.0) - Code formatting
- **mypy** (1.19.1) - Type checking
- **ruff** (0.14.11) - Fast linter

## For AI Agents

### Session Startup Checklist
When starting a new session:

1. Verify you're using the virtual environment:
   ```bash
   python --version  # Should show 3.12.3
   which python      # Should point to .venv/Scripts/python.exe (Windows)
   ```

2. If not activated, activate it:
   ```bash
   .venv\Scripts\activate  # Windows
   source .venv/bin/activate  # Unix
   ```

3. Run verification:
   ```bash
   python tools/verify_environment.py
   ```

### Installing New Dependencies

If you need to add a new package:

1. Install it in the virtual environment:
   ```bash
   pip install package-name
   ```

2. Update `requirements.txt`:
   ```bash
   pip freeze > requirements.txt
   ```

   **OR** manually add the package with version constraint (preferred for clarity)

3. Document the change in your task completion report

## Troubleshooting

### "Python not found" or wrong version
- Ensure the virtual environment is activated
- Check that `.venv/Scripts/python.exe` exists

### Import errors
- Run `python tools/verify_environment.py` to identify missing packages
- Reinstall requirements: `pip install -r requirements.txt`

### Permission errors on Windows
- Run PowerShell as Administrator
- Enable script execution: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

### Virtual environment corrupted
1. Deactivate: `deactivate`
2. Delete: `rm -rf .venv` (Windows: `rmdir /s .venv`)
3. Recreate: `python -m venv .venv`
4. Reinstall: `pip install -r requirements.txt`

## Architecture Notes

### Why pythonnet?
Task 1.1 (HiCAD API Discovery by Gemini 2.5 Pro) confirmed that:
- HiCAD 2025 uses .NET Assembly-based API (not COM)
- pythonnet provides direct access to .NET types
- Existing prototypes successfully use pythonnet

### Why Local Virtual Environment?
- **Isolation**: Project dependencies don't conflict with system packages
- **Reproducibility**: All AI agents use identical package versions
- **Portability**: `.venv` can be recreated on any machine
- **No Admin Rights**: User-level installation, no system-wide changes

---

**Last Updated**: 2026-01-15 (Session 5 - Environment Setup)
**Created By**: Claude Sonnet 4.5
**Status**: Verified and operational
