# HiCAD AI Assistant - Project Genesis
## Project Charter (Immutable)

**Version**: 1.0
**Created**: 2026-01-14
**Status**: APPROVED - This document does not change per session

**IMPORTANT**: All AI agents MUST read this document AND `AI_coding_standards.md` at the start of every session.

---

## PROJECT VISION & GOALS

### Mission Statement
Build a **local-first, cost-effective HiCAD AI assistant** powered by Qwen3-7B models using the Qwen-Agent framework, with live access to HiCAD API operations via a custom MCP server.

### Primary Objectives
1. **Zero-Cost Runtime**: Local LLM inference via LM Studio (no API costs for end users)
2. **Natural Language CAD Control**: Users can issue commands like "Create an I-beam 300mm high" and HiCAD executes
3. **Intelligent Context**: RAG database provides HiCAD-specific knowledge (API docs, examples, best practices)
4. **Safe Automation**: Confirm destructive operations, support undo, prevent data corruption
5. **Extensible Architecture**: MCP tools can be easily added for new HiCAD capabilities

### Success Criteria (Final Evaluation)
- ✅ Qwen3-7B-Thinking running locally via LM Studio
- ✅ 15+ HiCAD MCP tools operational
- ✅ RAG database with 200+ API methods and examples
- ✅ End-to-end workflow: "Create I-beam" → HiCAD executes correctly
- ✅ <5 second response time for simple operations
- ✅ ≥85% test coverage maintained
- ✅ User satisfaction: "This is useful"

---

## SYSTEM ARCHITECTURE

### High-Level Architecture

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

### Key Architectural Decisions

1. **Qwen-Agent Framework**: Chosen for built-in MCP client and RAG system (eliminates custom integration)
2. **Local-First**: Primary deployment uses local Qwen3-7B via LM Studio (zero inference cost)
3. **MCP Protocol**: Standard interface between AI and HiCAD server (extensible, maintainable)
4. **pythonnet vs comtypes**: Will be determined in Phase 1 based on API architecture discovery

---

## TECHNOLOGY STACK

### Hardware Environment
- **GPU**: NVIDIA RTX 5070 TI (16GB VRAM)
- **CPU**: Intel i7-14700F
- **RAM**: 32GB
- **OS**: Windows (with HiCAD 2025 installed)

### Software Stack

#### Core Technologies
- **CAD Software**: HiCAD 2025 (ISD Group)
- **Local LLM**: Qwen3-7B-Thinking (via LM Studio - OpenAI-compatible API)
  - LM Studio endpoint: `http://localhost:1234/v1`
  - Alternative: Can also use Ollama, vLLM, or any OpenAI-compatible server
  - Fallback: Qwen3-4B-Instruct (faster, simpler queries)
- **AI Framework**: Qwen-Agent 0.1.0+ (`pip install "qwen-agent[gui,mcp,rag]"`)
- **MCP Server**: Python 3.10+, FastMCP or official Python MCP SDK
- **HiCAD Connection**: pythonnet (for .NET) or comtypes (for COM) - TBD in Phase 1

#### Python Dependencies
```python
# Core
qwen-agent[gui,mcp,rag]>=0.1.0
python-dotenv>=1.0.0

# HiCAD Integration (one of these)
pythonnet>=3.0.0  # If .NET API
comtypes>=1.2.0   # If COM API

# MCP Server
fastmcp>=0.1.0  # or mcp>=1.0.0

# Local LLM Server (NOT needed - LM Studio is standalone application)
# User runs LM Studio separately with Qwen3-7B-Thinking model loaded

# Testing & Quality
pytest>=7.4.0
pytest-cov>=4.1.0
pytest-asyncio>=0.21.0
black>=23.0.0
mypy>=1.5.0
ruff>=0.1.0
```

#### Development Tools
- **Version Control**: Git with Conventional Commits
- **Code Formatting**: Black (Python), Microsoft C# conventions
- **Type Checking**: mypy (Python strict mode)
- **Testing**: pytest with ≥85% coverage requirement
- **CI/CD**: GitHub Actions or local automation

---

## PROJECT STRUCTURE

