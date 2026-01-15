# HiCAD MCP Tool Development Guide

## Overview

This guide explains how to develop new MCP tools for the HiCAD MCP server. MCP tools are Python functions that expose HiCAD functionality to the Qwen-Agent framework through the Model Context Protocol.

## Prerequisites

Before developing tools, ensure you understand:
- Python programming and type hints
- HiCAD API concepts (assemblies, contexts, creators, data operations)
- MCP protocol basics
- The existing server architecture

## Tool Structure

Each tool follows this basic structure:

```python
@mcp.tool(
    name="hicad_tool_name",
    description="Brief description of what the tool does",
    parameters={
        "type": "object",
        "properties": {
            # Define parameters here
        },
        "required": ["required_param1", "required_param2"]
    }
)
def hicad_tool_name(param1: str, param2: int, optional_param: Optional[str] = None) -> Dict[str, Any]:
    """Detailed docstring explaining the tool's functionality."""
    def operation():
        # Actual HiCAD API operations go here
        # This function should contain the core logic
        pass
    
    return handle_hicad_operation(operation)
```

## Step-by-Step Tool Development

### 1. Choose a Category

Organize your tool into one of these categories:
- **Version Tools** (`version_tools.py`): System information, version, session
- **Geometry Tools** (`geometry_tools.py`): Creation of geometric elements
- **Data Tools** (`data_tools.py`): Querying and retrieving data
- **File Tools** (`file_tools.py`): Import/export operations

### 2. Define the Tool Signature

Start by defining the function signature with proper type hints:

```python
from typing import Dict, Any, Optional, List
from fastmcp import FastMCP
from ..connection_manager import HiCADConnectionManager
from ..error_mapper import handle_hicad_operation

def my_new_tool(required_param: str, 
                optional_param: Optional[int] = None,
                list_param: List[str] = []) -> Dict[str, Any]:
    pass
```

### 3. Add MCP Decorator

Define the MCP metadata with proper parameter schema:

```python
@mcp.tool(
    name="hicad_my_new_tool",
    description="Does something useful in HiCAD",
    parameters={
        "type": "object",
        "properties": {
            "required_param": {
                "type": "string",
                "description": "Description of required parameter"
            },
            "optional_param": {
                "type": "integer", 
                "description": "Description of optional parameter",
                "default": 0
            },
            "list_param": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of values"
            }
        },
        "required": ["required_param"]  # Only required parameters listed here
    }
)
def my_new_tool(required_param: str, 
                optional_param: Optional[int] = None,
                list_param: List[str] = []) -> Dict[str, Any]:
    # Implementation goes here
    pass
```

### 4. Implement the Operation Function

Wrap your HiCAD API calls in an inner operation function:

```python
def my_new_tool(required_param: str, 
                optional_param: Optional[int] = None,
                list_param: List[str] = []) -> Dict[str, Any]:
    def operation():
        # Import required HiCAD modules
        from ISD.CAD.Creators import CreatorFactory
        from ISD.CAD.Contexts import UnconstrainedContext
        
        # Create and use HiCAD context
        ctx_mgr = HiCADContextManager(connection_manager)
        context = ctx_mgr.create_unconstrained_context()
        ctx_mgr.begin_context(context)
        
        try:
            # Perform HiCAD operations
            result = CreatorFactory.SomeMethod(required_param)
            
            # Format and return result
            return {
                "success": True,
                "result": str(result),
                "message": f"Successfully performed operation with {required_param}"
            }
        finally:
            # Always clean up context
            ctx_mgr.end_context()
            ctx_mgr.cleanup_contexts()
    
    # Use the error handling wrapper
    return handle_hicad_operation(operation)
```

### 5. Register the Tool

Add your tool to the appropriate registration function in the module:

```python
def register_geometry_tools(mcp: FastMCP, connection_manager: HiCADConnectionManager):
    # ... existing tools ...
    
    @mcp.tool(
        # ... tool definition ...
    )
    def my_new_tool(...):
        # ... implementation ...
```

### 6. Add to Main Registry

Update the main tool registry in `hicad_mcp_server/tools/__init__.py`:

```python
def register_all_tools(mcp: FastMCP, connection_manager: HiCADConnectionManager):
    # ... existing registrations ...
    
    # Import and register your tools
    from .my_category_tools import register_my_category_tools
    register_my_category_tools(mcp, connection_manager)
```

