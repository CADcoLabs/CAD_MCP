# HiCAD Connection Guide

## Overview

This guide explains how to establish and manage connections to HiCAD 2025 using pythonnet. The connection approach uses .NET assembly integration via pythonnet to access HiCAD's API directly.

## Prerequisites

- HiCAD 2025 installed at `C:\HiCAD\`
- Python environment with `pythonnet>=3.0.0` installed
- Access to HiCAD API DLLs in `C:\HiCAD\exe\API\`

## Installation

1. Install pythonnet:
   ```bash
   pip install pythonnet
   ```

2. Verify HiCAD installation:
   ```bash
   dir "C:\HiCAD\exe\API\" /b | findstr ".dll"
   ```

## Basic Connection Setup

### Assembly Loading

```python
import sys
import clr

# Add HiCAD API path to Python path
hicad_api_path = r"C:\HiCAD\exe\API"
if hicad_api_path not in sys.path:
    sys.path.append(hicad_api_path)

# Load required assemblies
clr.AddReference("ISD.Scripting")
clr.AddReference("ISD.CAD.Contexts")
clr.AddReference("ISD.CAD.IO")
```

### Accessing Core Classes

```python
from ISD.Scripting import ScriptBase

# Verify ScriptBase is accessible
print(f"ScriptBase available: {ScriptBase}")
print(f"ScriptBase attributes: {[attr for attr in dir(ScriptBase) if not attr.startswith('_')]}")
```

## Connection Patterns

### Singleton Connection Manager

The recommended approach is to use a singleton connection manager as implemented in `hicad_mcp_server/prototypes/connection_patterns.py`:

```python
from hicad_mcp_server.prototypes.connection_patterns import get_connection_manager

# Get singleton instance
conn_mgr = get_connection_manager()

# Connect to HiCAD
if conn_mgr.connect():
    print("Connected successfully!")
    # Perform operations
    conn_mgr.disconnect()
else:
    print("Connection failed")
```

### Thread-Safe Operations

The connection manager includes thread-safety mechanisms:

```python
import threading
from hicad_mcp_server.prototypes.connection_patterns import get_connection_manager

def worker_task(task_id):
    conn_mgr = get_connection_manager()
    # Thread-safe connection operations
    with conn_mgr._lock:  # Use internal lock for critical sections
        # Perform connection operations
        pass

# Multiple threads can safely access the connection
threads = []
for i in range(5):
    t = threading.Thread(target=worker_task, args=(i,))
    threads.append(t)
    t.start()

for t in threads:
    t.join()
```

## Error Handling

### Common Exceptions

- `ModuleNotFoundError: No module named 'clr'` - pythonnet not installed
- `System.IO.FileNotFoundException` - Missing HiCAD dependencies (e.g., ISD.Math.dll)
- `RuntimeInitializationException` - HiCAD not properly installed

### Error Mapping

Use the error mapper to translate HiCAD-specific exceptions:

```python
from hicad_mcp_server.prototypes.connection_patterns import HiCADErrorMapper

try:
    # HiCAD operation
    pass
except Exception as e:
    mapped_error = HiCADErrorMapper.map_error(e)
    print(f"Mapped error: {mapped_error}")
```

## Context Management

### Available Context Types

HiCAD 2025 offers several context types (availability may vary):

- `FeatureExecContext` - For feature execution operations
- `ScriptBase` - Main scripting entry point
- Other context types may be available depending on loaded assemblies

### Context Lifecycle

```python
from hicad_mcp_server.prototypes.connection_patterns import HiCADContextManager

conn_mgr = get_connection_manager()
ctx_mgr = HiCADContextManager(conn_mgr)

# Create and use a context
context = ctx_mgr.create_unconstrained_context()  # May not be available in HiCAD 2025
if not context:
    # Try alternative context
    context = ctx_mgr.create_feature_context()  # If available

if context:
    if ctx_mgr.begin_context(context):
        # Perform operations within context
        ctx_mgr.end_context()
    
    # Clean up
    ctx_mgr.cleanup_contexts()
```

## Best Practices

1. **Always use the singleton pattern** for connection management to avoid multiple connection attempts
2. **Implement retry logic** for operations that may fail due to temporary issues
3. **Handle missing dependencies gracefully** - some HiCAD 2020 classes may not be available in 2025
4. **Check class availability** before attempting to use specific API features
5. **Use proper error handling** to distinguish between connection issues and API limitations

## Troubleshooting

### Assembly Loading Issues

If assemblies fail to load:
1. Verify HiCAD installation path is correct
2. Check that `C:\HiCAD\exe\API\` contains the expected DLL files
3. Ensure pythonnet is properly installed
4. Run Python with administrator privileges if needed

### Missing Classes

Some classes from HiCAD 2020 may not be available in HiCAD 2025:
- `UnconstrainedContext` - replaced by other context types in 2025
- `AttributeSet` - may have dependency issues due to missing ISD.Math.dll
- Other classes may have been renamed or restructured

### Dependency Issues

If you encounter `FileNotFoundException` for ISD.Math.dll or similar:
- This is often due to missing dependencies in the HiCAD installation
- Some functionality may be limited until dependencies are resolved
- Implement fallback strategies for operations that rely on missing dependencies

## API Compatibility Notes

- HiCAD 2025 has evolved from the 2020 version with some API changes
- Always verify class availability before using RickdeM examples designed for 2020
- Check the compatibility report for detailed differences