### Directory Organization

```
CAD_MCP/
├── .git/                           # Version control
├── .github/workflows/ci.yml        # CI/CD pipeline
├── docs/                           # All documentation and research
│   ├── research/                   # API discovery, documentation
│   ├── architecture/               # Design docs, diagrams
│   ├── guides/                     # User guide, troubleshooting
│   └── task_completion_reports/    # Validation reports
├── hicad_mcp_server/               # MCP server implementation
│   ├── server.py                   # Main MCP server entry
│   ├── connection_manager.py       # HiCAD connection
│   ├── error_mapper.py             # Exception translation
│   ├── tools/                      # MCP tool implementations
│   ├── prototypes/                 # Phase 1 connection tests
│   └── schema_generator/           # C# reflection tools
├── qwen_agent_config/              # Qwen-Agent configuration
│   ├── mcp_servers.json            # MCP server config
│   ├── agent_config.py             # Agent initialization
│   ├── rag_config.json             # RAG settings
│   ├── rag_ingest.py               # Data ingestion
│   └── system_prompt_*.txt         # System prompts
├── rag_data/                       # RAG database content
│   ├── api_schemas/                # JSON schemas
│   ├── official_docs/              # HiCAD documentation
│   ├── code_examples/              # Curated examples
│   └── qwen_rag.db                 # Vector database
├── examples/                       # Reference implementations
│   ├── c_sharp/                    # C# examples
│   └── python/                     # Python examples
├── tests/                          # Test suite (≥85% coverage)
│   ├── unit/                       # Unit tests
│   ├── integration/                # Integration tests
│   └── workflows/                  # End-to-end workflow tests
├── logs/                           # Runtime logs
├── DELETED/                        # Archive for removed files
├── .env.template                   # Environment template
├── .env                            # Local config (gitignored)
├── requirements.txt                # Python dependencies
├── project_genesis.md              # This document
├── AI_coding_standards.md          # Coding & behavioral rules
├── SessionHandoff.md               # Session context transfer
├── research_plan_improved.md       # Full implementation plan
└── DELEGATION_STRATEGY.md          # AI task assignments
```

**Critical Rules** (See `AI_coding_standards.md` for details):
- ❌ **NO PYTHON FILES IN ROOT** - Organize in subdirectories
- ❌ **NEVER DELETE FILES** - Move to `DELETED/` folder

---

## REFERENCE PROJECTS & KNOWLEDGE SOURCES

### Primary References

