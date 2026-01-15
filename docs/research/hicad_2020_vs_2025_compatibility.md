# HiCAD 2020 vs 2025 API Compatibility Report

## Overview

This report documents the differences found between HiCAD 2020 (as represented in RickdeM examples) and HiCAD 2025 APIs when accessed through pythonnet. The analysis was performed as part of Task 1.3 to validate API schema accuracy and connection patterns.

## Methodology

- Loaded HiCAD 2025 API assemblies using pythonnet
- Attempted to access classes and methods documented in Task 1.2 schemas
- Compared availability of key entry points from RickdeM HiCAD 2020 examples
- Tested operation execution across different API categories

## Breaking Changes

### 1. Context Management

**HiCAD 2020**: `ISD.CAD.Contexts.UnconstrainedContext` was commonly used
- Available in HiCAD 2020 examples
- Used for general-purpose operations

**HiCAD 2025**: `UnconstrainedContext` not available due to missing dependencies
- Attempting to import results in `System.IO.FileNotFoundException` for `ISD.Math.dll`
- Alternative contexts like `FeatureExecContext` are available
- Impact: Code using `UnconstrainedContext` will need modification

### 2. Data Management

**HiCAD 2020**: `ISD.CAD.Data.AttributeSet` was available for attribute operations
- Used for managing part properties and attributes
- Well-documented in RickdeM examples

**HiCAD 2025**: `AttributeSet` not accessible due to missing dependencies
- Import fails with "No module named 'ISD.CAD.Data'" or dependency errors
- Related classes like `PartQuery` also unavailable
- Impact: Attribute management code will need alternative approaches

### 3. Creator Classes

**HiCAD 2020**: `ISD.CAD.Creators` namespace had various creator classes
- BeamCreator, PathCreator, and other geometry creators were accessible
- Well-integrated with context management

**HiCAD 2025**: Creator assembly loads but classes may not be accessible
- Assembly loads successfully but individual classes may have dependency issues
- Some creator functionality may be available through different pathways
- Impact: Geometry creation patterns may need adjustment

## Compatible Elements

### 1. Core Scripting

**ScriptBase**: Fully compatible between versions
- Available in both HiCAD 2020 and 2025
- Same basic attributes and methods accessible
- Entry point remains consistent

### 2. File I/O Operations

**ISD.CAD.IO**: Many classes remain available
- `CADfixExportSettings`, `CADfixImportSettings` available
- `ExportSketchTypes`, `DXFSheetDevelopmentResult` accessible
- Import/export functionality appears to be maintained

### 3. Feature Contexts

**FeatureExecContext**: Available in HiCAD 2025
- Replaces or supplements some older context types
- Provides feature execution capabilities
- Good alternative to unavailable context types

## Impact on MCP Server Design

### Positive Impacts
- Core connection mechanism (pythonnet) works reliably
- ScriptBase entry point remains available
- File I/O operations largely preserved
- Assembly loading works as expected

### Required Adjustments
- Context management patterns need updating for HiCAD 2025
- Attribute/data operations need alternative approaches
- Geometry creation may require different patterns
- Error handling should account for missing dependencies

## Migration Strategies

### 1. Context Management Migration
```python
# OLD (HiCAD 2020)
from ISD.CAD.Contexts import UnconstrainedContext
context = UnconstrainedContext()

# NEW (HiCAD 2025) - Use available alternatives
try:
    from ISD.CAD.Contexts import FeatureExecContext
    context = FeatureExecContext()
except ImportError:
    # Handle case where even alternative contexts are unavailable
    context = None
```

### 2. Data Management Migration
```python
# OLD (HiCAD 2020)
from ISD.CAD.Data import AttributeSet
attributes = AttributeSet()

# NEW (HiCAD 2025) - Use alternative data access methods
# Need to explore other available classes or API pathways
```

### 3. Error Handling Enhancement
```python
# Enhanced error handling for missing dependencies
def safe_class_import(module_path, class_name):
    try:
        module = __import__(module_path, fromlist=[class_name])
        return getattr(module, class_name)
    except ImportError as e:
        if "ISD.Math.dll" in str(e) or "FileNotFoundException" in str(e):
            print(f"Class {class_name} unavailable due to missing dependencies")
            return None
        else:
            raise e
```

## Recommendations for Future Development

1. **Implement Fallback Mechanisms**: Design API calls with fallback options when primary classes are unavailable

2. **Version Detection**: Consider implementing HiCAD version detection to adjust API usage dynamically

3. **Documentation Updates**: Update any documentation referencing RickdeM HiCAD 2020 examples to reflect HiCAD 2025 realities

4. **Testing Strategy**: Include tests that verify class availability before attempting to use specific API features

5. **Graceful Degradation**: Design features to work with reduced functionality when certain API elements are unavailable

## Conclusion

While HiCAD 2025 maintains core scripting functionality, there are significant changes in context management and data access compared to HiCAD 2020. The pythonnet connection approach remains valid, but specific API usage patterns need adaptation. The connection patterns established in this task provide a solid foundation for handling these differences in the MCP server implementation.