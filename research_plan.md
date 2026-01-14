# HiCAD AI Assistant - Technical Groundwork Report
## Research Plan for MCP Server & RAG Database Development

## Project Overview

**Objective**: Build an AI-powered CAD assistant/copilot for HiCAD that leverages specialized infrastructure for intelligent CAD operations.

**System Architecture**:
```
User ←→ AI Assistant (Claude/GPT/etc.) ←→ MCP Server ←→ HiCAD API ←→ HiCAD Software
              ↑                              ↑
              └──────── RAG Vector DB ───────┘
```

**Key Components**:
1. **AI Assistant Interface** - User-facing conversational layer (Claude, GPT, Gemini, etc.)
2. **MCP Server** - Specialized middleware that translates AI requests into HiCAD API operations (Python-based)
3. **RAG Vector Database** - Provides HiCAD-specific context, documentation, and code examples to the AI
4. **HiCAD API Integration Layer** - .NET/COM interop bridge to HiCAD software

**Data Flow**:
- User asks AI assistant: "Create an I-beam with 300mm height"
- AI queries RAG database for HiCAD beam creation context
- AI calls MCP tool: `hicad_create_beam(profile="I", height=300)`
- MCP server translates to HiCAD API call via pythonnet/comtypes
- HiCAD executes operation and returns result
- MCP returns structured response to AI
- AI presents natural language result to user

---

## PHASE 1: API Discovery & Connection Architecture

### 1.1 Primary Research Target: RickdeM/HicadCommunity Repository

**GitHub Repository**: `RickdeM/HicadCommunity` (Known community toolkit)

**Research Objectives**:
1. **Namespace Identification**
   - Identify main namespace(s): `HiCAD.API`, `HICAD_API`, `ISD.CAD.API`, etc.
   - Document namespace hierarchy and organization patterns
   - Note any version-specific namespace differences

2. **Application Instance Retrieval**
   - Locate connection patterns:
     - `GetApplication()` methods
     - `Marshal.GetActiveObject()` usage
     - `HiCAD.Application` object initialization
     - COM `CreateObject` or `GetObject` patterns
   - Document required initialization parameters
   - Identify singleton vs. multi-instance support

3. **DLL References & Dependencies**
   - Required assemblies: `HiCAD.API.dll`, `hicad_sharp.dll`, etc.
   - Version compatibility matrix
   - Installation paths and GAC registration
   - Dependency chain analysis

### 1.2 Official Documentation Research

**Search Targets**:
- "HiCAD ESD manual" (Engineering Systems Development)
- "hicad-help.com automation" documentation
- ISD Group developer portal/SDK documentation

