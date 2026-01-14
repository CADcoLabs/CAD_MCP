# HiCAD AI Assistant - Improved Research & Implementation Plan
## Using Qwen-Agent Framework with MCP Integration

---

## EXECUTIVE SUMMARY: Key Changes from Original Plan

### 🎯 **Architectural Simplification**
The original plan proposed building custom MCP integration and RAG systems from scratch. **After analyzing the Qwen-Agent framework**, we can leverage:
- ✅ **Built-in MCP client** (no custom integration needed)
- ✅ **Native RAG solution** (1M-token context handling)
- ✅ **Multi-agent orchestration** (parallel function calling)
- ✅ **Local deployment support** (Qwen3-4B models)

### 📐 **Revised System Architecture**

```
┌─────────────────────────────────────────────────────────────┐
│                         USER                                 │
└─────────────┬───────────────────────────────────────────────┘
              │ Natural Language Commands
              ↓
┌─────────────────────────────────────────────────────────────┐
│              QWEN-AGENT FRAMEWORK                            │
│  ┌────────────────────┐         ┌───────────────────┐       │
│  │  Qwen3-4B-Thinking │◄────────┤   Built-in RAG    │       │
│  │  (Local LLM)       │         │   (HiCAD Context) │       │
│  └────────┬───────────┘         └───────────────────┘       │
│           │ Tool Calls                                       │
│           ↓                                                  │
│  ┌──────────────────────┐                                   │
│  │   MCP Client         │ (Native Qwen-Agent support)       │
│  │   (Built-in)         │                                   │
│  └────────┬─────────────┘                                   │
└───────────┼──────────────────────────────────────────────────┘
            │ MCP Protocol (JSON-RPC)
            ↓
┌─────────────────────────────────────────────────────────────┐
│            HICAD MCP SERVER (Python)                         │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  MCP Tool Registry:                                   │   │
│  │  - hicad_get_version()                               │   │
│  │  - hicad_create_beam(profile, height, ...)          │   │
│  │  - hicad_query_parts(filter_criteria)               │   │
│  │  - hicad_export_file(format, path)                  │   │
│  │  - ... (15+ tools)                                   │   │
│  └──────────────────┬───────────────────────────────────┘   │
│                     │                                        │
│  ┌──────────────────▼───────────────────────────────────┐   │
│  │  Connection Layer (pythonnet or comtypes)            │   │
│  └──────────────────┬───────────────────────────────────┘   │
└────────────────────┼────────────────────────────────────────┘
                     │ .NET/COM Interop
                     ↓
┌─────────────────────────────────────────────────────────────┐
│                 HICAD APPLICATION                            │
│              (.NET API / COM Interface)                      │
└─────────────────────────────────────────────────────────────┘
```

### 🔑 **Key Simplifications**

| Component | Original Plan | Improved Plan (Qwen-Agent) |
|-----------|--------------|---------------------------|
| **MCP Integration** | Build custom MCP client in Python | Use Qwen-Agent's built-in MCP client |
| **RAG System** | Build vector DB from scratch (Chroma/Pinecone) | Use Qwen-Agent's native RAG (supports 1M tokens) |
| **AI Framework** | Generic MCP server + separate AI assistant | Unified Qwen-Agent framework |
| **Agent Orchestration** | Custom tool-calling logic | Built-in `Assistant`, `ReActChat`, `FnCallAgent` |
| **Deployment** | Cloud API (Claude/GPT) + local fallback | **Primary: Local Qwen3-4B** via vLLM/Ollama |
| **Complexity** | High (3 separate systems to integrate) | **Low (Single framework handles all)** |

---

## PROJECT SCOPE & GOALS

### Primary Objective
Build a **local-first, cost-effective** HiCAD AI assistant powered by Qwen3-4B models using the Qwen-Agent framework, with live access to HiCAD API operations via a custom MCP server.

### Success Criteria
1. ✅ **Local LLM Integration**: Qwen3-4B-Thinking running via Ollama/vLLM
2. ✅ **MCP Server Operational**: 15+ HiCAD tools exposed via MCP protocol
3. ✅ **RAG Database Populated**: 200+ HiCAD API methods, examples, and docs indexed
4. ✅ **End-to-End Workflow**: User says "Create an I-beam 300mm high" → HiCAD executes correctly
5. ✅ **Error Handling**: Graceful failures with helpful error messages
6. ✅ **Performance**: <5 second response time for simple operations
7. ✅ **Cost**: $0 inference cost (local LLM), <$50/month infrastructure

---

## PHASE-BY-PHASE IMPLEMENTATION PLAN

### **PHASE 0: Project Foundation** ⭐ (Week 1)
**Goal**: Establish project structure, documentation, and development environment.

#### Task 0.1: Project Genesis & Documentation Setup
- **Assigned To**: Claude Sonnet 4.5 (You/Lead Architect)
- **Deliverables**:
  - ✅ `project_genesis.md` - Project charter, coding standards, behavioral expectations
  - ✅ `SessionHandoff.md` - Template for session-to-session context transfer
  - ✅ `.env.template` - Environment variable structure
  - ✅ `requirements.txt` - Python dependencies
  - ✅ `delegation_strategy.md` - AI model assignment matrix
  - ✅ `task_completion_report_template.md` - Standardized validation format
- **Success Criteria**: All templates created and committed to repo
- **Dependencies**: None (foundational task)

#### Task 0.2: Development Environment Setup
- **Assigned To**: Haiku 4.5 (Fast automation)
- **Deliverables**:
  - Python 3.10+ virtual environment configured
  - Node.js 18+ installed (for MCP server development)
  - Git repository initialized with `.gitignore`
  - Folder structure created:
    ```
    CAD_MCP/
    ├── docs/               # Research findings, schemas, diagrams
    ├── hicad_mcp_server/   # MCP server code (Python)
    ├── qwen_agent_config/  # Qwen-Agent configuration files
    ├── rag_data/           # RAG database content (docs, examples)
    ├── tests/              # Unit and integration tests
    ├── examples/           # Sample HiCAD automation scripts
    └── DELETED/            # Archive for removed files (per user instructions)
    ```
- **Success Criteria**: Environment runs `python --version` (3.10+), `node --version` (18+), folders created
- **Dependencies**: None