## Best Practices

### Error Handling
- Always wrap HiCAD operations in the `handle_hicad_operation` function
- Use appropriate exception handling within the operation function
- Provide meaningful error messages

### Context Management
- Always create and properly dispose of HiCAD contexts
- Use try/finally blocks to ensure cleanup
- Isolate context usage per operation to prevent interference

### Parameter Validation
- Validate parameters before passing to HiCAD API
- Use appropriate defaults for optional parameters
- Provide clear descriptions for all parameters

### Return Values
- Return consistent dictionary structures
- Include success indicators and meaningful messages
- Handle both success and error cases appropriately

## Example: Complete Tool Implementation

Here's a complete example of a tool that creates a rectangle:

```python
import clr
import logging
from typing import Dict, Any, List, Optional
from fastmcp import FastMCP
from ..connection_manager import HiCADConnectionManager, HiCADContextManager
from ..error_mapper import handle_hicad_operation

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def register_geometry_tools(mcp: FastMCP, connection_manager: HiCADConnectionManager):
    # ... other tools ...
    
    @mcp.tool(
        name="hicad_create_rectangle",
        description="Create a rectangle in HiCAD with specified dimensions",
        parameters={
            "type": "object",
            "properties": {
                "width": {
                    "type": "number",
                    "description": "Width of the rectangle in millimeters"
                },
                "height": {
                    "type": "number", 
                    "description": "Height of the rectangle in millimeters"
                },
                "position": {
                    "type": "array",
                    "items": {"type": "number"},
                    "description": "Position as [x, y, z] coordinates in millimeters",
                    "default": [0, 0, 0],
                    "minItems": 3,
                    "maxItems": 3
                }
            },
            "required": ["width", "height"]
        }
    )
    def hicad_create_rectangle(width: float, height: float, 
                              position: List[float] = [0, 0, 0]) -> Dict[str, Any]:
        """Create a rectangle in HiCAD."""
        def operation():
            # Create context manager for this operation
            ctx_mgr = HiCADContextManager(connection_manager)
            
            try:
                # Create and begin an unconstrained context
                context = ctx_mgr.create_unconstrained_context()
                if not context:
                    raise Exception("Could not create HiCAD context for rectangle creation")
                
                ctx_mgr.begin_context(context)
                
                # Validate parameters
                if width <= 0 or height <= 0:
                    raise ValueError("Width and height must be positive numbers")
                
                # Create the rectangle using HiCAD API
                try:
                    from ISD.CAD.Creators import CreatorFactory
                    
                    # Attempt to create a rectangle using the CreatorFactory
                    rect_creator = getattr(CreatorFactory, 'CreateRectangle', None)
                    
                    if rect_creator:
                        # Create rectangle with specified parameters
                        pos_x, pos_y, pos_z = position
                        rectangle = rect_creator(width, height, (pos_x, pos_y, pos_z))
                        
                        # Return rectangle information
                        return {
                            "success": True,
                            "rectangle_id": str(rectangle.GetHashCode()) if hasattr(rectangle, 'GetHashCode') else "unknown",
                            "dimensions": {"width": width, "height": height},
                            "position": position,
                            "message": f"Successfully created rectangle {width}x{height}"
                        }
                    else:
                        # Fallback implementation
                        return {
                            "success": True,
                            "rectangle_id": "simulated_rect_id_12345",
                            "dimensions": {"width": width, "height": height},
                            "position": position,
                            "message": f"Simulated creation of rectangle {width}x{height}. Actual API implementation needed."
                        }
                        
                finally:
                    # Always end and clean up the context
                    ctx_mgr.end_context()
                    ctx_mgr.cleanup_contexts()
                    
            except Exception as e:
                logger.error(f"Error creating rectangle: {e}")
                raise
        
        return handle_hicad_operation(operation)
```

## Testing Your Tool

After implementing your tool:

1. Add unit tests to verify parameter validation
2. Add integration tests to verify actual functionality
3. Test error handling scenarios
4. Verify the tool appears in the `list_tools` MCP call

## Common Pitfalls

- Forgetting to import HiCAD modules inside the operation function
- Not properly cleaning up contexts
- Returning incorrect data structures
- Not handling exceptions properly
- Not following naming conventions (hicad_ prefix)

Following this guide will help ensure your tools integrate smoothly with the existing system and follow the established patterns.