**Key Questions to Answer**:
1. **API Architecture Type**
   - Is it pure .NET (managed C# API)?
   - Does it use COM Interop (COM Callable Wrapper)?
   - Hybrid approach with both .NET and COM components?

2. **Execution Mode**
   - Does HiCAD support headless/batch mode?
   - GUI-required operations vs. background operations
   - Automation mode flags or settings

3. **Authentication & Licensing**
   - License validation during API access
   - Network license considerations
   - Automation-specific licensing requirements

### 1.3 Additional API Research

**Explore**:
- Plugin architecture and extension points
- Event handling and callback mechanisms
- Transaction/undo system integration
- Error handling patterns and exception types
- Threading model (STA/MTA requirements for COM)

**Deliverables**:
- Connection method recommendation (pythonnet vs. comtypes)
- Required Python packages and .NET runtime version
- Architecture diagram showing connection flow
- Security and permission requirements

---

## PHASE 2: Data Structure Analysis (Vector DB Preparation)

### 2.1 Critical Use Case Code Examples

**Research Target Examples**:

1. **Steel Construction (Stahlbau) API**
   ```
   Search for: "Creating a Beam", "IBeam", "Steel Profile", "Structural Member"
   Goal: Understand geometry creation and parametric definition
   ```

2. **Product Structure Traversal**
   ```
   Search for: "Assembly iteration", "Part hierarchy", "BOM generation", "GetChildren"
   Goal: Document tree traversal patterns and object relationships
   ```

3. **User Attributes & Properties**
   ```
   Search for: "Custom properties", "User attributes", "Metadata", "GetAttribute"
   Goal: Map property access patterns for CAD intelligence queries
   ```

4. **Geometry Operations** (Additional)
   ```
   Search for: "Extrude", "Boolean operations", "Sketch creation"
   Goal: Understand geometric manipulation capabilities
   ```

5. **File I/O Operations** (Additional)
   ```
   Search for: "Save", "Export", "Import", "File format conversion"
   Goal: Document supported formats and conversion workflows
   ```

### 2.2 Schema Generation Targets

**Identify Top 5-10 Critical C# Classes for Reflection**:

Priority classes to analyze:
1. Application/Session class (main entry point)
2. Document/Drawing class (file management)
3. Part/Component class (geometry objects)
4. Assembly/ProductStructure class (hierarchy)
5. Attribute/Property class (metadata)
6. Geometry/Shape class (geometric primitives)
7. Transaction/Command class (operation handling)
8. Selection/Query class (object filtering)

**For Each Class, Document**:
- Public methods (parameters, return types, descriptions)
- Properties (getters/setters, data types)
- Events (for async operation monitoring)
- Enumerations (option flags, type constants)
- Common usage patterns

**Vector DB Schema Design**:
```json
{
  "class_name": "string",
  "namespace": "string",
  "methods": [
    {
      "name": "string",
      "parameters": [],
      "return_type": "string",
      "description": "string",
      "example_code": "string"
    }
  ],
  "usage_patterns": ["string"],
  "related_classes": ["string"]
}
```

### 2.3 API Capability Matrix

Create a comprehensive mapping of:
- **Creation Operations**: What objects can be created?
- **Modification Operations**: What can be edited/transformed?
- **Query Operations**: What information can be retrieved?
- **Analysis Operations**: What calculations/validations are available?
- **Export Operations**: What output formats are supported?

**Deliverables**:
- JSON schemas for top 10 classes
- API capability matrix (spreadsheet/markdown table)
- Code example library (50+ snippets)
- Vector database structure design
- Embedding strategy for semantic search

---

## PHASE 3: MCP Server Implementation Blueprint

### 3.1 Connection Method Decision

**Evaluation Criteria**:

| Approach | Pros | Cons | Use When |
|----------|------|------|----------|
| **pythonnet** | Direct .NET assembly loading, type safety, better IntelliSense | Requires .NET runtime, DLL deployment | Pure .NET API available |
| **comtypes** | Works with running instances, no DLL deployment needed | Less type safety, COM quirks | COM-based API, attach to running HiCAD |
| **Hybrid** | Flexibility, fallback options | More complex setup | Support both scenarios |

**Recommendation Format**:
```markdown
### Recommended: [pythonnet/comtypes/hybrid]

**Rationale**: [Based on API architecture findings]

**Setup Requirements**:
- Python packages: [list]
- .NET runtime: [version]
- Environment variables: [list]

**Known Limitations**: [document constraints]
```

### 3.2 Boilerplate Connection Code

**Required Outputs**:

1. **C# "Hello World" Example**
   ```csharp
   // Minimal C# snippet that:
   // 1. Connects to running HiCAD instance
   // 2. Prints current version
   // 3. Accesses basic document info
   // 4. Handles connection errors gracefully
   ```

2. **Python MCP Server Connection Example**
   ```python
   # Python code that:
   # 1. Imports necessary libraries (pythonnet/comtypes)
   # 2. Establishes connection to HiCAD
   # 3. Wraps connection in MCP tool
   # 4. Implements error handling and reconnection logic
   ```

3. **MCP Tool Definition Template**
   ```python
   # Example MCP tool definition for HiCAD operation
   # Following FastMCP or official MCP SDK patterns
   ```

### 3.3 MCP Server Architecture Design

**Core Components**:

1. **Connection Manager**
   - Singleton connection pool
   - Health checking and reconnection
   - Session state management

2. **Tool Registry**
   - Dynamic tool generation from API reflection
   - Parameter validation using JSON schemas
   - Result serialization/formatting

3. **RAG Integration Layer**
   - Vector DB query interface (accessible to both MCP server and AI assistant)
   - Semantic search for API methods and HiCAD operations
   - Example code retrieval for context augmentation
   - Documentation lookup for user queries
   - Provides context to AI assistant for better tool selection and parameter generation

4. **Error Handling & Logging**
   - Structured error responses
   - API error mapping to user-friendly messages
   - Audit logging for CAD operations

5. **Security & Permissions**
   - Read-only vs. write operations
   - User confirmation for destructive operations
   - API key/authentication management

### 3.4 MCP Tools Specification

**Initial Tool Set** (15-20 core tools):

```markdown
# Information/Query Tools (Read-only):
1. `hicad_get_version` - Get HiCAD version info
2. `hicad_list_documents` - List open documents
3. `hicad_get_document_info` - Get document metadata
4. `hicad_query_parts` - Search parts by criteria
5. `hicad_get_part_properties` - Get part attributes
6. `hicad_traverse_assembly` - Get assembly tree structure

# Creation Tools (Write operations):
7. `hicad_create_beam` - Create structural beam/column
8. `hicad_create_part` - Create generic part/component
9. `hicad_create_assembly` - Create assembly/group

# Modification Tools:
10. `hicad_modify_part` - Modify existing part properties
11. `hicad_move_part` - Move/rotate/transform parts

# File Operations:
12. `hicad_export_file` - Export to various formats (DWG, IFC, PDF)
13. `hicad_import_file` - Import external files

# Analysis Tools:
14. `hicad_run_analysis` - Execute analysis/validation

# RAG-Powered Assistant Tools:
15. `hicad_search_docs` - Search HiCAD documentation in RAG database
16. `hicad_find_examples` - Find code examples for specific operations
17. `hicad_explain_error` - Explain HiCAD error codes using RAG context

... [continue with domain-specific tools]
```

**Note**: Tools 15-17 allow the AI assistant to explicitly query the RAG database when it needs additional context beyond what's automatically injected.

**For Each Tool, Document**:
- Tool name and description
- Input parameters (JSON schema)
- Output format (JSON schema)
- Required HiCAD state/preconditions
- Error scenarios and handling
- Example invocations

---

## PHASE 4: Vector Database Design (RAG System)

### 4.1 Data Collection Strategy

**Content Sources**:
1. Official API documentation (parsed from HTML/PDF)
2. Code examples from RickdeM/HicadCommunity
3. Forum posts and community solutions
4. Reflected API metadata (methods, properties)
5. User-contributed examples and patterns

### 4.2 Embedding Strategy

**Document Chunking**:
- API method documentation: ~500 tokens per chunk
- Code examples: Complete function/class per chunk
- Conceptual docs: Paragraph-level chunks

**Metadata Schema**:
```json
{
  "chunk_id": "uuid",
  "content_type": "api_doc|code_example|forum_post",
  "api_class": "string",
  "api_method": "string",
  "hicad_version": "string",
  "tags": ["string"],
  "embedding": [float],
  "source_url": "string"
}
```

### 4.3 Query Strategy

**Retrieval Pipeline** (AI Assistant queries RAG database):
1. User query to AI assistant → AI generates embedding for HiCAD context lookup
2. Semantic search in vector DB (top-k similar chunks: API docs, examples, patterns)
3. Metadata filtering (HiCAD version compatibility, relevance score, operation type)
4. Re-ranking by recency, popularity, and relevance to user intent
5. Context assembly and injection into AI assistant's prompt
6. AI uses augmented context to select appropriate MCP tools and generate parameters

**Augmentation Patterns**:
- Include related API methods and alternative approaches (graph traversal)
- Add versioning notes and deprecation warnings
- Inject best practices, common pitfalls, and safety considerations
- Provide code examples showing similar operations
- Include parameter constraints and validation rules

**RAG Access Methods**:
1. **AI Assistant Direct Query**: AI searches RAG before calling MCP tools (for context)
2. **MCP Server Query**: Optional - MCP server can query RAG to validate parameters or suggest alternatives
3. **Hybrid Approach**: AI queries for user intent understanding, MCP queries for technical validation

---

## Expected Deliverables Summary

### Phase 1 Deliverables:
- [ ] Connection architecture document (pythonnet vs. comtypes decision)
- [ ] Required dependencies list
- [ ] API architecture type determination (COM/NET/Hybrid)
- [ ] Execution mode requirements (GUI/Headless)

### Phase 2 Deliverables:
- [ ] JSON schemas for 10+ critical classes
- [ ] API capability matrix
- [ ] 50+ code example library
- [ ] Vector DB structure design

### Phase 3 Deliverables:
- [ ] C# "Hello World" connection snippet
- [ ] Python MCP server boilerplate
- [ ] 15-20 MCP tool specifications
- [ ] Architecture diagram

### Phase 4 Deliverables:
- [ ] Vector DB schema design
- [ ] Embedding strategy document
- [ ] Query pipeline specification

---

## Success Criteria

### MCP Server Component:
1. **Connectivity**: Successfully connect to HiCAD from Python via pythonnet/comtypes
2. **API Access**: Execute at least 5 different HiCAD API operations reliably
3. **MCP Tools**: Working MCP server with 10+ functional tools
4. **Error Handling**: Graceful error handling with meaningful error messages

### RAG Database Component:
5. **Documentation Coverage**: 200+ API methods documented in vector DB
6. **Search Accuracy**: Semantic search returns relevant results with >80% accuracy
7. **Response Time**: RAG queries return results in <2 seconds

### AI Assistant Integration:
8. **Natural Language Understanding**: AI correctly interprets HiCAD-specific terminology
9. **Tool Selection**: AI selects appropriate MCP tools based on RAG context with >85% accuracy
10. **End-to-End Flow**: User can ask "Create an I-beam" and AI successfully completes the operation
11. **Context Awareness**: AI understands HiCAD version-specific differences and constraints

---

## Research Resources & Links

### Primary Sources:
- GitHub: `RickdeM/HicadCommunity`
- HiCAD Help: `hicad-help.com/automation`
- ISD Group: Official developer portal (search required)

### Secondary Sources:
- CAD automation forums (CADTutor, Eng-Tips)
- .NET Interop documentation (pythonnet, comtypes)
- MCP SDK documentation (Anthropic)

### Tools & Libraries:
- `pythonnet` - Python .NET interop
- `comtypes` - Python COM client
- `FastMCP` - Python MCP server framework
- Vector DB options: Chroma, Pinecone, Qdrant

---

## System Integration Architecture

### Component Interaction Details:

**1. AI Assistant Configuration**:
- Configure AI assistant (Claude/GPT) to recognize HiCAD MCP server
- Register MCP tools as available functions/tools for the AI
- Set up RAG database as a resource/knowledge base accessible to the AI

**2. MCP Server Deployment**:
- Run as local Python service or remote server
- Expose tools via MCP protocol (JSON-RPC over stdio or HTTP)
- Maintain persistent connection pool to HiCAD
- Log all operations for debugging and audit

**3. RAG Database Access**:
- **Option A**: MCP server includes RAG query tools that AI can call
- **Option B**: AI assistant directly accesses RAG via separate interface (e.g., MCP resource protocol)
- **Recommended**: Hybrid - AI accesses RAG for general context, MCP provides HiCAD-specific validation

**4. Workflow Example**:
```
User: "I need to create a steel frame with 5 columns"

AI Assistant:
  → Queries RAG: "HiCAD create steel column example"
  → Receives context: Column creation API, parameter requirements, best practices
  → Calls MCP tool: hicad_create_beam(profile="HEB300", count=5, spacing=4000)

MCP Server:
  → Validates parameters against HiCAD constraints
  → Translates to HiCAD API calls via pythonnet
  → Creates 5 HEB300 columns spaced 4000mm apart
  → Returns success with created object IDs

AI Assistant:
  → Formats response for user
  → "I've created 5 HEB300 steel columns with 4m spacing. Object IDs: [list]"
```

---

## Next Steps After Research

### Phase 1: Foundation (Weeks 1-2)
1. **Prototype Connection**: Test Python-to-HiCAD connection with pythonnet/comtypes
2. **Basic MCP Server**: Set up minimal MCP server with 1-2 test tools
3. **RAG POC**: Create small vector DB with 10-20 API examples

### Phase 2: Core Development (Weeks 3-4)
4. **Schema Generation**: Run reflection on top 10 identified classes
5. **Vector DB Population**: Ingest 100+ API methods, examples, and documentation
6. **Expand MCP Tools**: Implement 10+ core tools for common operations

### Phase 3: Integration (Weeks 5-6)
7. **AI Assistant Setup**: Configure Claude/GPT to use MCP server
8. **RAG Integration**: Connect AI to RAG database for context retrieval
9. **End-to-End Testing**: Test complete workflows from user query to HiCAD action

### Phase 4: Refinement (Weeks 7-8)
10. **Error Handling**: Improve error messages and recovery mechanisms
11. **Performance Optimization**: Optimize RAG queries and MCP tool execution
12. **User Testing**: Validate with real HiCAD users and use cases
13. **Documentation**: Create user guide, API reference, and deployment guide

---

## Notes & Considerations

### Technical Considerations:
- **Version Compatibility**: Document which HiCAD versions are supported (2020+, 2023+, etc.)
- **Performance**: Consider caching strategies for repeated API calls and RAG queries
- **Concurrency**: Understand threading model for parallel operations (STA/MTA for COM)
- **Error Recovery**: Implement robust error handling for CAD crashes and connection loss
- **Safety**: Implement safeguards for destructive operations (backups, confirmation prompts, undo support)

### AI Assistant Considerations:
- **Context Window Management**: RAG results must fit within AI's context limits
- **Tool Calling Reliability**: AI must consistently call tools with correct parameters
- **HiCAD Terminology**: AI needs to understand domain-specific CAD and steel construction terms
- **Multi-Step Operations**: Design tools to support complex workflows requiring multiple API calls
- **User Feedback**: AI should confirm actions before executing destructive operations

### MCP Integration Considerations:
- **Protocol Version**: Ensure compatibility with MCP protocol version used by AI assistant
- **Transport Method**: Choose stdio, HTTP, or SSE based on deployment environment
- **Authentication**: Secure MCP server if exposed beyond localhost
- **Rate Limiting**: Prevent abuse with appropriate throttling
- **Logging & Monitoring**: Track tool usage, errors, and performance metrics