#### Task 0.3: Qwen-Agent Installation & Verification
- **Assigned To**: Haiku 4.5
- **Deliverables**:
  - Install `qwen-agent[gui,mcp,rag]` in virtual environment
  - Install Ollama with Qwen3-4B-Thinking model (`ollama pull qwen3:thinking`)
  - Verify MCP client functionality with test MCP server
  - Document installation steps in `docs/qwen_agent_setup.md`
- **Success Criteria**:
  - `python -c "import qwen_agent; print(qwen_agent.__version__)"` succeeds
  - `ollama run qwen3:thinking "Hello"` responds correctly
  - Test MCP server connects successfully
- **Dependencies**: Task 0.2 (environment setup)

---

### **PHASE 1: HiCAD API Discovery & Connection Architecture** (Weeks 1-2)

#### Task 1.1: Analyze RickdeM/HicadCommunity Repository
- **Assigned To**: Gemini 3 Pro (Best for browsing/research)
- **Task Description**:
  - Clone and analyze `RickdeM/HicadCommunity` GitHub repository
  - Document **all** API connection patterns found:
    - Namespace identification (e.g., `HiCAD.API`, `ISD.CAD.API`)
    - Application instance retrieval methods (`GetApplication()`, `Marshal.GetActiveObject()`)
    - DLL references and dependencies
    - COM ProgIDs (if COM-based)
  - Extract 10+ working code examples
- **Deliverables**:
  - `docs/hicad_api_connection_patterns.md`
  - `examples/c_sharp/hello_world_hicad.cs` (minimal working example)
  - `task_completion_report.md` with validation evidence
- **Success Criteria**:
  - At least 3 different connection methods documented
  - Namespace hierarchy clearly mapped
  - C# code examples compile successfully (verified by delegation reviewer)
- **Dependencies**: Task 0.2 (git setup)
- **Validation By**: GPT-5.2 Codex (deep logic verification)

#### Task 1.2: Official Documentation Research (Web Search)
- **Assigned To**: Gemini 3 Pro
- **Task Description**:
  - Search for and retrieve:
    - "HiCAD ESD manual" (Engineering Systems Development)
    - "hicad-help.com automation" documentation
    - ISD Group developer portal/SDK downloads
  - Determine API architecture type:
    - Pure .NET managed API?
    - COM Interop (COM Callable Wrapper)?
    - Hybrid approach?
  - Document execution modes (GUI-required vs. headless/batch)
  - Identify licensing requirements for automation
- **Deliverables**:
  - `docs/hicad_official_documentation.md`
  - PDF/HTML copies of found documentation (in `rag_data/official_docs/`)
  - Architecture determination report
  - `task_completion_report.md`
- **Success Criteria**:
  - API architecture type definitively identified
  - Execution mode requirements clarified
  - At least 2 official documentation sources retrieved
- **Dependencies**: None (parallel with Task 1.1)
- **Validation By**: Claude Opus 4.5 (comprehensive analysis)

#### Task 1.3: Connection Method Decision & Prototype
- **Assigned To**: GPT-5.2 Codex (Deep logic & technical decision-making)
- **Task Description**:
  - Based on findings from Tasks 1.1 and 1.2, decide:
    - **pythonnet** (for .NET assemblies)
    - **comtypes** (for COM interfaces)
    - **Hybrid** (support both)
  - Create prototype Python scripts:
    - `hicad_mcp_server/prototypes/pythonnet_connection.py`
    - `hicad_mcp_server/prototypes/comtypes_connection.py`
  - Test connection to running HiCAD instance
  - Retrieve and print HiCAD version and active document info
- **Deliverables**:
  - `docs/connection_method_recommendation.md` with:
    - Decision rationale
    - Setup requirements (packages, runtime versions, env vars)
    - Known limitations and workarounds
  - Working prototype scripts (2 files)
  - `task_completion_report.md` with **screenshot evidence** of successful connection
- **Success Criteria**:
  - Prototype successfully connects to HiCAD
  - Retrieves version string (e.g., "HiCAD 2023 SP1")
  - No critical blockers identified
- **Dependencies**: Tasks 1.1 and 1.2 (API discovery complete)
- **Validation By**: Claude Sonnet 4.5 (integration validation)

---

### **PHASE 2: HiCAD API Schema Generation & RAG Data Preparation** (Weeks 2-3)

#### Task 2.1: Extract Top 10 Critical Classes via Reflection
- **Assigned To**: GPT-5.2 Codex
- **Task Description**:
  - Using the connection method from Task 1.3, write a C# reflection script:
    - Load HiCAD API assembly
    - Extract class metadata for:
      1. Application/Session class
      2. Document/Drawing class
      3. Part/Component class
      4. Assembly/ProductStructure class
      5. Attribute/Property class
      6. Geometry/Shape class
      7. Transaction/Command class
      8. Selection/Query class
      9. Export/Import class
      10. (Identify 10th based on findings)
    - For each class, output:
      - Public methods (name, parameters, return type, XML doc comments)
      - Properties (name, type, getter/setter availability)
      - Events (if any)
      - Enumerations used
  - Output as JSON schemas
- **Deliverables**:
  - `hicad_mcp_server/schema_generator/reflect_api.cs` (reflection tool)
  - `rag_data/api_schemas/*.json` (10 JSON schema files)
  - `task_completion_report.md` with sample schema excerpts
- **Success Criteria**:
  - 10 JSON schemas generated
  - Each schema includes ≥5 methods with complete signatures
  - Schemas validate against JSON Schema Draft 7
- **Dependencies**: Task 1.3 (connection method established)
- **Validation By**: Claude Opus 4.5 (schema completeness check)

#### Task 2.2: Collect Use Case Code Examples
- **Assigned To**: GLM 4.7 (Cost-efficient, good at pattern recognition)
- **Task Description**:
  - From `RickdeM/HicadCommunity` and official docs, extract ≥50 code examples covering:
    - Steel construction (beam/column creation)
    - Product structure traversal (BOM generation)
    - User attributes/properties (metadata access)
    - Geometry operations (extrude, boolean ops)
    - File I/O (save, export, import)
  - Organize by category in `examples/c_sharp/use_cases/`
  - Add metadata header to each example:
    ```csharp
    // Category: Steel Construction
    // Operation: Create I-Beam
    // HiCAD Version: 2023+
    // API Classes Used: Beam, Profile, Assembly
    // Description: Creates a parametric I-beam with specified dimensions
    ```
