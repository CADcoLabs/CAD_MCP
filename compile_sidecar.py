#!/usr/bin/env python
"""Compile and deploy McpSidecarScript.dll"""

import subprocess
import os
import shutil
import sys
from pathlib import Path
from datetime import datetime

# Fix Windows console encoding
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SIDECAR_DIR = Path(r"C:\Users\barrya\source\repos\CAD_MCP\hicad_mcp_server\prototypes\sidecar_addin")
SOURCE_FILE = SIDECAR_DIR / "McpSidecarScript.cs"
DLL_FILE = SIDECAR_DIR / "McpSidecarScript.dll"
DEPLOY_DIR = Path(r"C:\HiCAD\Script\Utilities")
DEPLOY_FILE = DEPLOY_DIR / "McpSidecarScript.dll"

CSC_PATH = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")

REFERENCES = [
    r"C:\HiCAD\exe\API\ISD.BaseTypes.dll",
    r"C:\HiCAD\exe\API\ISD.Utilities.dll",
    r"C:\HiCAD\exe\API\ISD.CAD.Base.dll",
    r"C:\HiCAD\exe\API\ISD.CAD.Contexts.dll",
    r"C:\HiCAD\exe\API\ISD.CAD.Creators.dll",
    r"C:\HiCAD\exe\API\ISD.CAD.Data.dll",
    r"C:\HiCAD\exe\API\ISD.CAD.Modifiers.dll",
    r"C:\HiCAD\exe\API\ISD.CAD.IO.dll",
    r"C:\HiCAD\exe\API\ISD.CAD.PartSrv.dll",
    r"C:\HiCAD\exe\API\ISD.Math.dll",
    r"C:\HiCAD\exe\API\ISD.Scripting.dll",
    r"C:\HiCAD\exe\API\HiCAD.Contexts.dll",
    r"C:\HiCAD\exe\API\HiCAD.Creators.dll",
    r"C:\HiCAD\exe\API\HiCAD.Data.dll",
    r"C:\HiCAD\exe\API\HiCAD.Modifiers.dll",
    r"C:\HiCAD\exe\API\HiCAD.IO.dll",
]

print("=" * 80)
print("McpSidecarScript.dll Compilation & Deployment")
print("=" * 80)
print()

# Verify files exist
print("[*] Checking prerequisites...")
if not SOURCE_FILE.exists():
    print(f"[X] Source file not found: {SOURCE_FILE}")
    sys.exit(1)
print(f"[OK] Source: {SOURCE_FILE}")

if not CSC_PATH.exists():
    print(f"[X] Compiler not found: {CSC_PATH}")
    sys.exit(1)
print(f"[OK] Compiler: {CSC_PATH}")

missing_refs = [ref for ref in REFERENCES if not Path(ref).exists()]
if missing_refs:
    print(f"[!] Missing {len(missing_refs)} references:")
    for ref in missing_refs:
        print(f"   - {ref}")
else:
    print(f"[OK] All {len(REFERENCES)} references found")

print()
print("[COMPILE] Compiling C# source...")
print()

# Build command
cmd = [str(CSC_PATH), "/target:library", f"/out:{DLL_FILE}"]
for ref in REFERENCES:
    cmd.append(f"/reference:{ref}")
cmd.append(str(SOURCE_FILE))

# Execute
try:
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(SIDECAR_DIR))

    if result.stdout:
        print("STDOUT:")
        print(result.stdout)
    if result.stderr:
        print("STDERR:")
        print(result.stderr)

    print()

    if result.returncode != 0:
        print(f"[X] Compilation FAILED (exit code {result.returncode})")
        sys.exit(1)

    # Check if DLL was created/updated
    if not DLL_FILE.exists():
        print(f"[X] DLL not created: {DLL_FILE}")
        sys.exit(1)

    dll_mtime = datetime.fromtimestamp(DLL_FILE.stat().st_mtime)
    dll_size = DLL_FILE.stat().st_size

    print(f"[OK] Compilation SUCCESSFUL")
    print(f"  DLL: {DLL_FILE}")
    print(f"  Size: {dll_size:,} bytes")
    print(f"  Time: {dll_mtime}")
    print()

    # Deploy to HiCAD
    print("[DEPLOY] Deploying to HiCAD...")
    if not DEPLOY_DIR.exists():
        print(f"[X] Deploy directory not found: {DEPLOY_DIR}")
        sys.exit(1)

    shutil.copy2(DLL_FILE, DEPLOY_FILE)

    deployed_mtime = datetime.fromtimestamp(DEPLOY_FILE.stat().st_mtime)
    deployed_size = DEPLOY_FILE.stat().st_size

    print(f"[OK] Deployment SUCCESSFUL")
    print(f"  Location: {DEPLOY_FILE}")
    print(f"  Size: {deployed_size:,} bytes")
    print(f"  Time: {deployed_mtime}")
    print()
    print("=" * 80)
    print("[OK] READY FOR TESTING")
    print("=" * 80)

except Exception as e:
    print(f"[X] Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