#### GitHub Repositories
1. **[RickdeM/HicadCommunity](https://github.com/RickdeM/HicadCommunity)** ⭐⭐⭐⭐⭐
   - Purpose: HiCAD automation toolbox, API examples
   - Key classes: `HeliosConnection`, `SmartCatalog`, `WalkingPath`
   - Use for: Phase 1 API discovery, Phase 2 code examples
   - Version: HiCAD 2020 (claims API compatibility with newer versions)

2. **[Kast-HiCAD-API-Training](https://github.com/Kast-HiCAD-API-Training/Kast.Hicad.API.Training)**
   - Purpose: API training materials (to be evaluated in Task 1.1)
   - Use for: Phase 2 supplemental examples

#### Similar Projects (Competitive/Inspiration)
3. **[FreeCAD MCP](https://mcpmarket.com/server/freecad)**
   - MCP server for FreeCAD (open-source CAD)
   - Learn: MCP + CAD integration patterns

4. **[MecAgent](https://mecagent.com/)**
   - AI CAD Copilot for mechanical engineers
   - Competitive analysis: Feature set, UX patterns

5. **[Easy AutoCAD MCP Server](https://skywork.ai/skypage/en/autocad-cad-automation/)**
   - AutoCAD automation via MCP
   - Learn: Tool design, error handling

### Official Documentation
- HiCAD 2025 Documentation (to be researched in Task 1.2)
- HiCAD ESD Manual (Engineering Systems Development)
- hicad-help.com automation resources
- ISD Group developer portal

### Qwen-Agent Resources
- [Qwen-Agent GitHub](https://github.com/QwenLM/Qwen-Agent)
- Qwen-Agent Documentation (MCP integration, RAG setup)
- Qwen3 Model Documentation

---

## PROJECT ROLES & RESPONSIBILITIES

### User (Project Architect)
- **Executive decisions**: Architecture changes, external dependencies, scope
- **Task approval**: Approves tasks for execution by subordinate AIs
- **Final validation**: Reviews Sonnet's validation reports before proceeding
- **Testing**: Validates workflows in live HiCAD environment

### Sonnet 4.5 (Lead Orchestrator)
- **Task assignment**: Delegates work to appropriate AI models
- **Validation**: Reviews all `task_completion_report.md` files
- **Integration**: Ensures components work together correctly
- **Quality assurance**: Enforces coding standards, test coverage
- **SessionHandoff**: Maintains session continuity documentation

### Subordinate AIs

| Model | Best For | Primary Tasks |
|-------|----------|---------------|
| **GPT-5.2 Codex** | Deep logic, complex coding | API reflection, MCP server core, integrations |
| **Gemini 3 Pro** | Research, data structuring | Repo analysis, documentation search, RAG population |
| **GLM 4.7** | Cost-efficient implementation | CRUD tools, test generation, structured tasks |
| **Haiku 4.5** | Fast automation | Environment setup, optimization, simple scripts |

---

## COST & BUDGET

### Development Budget
- **Target**: $100-120 for 6-week development phase
- **Runtime**: $0 (local Qwen3-7B via LM Studio)

### Cost Optimization
1. Use GLM 4.7 for routine tasks (1/7 cost of frontier models)
2. Reserve GPT-5.2 Codex for complex logic only
3. Haiku for fast iterations and simple automation
4. Batch similar tasks to reduce context switching

---

## IMPLEMENTATION TIMELINE

### Overview
- **Total Duration**: 6 weeks (42 days)
- **Phases**: 6 (Phase 0-5)
- **Tasks**: 24 atomic tasks
- **Validation Points**: After each task + 5 phase checkpoints

### Milestone Summary
- **Week 1**: Foundation + API discovery start
- **Week 2**: API discovery complete + schema generation
- **Week 3**: Schema complete + MCP server start
- **Week 4**: MCP server complete
- **Week 5**: Integration complete
- **Week 6**: Testing, optimization, validation

*See `research_plan_improved.md` for detailed phase-by-phase breakdown*

---

## SUCCESS METRICS

### Technical Metrics (Objective)
- [ ] 100% uptime for HiCAD connection (1-hour stress test)
- [ ] ≥95% tool call success rate
- [ ] ≥80% RAG semantic search accuracy (top-3 results)
- [ ] ≥90% queries respond in <5 seconds
- [ ] ≥85% code coverage maintained
- [ ] $0/month runtime cost (local LLM via LM Studio)

### User Experience Metrics (Subjective)
- [ ] ≤30 minutes installation time
- [ ] ≥85% natural language command success rate
- [ ] <5% operations cause HiCAD crashes
- [ ] User feedback: "This is useful and saves time"

---

## RISK MITIGATION

### Critical Risks

1. **HiCAD API Access Fails** (Medium probability, Blocker impact)
   - Mitigation: Test both pythonnet AND comtypes in Phase 1
   - Contingency: C# wrapper executable called via subprocess

2. **Qwen3-7B Insufficient Performance** (Low probability, High impact)
   - Mitigation: Start with 7B, upgrade to 14B if needed (fits in 16GB VRAM)
   - Contingency: Hybrid approach (local for simple, cloud for complex)

3. **MCP Server Stability Issues** (Low probability, High impact)
   - Mitigation: Stress testing, memory profiling, health checks
   - Contingency: Docker containerization with resource limits

---

## APPENDIX: VERSION HISTORY

| Version | Date | Changes | Approved By |
|---------|------|---------|-------------|
| 1.0 | 2026-01-14 | Initial project genesis | User |

---

**END OF PROJECT GENESIS**

This document is the **immutable constitution** of the HiCAD AI Assistant project defining WHAT we're building. For HOW to code and behave, see `AI_coding_standards.md`. Changes to this document require explicit user approval and version increment.
