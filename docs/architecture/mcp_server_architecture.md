# HiCAD MCP Server Architecture

## Overview

The HiCAD MCP Server is a Python-based server that acts as an intermediary between the Qwen-Agent framework and the HiCAD CAD application. It implements the Model Context Protocol (MCP) to enable natural language commands to be translated into HiCAD operations.

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         USER                                 │
│            (Natural Language Commands)                       │
└─────────────┬───────────────────────────────────────────────┘
              │
              ↓
┌─────────────────────────────────────────────────────────────┐
│              QWEN-AGENT FRAMEWORK                            │
│  ┌────────────────────┐         ┌───────────────────┐       │
│  │  Qwen3-7B-Thinking │◄────────┤   Built-in RAG    │       │
│  │  (LM Studio)       │         │   Database        │       │
│  │  RTX 5070 TI       │         │   (HiCAD Context) │       │
│  └────────┬───────────┘         └───────────────────┘       │
│           │                                                  │
│           │ Tool Selection & Parameters                     │
│           ↓                                                  │
│  ┌──────────────────────┐                                   │
│  │   MCP Client         │ (Built-in Qwen-Agent support)     │
│  │   (Native)           │                                   │
│  └────────┬─────────────┘                                   │
└───────────┼──────────────────────────────────────────────────┘
            │
            │ MCP Protocol (JSON-RPC)
            ↓
┌─────────────────────────────────────────────────────────────┐
│         HICAD MCP SERVER (Python - Custom Built)             │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Tool Registry (15+ tools):                          │   │
│  │  • hicad_get_version()                               │   │
│  │  • hicad_create_beam(profile, height, ...)          │   │
│  │  • hicad_query_parts(filter_criteria)               │   │
│  │  • hicad_traverse_assembly(assembly_id)             │   │
│  │  • hicad_export_file(format, path)                  │   │
│  │  • ... (read, write, file I/O operations)           │   │
│  └──────────────────┬───────────────────────────────────┘   │
│                     │                                        │
│  ┌──────────────────▼───────────────────────────────────┐   │
│  │  Connection Manager                                   │   │
│  │  • pythonnet or comtypes (TBD Phase 1)               │   │
│  │  • Singleton connection pool                         │   │
│  │  • Health checks & reconnection                      │   │
│  └──────────────────┬───────────────────────────────────┘   │
└────────────────────┼────────────────────────────────────────┘
                     │
                     │ .NET/COM Interop
                     ↓
┌─────────────────────────────────────────────────────────────┐
│            HICAD 2025 APPLICATION                            │
│            (.NET API / COM Interface)                        │
└─────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. Server Core (`server.py`)
- Implements the FastMCP server framework
- Manages server lifecycle (startup/shutdown)
- Integrates with connection manager
- Registers all available tools

### 2. Connection Manager (`connection_manager.py`)
- Singleton pattern implementation for thread-safe access
- Manages HiCAD connection lifecycle
- Implements retry logic and health checks
- Handles context management for operations

### 3. Tool Registry (`tools/__init__.py`)
- Centralized registration system for MCP tools
- Organizes tools by category (version, geometry, data, file)
- Provides clean separation of concerns

### 4. Error Mapper (`error_mapper.py`)
- Translates HiCAD-specific exceptions to MCP-compliant errors
- Maps errors to standardized error codes
- Provides user-friendly error messages

### 5. Configuration System (`config.py`)
- Manages server configuration (host, port, timeouts)
- Supports environment variable overrides
- Handles connection parameters

## Connection Lifecycle Flow

1. **Server Startup**: Connection manager initialized and connects to HiCAD
2. **Tool Execution**: Each tool operation uses the shared connection
3. **Health Checks**: Periodic checks ensure connection remains active
4. **Retry Logic**: Automatic reconnection on failures
5. **Server Shutdown**: Graceful disconnection from HiCAD

## Tool Execution Flow

1. **MCP Request**: Qwen-Agent sends tool call via MCP protocol
2. **Tool Dispatch**: Server routes to appropriate tool handler
3. **Connection Check**: Verifies HiCAD connection is active
4. **Context Creation**: Sets up appropriate HiCAD context
5. **Operation Execution**: Performs HiCAD API operation
6. **Result Processing**: Formats result for MCP response
7. **Error Handling**: Maps exceptions to MCP-compliant errors
8. **Response**: Returns result to Qwen-Agent

## Error Handling Flow

1. **Operation Execution**: Tool attempts HiCAD operation
2. **Exception Catch**: Any exceptions caught by error handler
3. **Error Mapping**: Exception mapped to MCP error code
4. **Logging**: Error logged with context for debugging
5. **Response**: MCP-compliant error response returned

## Threading Model

The server uses a thread-safe singleton pattern for the connection manager:
- Each tool execution is handled in its own thread by the MCP framework
- The connection manager uses RLock for thread-safe access
- Context management is isolated per operation to prevent interference
- Connection state is protected by locks during access

## Extensibility

New tools can be added by:
1. Creating a new tool module in the `tools/` directory
2. Implementing the tool with proper type hints and documentation
3. Registering the tool in the appropriate registration function
4. Adding the registration call to the main registry
5. Writing corresponding tests

This architecture ensures that the server remains maintainable and extensible while providing reliable access to HiCAD functionality.