- **Deliverables**:
  - `examples/c_sharp/use_cases/*.cs` (≥50 files)
  - `docs/use_case_index.md` (categorized listing)
  - `task_completion_report.md`
- **Success Criteria**:
  - 50+ examples collected
  - All 5 categories represented
  - Each example includes metadata header
- **Dependencies**: Task 1.1 (repository analysis)
- **Validation By**: Gemini 3 Pro (categorization review)

#### Task 2.3: API Capability Matrix Generation
- **Assigned To**: Gemini 3 Pro (Excellent at structured data generation)
- **Task Description**:
  - Create a comprehensive matrix mapping:
    - **Creation Operations**: Objects that can be created
    - **Modification Operations**: Edit/transform capabilities
    - **Query Operations**: Information retrieval methods
    - **Analysis Operations**: Calculations/validations
    - **Export Operations**: Output formats supported
  - Cross-reference with HiCAD documentation for accuracy
  - Generate as Markdown table and JSON
- **Deliverables**:
  - `docs/api_capability_matrix.md` (human-readable)
  - `rag_data/api_capability_matrix.json` (machine-readable)
  - `task_completion_report.md`
- **Success Criteria**:
  - Matrix includes ≥100 API operations
  - All 5 operation categories populated
  - JSON validates and is parseable
- **Dependencies**: Tasks 2.1 and 2.2 (class schemas + examples collected)
- **Validation By**: Claude Sonnet 4.5 (cross-check against official docs)

#### Task 2.4: RAG Database Structure Design
- **Assigned To**: Claude Opus 4.5 (Architectural planning)
- **Task Description**:
  - Design the RAG database schema leveraging **Qwen-Agent's built-in RAG system**:
    - Document chunking strategy (method-level, class-level, concept-level)
    - Metadata structure for filtering (HiCAD version, operation type, complexity)
    - Embedding strategy (use Qwen-Agent's default or custom?)
    - Query pipeline design (semantic search + metadata filters)
  - Specify how Qwen-Agent will ingest:
    - API schemas from Task 2.1
    - Code examples from Task 2.2
    - Official documentation from Task 1.2
- **Deliverables**:
  - `docs/rag_database_design.md` with:
    - Schema definition
    - Ingestion pipeline specification
    - Query strategy
    - Example queries and expected results
  - `qwen_agent_config/rag_config.json` (Qwen-Agent RAG configuration)
  - `task_completion_report.md`
- **Success Criteria**:
  - RAG schema supports version filtering
  - Chunking strategy balances context window and granularity
  - Query pipeline design includes re-ranking
- **Dependencies**: Tasks 2.1, 2.2, 2.3 (all data sources identified)
- **Validation By**: GPT-5.2 Codex (technical feasibility review)

---

### **PHASE 3: MCP Server Implementation** (Weeks 3-4)

#### Task 3.1: MCP Server Boilerplate & Connection Manager
- **Assigned To**: GPT-5.2 Codex (Deep implementation logic)
- **Task Description**:
  - Create the HiCAD MCP server foundation:
    - FastMCP or official Python MCP SDK setup
    - Connection manager (singleton pattern)
      - Connect to HiCAD using pythonnet/comtypes (from Task 1.3)
      - Health check and reconnection logic
      - Session state management
    - Basic error handling and logging
  - Implement **2 test tools**:
    - `hicad_get_version` → Returns HiCAD version string
    - `hicad_list_documents` → Returns list of open documents
- **Deliverables**:
  - `hicad_mcp_server/server.py` (main MCP server entry point)
  - `hicad_mcp_server/connection_manager.py`
  - `hicad_mcp_server/tools/test_tools.py` (2 test tools)
  - `docs/mcp_server_architecture.md`
  - `task_completion_report.md` with:
    - Server startup logs
    - Evidence of successful HiCAD connection
    - Test tool invocation results
- **Success Criteria**:
  - MCP server starts without errors
  - Connects to running HiCAD instance
  - Both test tools return valid data
  - Server responds to MCP protocol requests
- **Dependencies**: Task 1.3 (connection method), Task 0.3 (Qwen-Agent MCP client)
- **Validation By**: Claude Sonnet 4.5 (end-to-end connection test)

#### Task 3.2: Implement Core MCP Tools (Read-Only Operations)
- **Assigned To**: GLM 4.7 (Cost-efficient for structured implementation)
- **Task Description**:
  - Implement 6 **read-only** MCP tools based on API schemas from Phase 2:
    1. `hicad_get_document_info(doc_id)` → Document metadata
    2. `hicad_query_parts(filter_criteria)` → Search parts by attributes
    3. `hicad_get_part_properties(part_id)` → Retrieve part attributes
    4. `hicad_traverse_assembly(assembly_id, depth)` → Get assembly tree
    5. `hicad_get_material_info(material_name)` → Material properties
    6. `hicad_list_layers()` → Available drawing layers
  - Each tool must:
    - Validate input parameters (JSON schema)
    - Handle HiCAD API exceptions gracefully
    - Return structured JSON responses
    - Include logging for debugging
- **Deliverables**:
  - `hicad_mcp_server/tools/read_operations.py`
  - `tests/test_read_operations.py` (unit tests)
  - `docs/tool_specifications.md` (parameter schemas, examples)
  - `task_completion_report.md` with test results
- **Success Criteria**:
  - All 6 tools implement successfully
  - Unit tests pass (≥80% code coverage)
  - Tools return valid JSON for typical inputs
  - Error handling tested with invalid inputs
- **Dependencies**: Task 3.1 (MCP server foundation), Task 2.1 (API schemas)
- **Validation By**: GPT-5.2 Codex (code review + edge case testing)

#### Task 3.3: Implement Creation & Modification Tools
- **Assigned To**: GPT-5.2 Codex (Complex logic for write operations)
- **Task Description**:
  - Implement 7 **write operation** MCP tools:
    1. `hicad_create_beam(profile, height, width, length, position)` → Steel beam creation
    2. `hicad_create_part(geometry_type, parameters)` → Generic part creation
    3. `hicad_create_assembly(name, parts)` → Assembly grouping
    4. `hicad_modify_part(part_id, property_name, new_value)` → Property updates
    5. `hicad_move_part(part_id, translation_vector)` → Position changes
    6. `hicad_rotate_part(part_id, axis, angle)` → Rotation transforms
    7. `hicad_delete_part(part_id, confirm=True)` → Part deletion (with safety check)
  - **Critical**: Add transaction support and undo capability
  - Add user confirmation for destructive operations (delete, overwrite)
- **Deliverables**:
  - `hicad_mcp_server/tools/write_operations.py`
  - `tests/test_write_operations.py`
  - Update `docs/tool_specifications.md`
  - `task_completion_report.md` with:
    - Creation test screenshots from HiCAD
    - Transaction rollback test evidence
- **Success Criteria**:
  - All 7 tools work correctly in HiCAD
  - Undo/redo integration functional
  - Confirmation prompts prevent accidental data loss
  - Integration tests pass in live HiCAD environment
- **Dependencies**: Task 3.2 (read tools complete), Task 2.1 (API schemas)
- **Validation By**: Claude Opus 4.5 (safety and error handling review)

#### Task 3.4: Implement File I/O & Export Tools
- **Assigned To**: GLM 4.7 (Structured I/O operations)
- **Task Description**:
  - Implement 4 **file operation** MCP tools:
    1. `hicad_save_document(path, overwrite=False)` → Save current document
    2. `hicad_export_file(format, path, options)` → Export to DWG, IFC, PDF, STEP
    3. `hicad_import_file(format, path, target_assembly)` → Import external files
    4. `hicad_batch_export(doc_ids, format, output_folder)` → Batch export
  - Support common formats:
    - DWG (AutoCAD)
    - IFC (Building Information Modeling)
    - PDF (documentation)
    - STEP (3D exchange format)
- **Deliverables**:
  - `hicad_mcp_server/tools/file_operations.py`
  - `tests/test_file_operations.py`
  - Update `docs/tool_specifications.md`
  - `task_completion_report.md` with sample exported files
- **Success Criteria**:
  - Export to all 4 formats succeeds
  - Batch export handles ≥10 documents
  - Import validates file formats before processing
  - File path handling works across Windows/Linux (if applicable)
- **Dependencies**: Task 3.2 (read operations for validation)
- **Validation By**: Gemini 3 Pro (file format validation)

---

### **PHASE 4: Qwen-Agent Integration & RAG Population** (Weeks 4-5)

#### Task 4.1: Populate RAG Database with HiCAD Knowledge
- **Assigned To**: Gemini 3 Pro (Data processing & structuring)
- **Task Description**:
  - Using Qwen-Agent's RAG ingestion API, populate the database with:
    - API schemas from Task 2.1 (10 classes)
    - Code examples from Task 2.2 (50+ snippets)
    - Official documentation from Task 1.2
    - API capability matrix from Task 2.3
  - Generate embeddings using Qwen-Agent's default embedding model
  - Add metadata tags:
    - `hicad_version`: "2023", "2024", etc.
    - `operation_type`: "creation", "modification", "query", "export"
    - `complexity`: "beginner", "intermediate", "advanced"
    - `api_class`: Class name from schemas
- **Deliverables**:
  - `qwen_agent_config/rag_ingest.py` (ingestion script)
  - RAG database populated (verify via Qwen-Agent tools)
  - `docs/rag_population_report.md` with:
    - Total documents ingested
    - Sample queries and retrieval results
  - `task_completion_report.md`
- **Success Criteria**:
  - ≥200 API methods indexed
  - ≥50 code examples searchable
  - Test query: "How do I create an I-beam?" returns relevant results
  - Metadata filtering works correctly
- **Dependencies**: Task 2.4 (RAG design), All Phase 2 tasks (data sources)
- **Validation By**: Claude Opus 4.5 (semantic search quality assessment)

#### Task 4.2: Configure Qwen-Agent with MCP Server Connection
- **Assigned To**: GPT-5.2 Codex (Integration logic)
- **Task Description**:
  - Create Qwen-Agent configuration to connect to HiCAD MCP server:
    - Define MCP server connection in `qwen_agent_config/mcp_servers.json`:
      ```json
      {
        "mcpServers": {
          "hicad": {
            "command": "python",
            "args": ["hicad_mcp_server/server.py"],
            "env": {
              "HICAD_INSTALL_PATH": "...",
              "PYTHONNET_RUNTIME": "..."
            }
          }
        }
      }
      ```
    - Create Qwen-Agent `Assistant` with:
      - LLM: Ollama Qwen3-4B-Thinking (local)
      - Function list: All HiCAD MCP tools
      - RAG database: From Task 4.1
      - System prompt optimized for CAD operations
  - Test end-to-end flow: User prompt → RAG query → Tool selection → HiCAD execution
- **Deliverables**:
  - `qwen_agent_config/mcp_servers.json`
  - `qwen_agent_config/agent_config.py` (Agent initialization)
  - `qwen_agent_config/system_prompt.txt` (Optimized CAD assistant prompt)
  - `task_completion_report.md` with:
    - Agent initialization logs
    - Test conversation transcript
    - Evidence of RAG retrieval + tool calling
- **Success Criteria**:
  - Qwen-Agent connects to MCP server successfully
  - Agent can list available HiCAD tools
  - Test query: "Show me HiCAD version" returns correct result
  - RAG context appears in agent responses
- **Dependencies**: Task 3.1-3.4 (MCP server complete), Task 4.1 (RAG populated)
- **Validation By**: Claude Sonnet 4.5 (end-to-end integration test)

#### Task 4.3: Optimize System Prompt for CAD Operations
- **Assigned To**: Claude Opus 4.5 (Advanced prompt engineering)
- **Task Description**:
  - Develop a specialized system prompt for the Qwen-Agent `Assistant` that:
    - Defines CAD-specific terminology (beam, assembly, profile, extrude, etc.)
    - Establishes safety protocols:
      - Always confirm before destructive operations
      - Validate parameters against HiCAD constraints
      - Provide undo instructions after modifications
    - Teaches tool selection logic:
      - When to query RAG vs. call tools directly
      - How to chain multiple tools for complex workflows
      - Error recovery strategies
    - Includes examples of ideal conversations:
      - User: "Create an HEB300 beam 5 meters long"
      - Assistant: [queries RAG for HEB300 profile] → [calls hicad_create_beam] → [confirms creation]
  - Create prompt versions for different user expertise levels:
    - `system_prompt_beginner.txt` (verbose, educational)
    - `system_prompt_expert.txt` (concise, assumes knowledge)
- **Deliverables**:
  - `qwen_agent_config/system_prompt_beginner.txt`
  - `qwen_agent_config/system_prompt_expert.txt`
  - `docs/prompt_engineering_guide.md` (rationale, iteration history)
  - `task_completion_report.md` with:
    - A/B test results (beginner vs. expert prompt)
    - Sample conversations demonstrating improvements
- **Success Criteria**:
  - Prompts reduce tool-calling errors by ≥30% vs. baseline
  - Safety confirmations trigger for all destructive operations
  - User satisfaction rating ≥4/5 in test conversations (manual evaluation)
- **Dependencies**: Task 4.2 (agent configured)
- **Validation By**: Claude Sonnet 4.5 (human evaluation + metrics analysis)

---

### **PHASE 5: Testing, Validation & Refinement** (Weeks 5-6)

#### Task 5.1: Unit & Integration Testing
- **Assigned To**: GLM 4.7 (Systematic test implementation)
- **Task Description**:
  - Expand test coverage to ≥85% for:
    - MCP server connection manager
    - All 19 MCP tools (from Tasks 3.2-3.4)
    - Error handling paths
  - Create integration tests:
    - Multi-tool workflows (e.g., create beam → modify → export)
    - RAG retrieval + tool execution chains
    - Concurrent request handling
  - Set up CI/CD pipeline (GitHub Actions or equivalent):
    - Run tests on every commit
    - Mock HiCAD API for automated testing (no GUI required)
- **Deliverables**:
  - `tests/unit/*.py` (unit tests for each module)
  - `tests/integration/*.py` (workflow tests)
  - `.github/workflows/ci.yml` (CI configuration)
  - `task_completion_report.md` with:
    - Test coverage report
    - CI pipeline execution logs
- **Success Criteria**:
  - ≥85% code coverage achieved
  - All integration tests pass
  - CI pipeline runs successfully on 3 consecutive commits
- **Dependencies**: All Phase 3 tasks (MCP server implementation)
- **Validation By**: GPT-5.2 Codex (test quality review)

#### Task 5.2: Performance Optimization & Benchmarking
- **Assigned To**: Haiku 4.5 (Fast, focused optimization)
- **Task Description**:
  - Profile the system to identify bottlenecks:
    - MCP server response times
    - RAG query latency
    - HiCAD API call overhead
    - Qwen3-4B inference time
  - Optimize:
    - Add caching for repeated HiCAD API calls (e.g., material database)
    - Implement connection pooling if multi-threaded
    - Optimize RAG chunk retrieval (adjust top-k, re-ranking)
    - Tune Ollama inference parameters (context size, temperature)
  - Benchmark against targets:
    - Simple query (e.g., "Get HiCAD version"): <2 seconds
    - Complex operation (e.g., "Create 10 beams in assembly"): <10 seconds
    - RAG-augmented response: <5 seconds
- **Deliverables**:
  - `docs/performance_report.md` with:
    - Before/after benchmark comparison
    - Bottleneck analysis
    - Optimization recommendations
  - `hicad_mcp_server/cache_manager.py` (if caching implemented)
  - `task_completion_report.md`
- **Success Criteria**:
  - All performance targets met
  - Cache hit rate ≥60% for repeated queries
  - No memory leaks detected in 1-hour stress test
- **Dependencies**: Task 5.1 (testing infrastructure)
- **Validation By**: GPT-5.2 Codex (profiling analysis)

#### Task 5.3: Error Handling & User Experience Improvements
- **Assigned To**: Gemini 3 Pro (User-facing refinement)
- **Task Description**:
  - Improve error messages:
    - Map HiCAD API exceptions to user-friendly explanations
    - Add troubleshooting tips (e.g., "Ensure HiCAD is running and a document is open")
    - Include links to relevant documentation
  - Enhance Qwen-Agent responses:
    - Add visual formatting (code blocks, bullet points)
    - Provide step-by-step confirmations for multi-step operations
    - Suggest alternative approaches when operations fail
  - Create user-facing documentation:
    - `docs/user_guide.md` - How to install and use the assistant
    - `docs/troubleshooting.md` - Common issues and solutions
    - `docs/examples.md` - Real-world usage scenarios
- **Deliverables**:
  - `hicad_mcp_server/error_mapper.py` (exception translation)
  - `docs/user_guide.md`
  - `docs/troubleshooting.md`
  - `docs/examples.md`
  - `task_completion_report.md` with:
    - Before/after examples of error messages
    - User testing feedback (if available)
- **Success Criteria**:
  - Error messages include actionable guidance
  - Documentation covers installation, usage, and troubleshooting
  - ≥5 real-world example scenarios documented
- **Dependencies**: Task 4.3 (optimized prompts), Task 5.1 (error paths tested)
- **Validation By**: Claude Sonnet 4.5 (documentation quality + UX review)

#### Task 5.4: End-to-End Validation with Real HiCAD Workflows
- **Assigned To**: Claude Opus 4.5 (Comprehensive validation)
- **Task Description**:
  - Design and execute 10 realistic HiCAD workflows:
    1. Create a steel frame with 5 columns and 3 beams
    2. Generate a BOM (bill of materials) for an assembly
    3. Modify beam profiles across multiple parts
    4. Export a drawing to DWG and PDF formats
    5. Query parts by material and weight criteria
    6. Import an external STEP file into an assembly
    7. Traverse product structure and extract metadata
    8. Batch rename parts based on naming conventions
    9. Create and export a 3D model with annotations
    10. Perform a "what-if" analysis (modify, evaluate, undo)
  - For each workflow:
    - Define success criteria
    - Execute via Qwen-Agent (natural language commands)
    - Verify results in HiCAD application
    - Document any failures or unexpected behaviors
- **Deliverables**:
  - `tests/workflows/*.md` (10 workflow test cases)
  - `task_completion_report.md` with:
    - Pass/fail results for each workflow
    - Screenshots/videos of executions
    - Issue tracker entries for any bugs found
- **Success Criteria**:
  - ≥8/10 workflows pass without manual intervention
  - All failures have documented root causes
  - No data corruption or HiCAD crashes
- **Dependencies**: All previous tasks (full system integration)
- **Validation By**: Claude Sonnet 4.5 (lead architect approval)

---

## AI MODEL DELEGATION STRATEGY

### Task Assignment Matrix

| AI Model | Assigned Phases/Tasks | Rationale | Estimated Cost |
|----------|----------------------|-----------|----------------|
| **Claude Sonnet 4.5** | Lead Architect: Tasks 0.1, 1.3 (validation), 4.2 (validation), 5.3 (validation), 5.4 (validation) | Highest intelligence for critical decisions, integration validation, and final approval | Moderate (lead role) |
| **Claude Opus 4.5** | Tasks 1.2 (validation), 2.1 (validation), 2.4, 3.3 (validation), 4.1 (validation), 4.3, 5.4 | Deep architectural planning, safety-critical reviews, comprehensive validation | Higher (complex tasks) |
| **GPT-5.2 Codex** | Tasks 1.3, 2.1, 3.1, 3.2 (validation), 3.3, 4.2, 5.1 (validation), 5.2 (validation) | Superior coding logic, mathematical rigor, deep technical implementation | Highest cost, but highest accuracy |
| **Gemini 3 Pro** | Tasks 1.1, 1.2, 2.2 (validation), 2.3, 3.4 (validation), 4.1, 5.3 | Best for web research, multimodal data processing, user-facing refinement | Moderate-High |
| **GLM 4.7** | Tasks 2.2, 3.2, 3.4, 5.1 | Cost-efficient for structured, repetitive tasks (code collection, CRUD operations, testing) | Low (~1/7th frontier cost) |
| **Claude Haiku 4.5** | Tasks 0.2, 0.3, 5.2 | Fast automation for setup, simple scripts, performance tuning | Lowest cost, high speed |
| **Qwen3-4B-Thinking (Local)** | **End-user facing** (runtime agent, not development) | Zero inference cost, privacy-first, sufficient for guided CAD operations | $0/month (local) |
| **Qwen3-4B-Instruct (Local)** | Fallback for simple queries (if Thinking model is too slow) | Fast local responses for straightforward commands | $0/month (local) |

### Validation Workflow
```
Task Assignment → AI Executes → Generates task_completion_report.md → Validator Reviews →
  ├─ PASS → Merge to main branch, proceed to dependent tasks
  └─ FAIL → Create issue ticket, assign back to original AI or escalate to Sonnet/Opus
```

### Sequential Execution Plan (Budget-Conscious)
1. **Week 1**: Phase 0 (foundation) - Haiku → Sonnet (validation)
2. **Week 1-2**: Phase 1 (API discovery) - Gemini → Codex → Opus (validation)
3. **Week 2-3**: Phase 2 (data prep) - Codex/GLM/Gemini → Opus (validation)
4. **Week 3-4**: Phase 3 (MCP server) - Codex/GLM → Sonnet (validation)
5. **Week 4-5**: Phase 4 (integration) - Codex/Gemini/Opus → Sonnet (validation)
6. **Week 5-6**: Phase 5 (testing) - GLM/Haiku/Opus → Sonnet (final approval)

**Estimated Total Cost**: <$200 (primarily GPT-5.2 Codex and Opus 4.5 usage)
**Runtime Cost**: $0 (local Qwen3-4B models)

---

## TASK COMPLETION REPORT TEMPLATE

Each delegated task **must** generate this standardized report:

```markdown
# Task Completion Report: [Task ID - Task Name]

**Assigned To**: [AI Model Name]
**Date Completed**: [YYYY-MM-DD]
**Status**: ✅ PASS / ❌ FAIL / ⚠️ PARTIAL

---

## Deliverables Checklist
- [ ] [Deliverable 1 from task specification]
- [ ] [Deliverable 2 from task specification]
- [ ] [...]

---

## Success Criteria Validation

| Criterion | Expected | Actual | Pass/Fail |
|-----------|----------|--------|-----------|
| [Criterion 1] | [Expected outcome] | [Actual result] | ✅/❌ |
| [Criterion 2] | [Expected outcome] | [Actual result] | ✅/❌ |

---

## Evidence

### Screenshots
[Attach screenshots, terminal outputs, or HiCAD GUI captures]

### Code Samples
```[language]
[Include relevant code excerpts demonstrating functionality]
```

### Test Results
```
[Paste unit test output, integration test logs, or benchmark results]
```

---

## Issues Encountered

| Issue | Severity | Resolution |
|-------|----------|------------|
| [Description] | Low/Medium/High/Blocker | [How it was resolved or escalated] |

---

## Dependencies Met
- ✅ Task [ID]: [Name] - [Brief confirmation of usable outputs]
- ✅ Task [ID]: [Name] - [...]

---

## Validation Notes
[Space for the assigned validator to add comments after review]

**Validator**: [AI Model Name]
**Validation Date**: [YYYY-MM-DD]
**Validation Status**: ✅ APPROVED / ❌ REJECTED / 🔄 REQUIRES REVISION
**Comments**: [Detailed feedback]

---

## Handoff to Next Task
**Next Task**: [Task ID - Name]
**Required Artifacts**: [List files/outputs needed by next task]
**Special Instructions**: [Any context the next AI needs to know]
```

---

## PROJECT DOCUMENTATION TEMPLATES

### `project_genesis.md` Outline
**Purpose**: Define the project charter, immutable coding standards, and AI behavioral expectations. This document **does not change per session** and serves as the constitution of the project.

**Sections**:
1. **Project Vision & Goals**: High-level objective and success definition
2. **System Architecture**: Final target architecture (from this document)
3. **Technology Stack**:
   - Python 3.10+
   - Qwen-Agent framework
   - Qwen3-4B-Thinking (Ollama)
   - pythonnet or comtypes (TBD in Phase 1)
   - MCP protocol (JSON-RPC)
4. **Coding Standards**:
   - Python: PEP 8, type hints, docstrings (Google style)
   - C#: Microsoft conventions, XML doc comments
   - Git: Conventional Commits (feat:, fix:, docs:, test:, refactor:)
   - Testing: ≥85% coverage, pytest framework
5. **Behavioral Expectations for AI Agents**:
   - **No authorship credits** until project completion and user approval (per user instructions)
   - **Never delete files** - move to `DELETED/` folder instead
   - **No Python files in project root** - organize in appropriate subdirectories
   - **Always generate task_completion_report.md** upon finishing work
   - **Ask clarifying questions** before making architectural decisions
   - **Prioritize safety** - confirm destructive operations with users
6. **Project File Organization**: (Defined in Task 0.2)
7. **Communication Protocols**:
   - Session handoffs use `SessionHandoff.md`
   - Critical decisions require Sonnet/Opus validation
   - User approval needed for: architecture changes, external dependencies, API design
8. **Security & Privacy**:
   - No hardcoded credentials (use .env)
   - HiCAD data remains local (no cloud uploads without consent)
   - Log sanitization (redact file paths, usernames)

---

### `SessionHandoff.md` Template
**Purpose**: Transfer context between AI agents/sessions with minimal information loss.

```markdown
# Session Handoff: [Date] [Time]

**From**: [Previous AI Agent/Session ID]
**To**: [Next AI Agent/Session ID]

---

## Current Phase & Task
**Phase**: [Phase Number - Phase Name]
**Active Task**: [Task ID - Task Name]
**Status**: [Not Started / In Progress / Blocked / Completed]

---

## Completed Since Last Handoff
- ✅ [Task ID]: [Brief description] - See `task_completion_report.md` in [path]
- ✅ [Task ID]: [Brief description] - See `task_completion_report.md` in [path]

---

## Work in Progress
**Current File**: [Path to file being edited]
**Current Goal**: [What you're trying to accomplish]
**Percent Complete**: [Estimate]
**Blockers**: [Any issues preventing progress]

---

## Key Decisions Made
1. **Decision**: [e.g., "Chose pythonnet over comtypes"]
   **Rationale**: [Brief reasoning]
   **Documented In**: [docs/connection_method_recommendation.md]

---

## Open Questions / Pending Decisions
1. **Question**: [e.g., "Should we support HiCAD 2020 or only 2023+?"]
   **Options**: [A, B, C]
   **Assigned To**: [Who needs to decide - User/Sonnet/Opus]

---

## Environment State
- **HiCAD Version Tested**: [e.g., 2023 SP1]
- **Python Env**: [Active virtualenv path]
- **MCP Server Running**: ✅ Yes / ❌ No / ⚠️ Unstable
- **Qwen3-4B Model Status**: [Available / Not installed / Performance issues]

---

## Critical Files Modified
- `[file path]`: [What changed]
- `[file path]`: [What changed]

---

## Next Immediate Steps
1. [ ] [Specific action item]
2. [ ] [Specific action item]
3. [ ] [Specific action item]

---

## Notes for Next Agent
[Any context, gotchas, or tips that would help the next AI pick up where you left off]
```

---

### `.env.template`
```bash
# HiCAD Installation Paths
HICAD_INSTALL_PATH=C:\Program Files\ISD\HiCAD 2023
HICAD_API_DLL_PATH=C:\Program Files\ISD\HiCAD 2023\API\HiCAD.API.dll

# Python .NET Runtime
PYTHONNET_RUNTIME=coreclr  # or "framework" for .NET Framework
DOTNET_VERSION=6.0  # .NET runtime version

# MCP Server Configuration
MCP_SERVER_HOST=127.0.0.1
MCP_SERVER_PORT=8765

# Qwen-Agent Configuration
OLLAMA_HOST=http://localhost:11434
QWEN_MODEL_NAME=qwen3:thinking
QWEN_EMBEDDING_MODEL=qwen3:embed  # If using separate embedding model

# RAG Database
RAG_DB_PATH=./rag_data/qwen_rag.db
RAG_CHUNK_SIZE=500  # tokens per chunk
RAG_OVERLAP=50  # token overlap between chunks

# API Keys (if using cloud models for validation)
OPENROUTER_API_KEY=your_key_here  # Optional: for GPT-5.2/Gemini access
ANTHROPIC_API_KEY=your_key_here  # Optional: for Claude validation

# Logging
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR
LOG_FILE=./logs/hicad_mcp.log

# Development Flags
ENABLE_DEBUG_MODE=false
MOCK_HICAD_API=false  # For CI testing without HiCAD installed
```

---

## VALIDATION CHECKPOINTS

### Phase 1 Checkpoint (Week 2)
**Validator**: Claude Opus 4.5
**Criteria**:
- ✅ Connection to HiCAD established (pythonnet or comtypes)
- ✅ Can retrieve HiCAD version and document info
- ✅ API architecture type determined (COM/NET/Hybrid)
- ✅ ≥3 connection methods documented

**Gate Decision**: Proceed to Phase 2 if all criteria met, otherwise escalate to Sonnet 4.5

---

### Phase 2 Checkpoint (Week 3)
**Validator**: Claude Opus 4.5
**Criteria**:
- ✅ 10 critical classes reflected (JSON schemas generated)
- ✅ ≥50 code examples collected and categorized
- ✅ API capability matrix includes ≥100 operations
- ✅ RAG database structure designed

**Gate Decision**: Proceed to Phase 3 if schemas validate, otherwise assign debugging to GPT-5.2 Codex

---

### Phase 3 Checkpoint (Week 4)
**Validator**: Claude Sonnet 4.5
**Criteria**:
- ✅ MCP server starts and connects to HiCAD
- ✅ ≥17 MCP tools implemented (6 read + 7 write + 4 file ops)
- ✅ All tools pass unit tests (≥85% coverage)
- ✅ Error handling tested for invalid inputs

**Gate Decision**: Proceed to Phase 4 if end-to-end tool execution succeeds, otherwise assign debugging to GPT-5.2 Codex

---

### Phase 4 Checkpoint (Week 5)
**Validator**: Claude Sonnet 4.5
**Criteria**:
- ✅ RAG database populated (≥200 methods, ≥50 examples)
- ✅ Qwen-Agent connects to MCP server successfully
- ✅ RAG semantic search returns relevant results
- ✅ End-to-end test: "Create I-beam" executes correctly

**Gate Decision**: Proceed to Phase 5 if integration works, otherwise assign troubleshooting to Claude Opus 4.5

---

### Phase 5 Final Validation (Week 6)
**Validator**: Claude Sonnet 4.5 (Lead Architect)
**Criteria**:
- ✅ ≥8/10 real-world workflows pass
- ✅ Performance targets met (<5s response time)
- ✅ User documentation complete
- ✅ No critical bugs in issue tracker

**Gate Decision**: **PROJECT COMPLETE** if approved, otherwise create punch list for refinement

---

## RISK MITIGATION & CONTINGENCY PLANS

### Risk 1: HiCAD API Access Fails (pythonnet/comtypes issues)
**Probability**: Medium
**Impact**: Blocker
**Mitigation**:
- Task 1.3 includes **both** pythonnet and comtypes prototypes
- If one fails, fallback to the other
- If both fail, escalate to HiCAD community forum (RickdeM) or ISD support
- Contingency: Use C# wrapper executable called via subprocess (slower but functional)

### Risk 2: Qwen3-4B Performance Insufficient for Complex CAD Reasoning
**Probability**: Medium
**Impact**: High
**Mitigation**:
- Start with Qwen3-4B-Thinking (stronger reasoning)
- If fails, upgrade to Qwen3-7B or Qwen3-14B (still local)
- Contingency: Hybrid model approach (local for simple queries, cloud GPT-5.2 for complex planning)

### Risk 3: RAG Retrieval Quality Poor (irrelevant context)
**Probability**: Low
**Impact**: Medium
**Mitigation**:
- Task 4.1 includes test queries and quality assessment
- Adjust chunking strategy (method-level → class-level)
- Implement re-ranking algorithm (BM25 + semantic)
- Contingency: Manual curation of top 50 most-used API methods as "golden context"

### Risk 4: MCP Server Stability Issues (crashes, memory leaks)
**Probability**: Low
**Impact**: High
**Mitigation**:
- Task 5.2 includes 1-hour stress test
- Implement health checks and auto-restart
- Add memory profiling (py-spy, memory_profiler)
- Contingency: Wrap server in Docker container with resource limits

### Risk 5: HiCAD Licensing Blocks API Automation
**Probability**: Low (based on community repo existence)
**Impact**: Blocker
**Mitigation**:
- Task 1.2 researches licensing requirements early
- Contact ISD support for automation license if needed
- Contingency: Document as "user must verify license compliance" and proceed

---

## SUCCESS METRICS (Final Evaluation)

### Technical Metrics
- [ ] **Connectivity**: 100% uptime for HiCAD connection over 1-hour test
- [ ] **Tool Success Rate**: ≥95% of tool calls succeed (excluding user errors)
- [ ] **RAG Accuracy**: ≥80% of semantic searches return relevant top-3 results
- [ ] **Performance**: ≥90% of queries respond in <5 seconds
- [ ] **Test Coverage**: ≥85% code coverage maintained
- [ ] **Cost**: $0/month inference cost (local LLM)

### User Experience Metrics
- [ ] **Installation Time**: ≤30 minutes from download to first successful query
- [ ] **Natural Language Understanding**: ≥85% of realistic CAD commands execute correctly
- [ ] **Error Rate**: <5% of operations result in HiCAD crashes or data corruption
- [ ] **User Satisfaction**: Manual evaluation by user (target: "This is useful")

### Documentation Quality
- [ ] **Completeness**: User guide, troubleshooting, and API reference complete
- [ ] **Clarity**: External reviewer can follow installation guide without assistance
- [ ] **Examples**: ≥10 real-world usage scenarios documented

---

## NEXT STEPS AFTER PLAN APPROVAL

1. **User Reviews This Plan** → Provides feedback, asks questions
2. **Claude Sonnet 4.5 Creates** `project_genesis.md` (Task 0.1)
3. **User Approves Project Genesis** → Confirms coding standards, behavioral rules
4. **Haiku 4.5 Sets Up Environment** (Task 0.2) → Validates with `task_completion_report.md`
5. **Sonnet 4.5 Validates Setup** → Confirms Python, Node.js, folder structure
6. **Haiku 4.5 Installs Qwen-Agent** (Task 0.3) → Tests Ollama, verifies MCP client
7. **Phase 1 Begins** → Gemini 3 Pro analyzes RickdeM/HicadCommunity (Task 1.1)
   ...and so on through all phases

---

## QUESTIONS FOR USER BEFORE PROCEEDING

1. **HiCAD Version**: What version of HiCAD do you have installed? (e.g., 2020, 2023, 2024)
   - This affects API namespace discovery in Phase 1

2. **Hardware for Local LLM**: What GPU do you have available for Qwen3-4B?
   - NVIDIA GPU (model/VRAM?) → Use vLLM for speed
   - CPU-only → Use Ollama (slower but functional)
   - If insufficient, we may need to adjust model size (Qwen3-4B → 7B or cloud fallback)

3. **Budget Confirmation**: ~$200 estimated for GPT-5.2/Opus validation tasks over 6 weeks - acceptable?
   - If lower budget needed, we can shift more tasks to GLM-4.7 (cost-efficient but slightly lower quality)

4. **Delegation Frequency**: How often can you review `task_completion_report.md` and approve next tasks?
   - Daily: Fastest progress (parallel AI work)
   - Every 2-3 days: Moderate pace
   - Weekly: Slower but still achievable in 6 weeks

5. **Access to HiCAD**: Can you run test operations in HiCAD during development for validation?
   - Yes: Full integration testing possible
   - No: We'll rely on mocked APIs and defer live testing to final phase

6. **Approval for External Dependencies**: Confirm acceptable to install:
   - Qwen-Agent (`pip install qwen-agent[gui,mcp,rag]`)
   - Ollama (local LLM server) or vLLM (GPU acceleration)
   - pythonnet or comtypes (Python-.NET bridge)
   - FastMCP or official Python MCP SDK
   - pytest, black, mypy (dev tools)

---

**END OF IMPROVED RESEARCH PLAN**

This plan is now **optimized for sequential delegation**, **budget-conscious**, **built on Qwen-Agent framework**, and includes **comprehensive validation checkpoints**.

Awaiting your feedback before proceeding to create `project_genesis.md` and `SessionHandoff.md` templates! 🚀
