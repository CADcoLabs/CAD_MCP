# OTHER_AI_TASK: Task 1.1 - HiCAD API Discovery

**Task ID**: 1.1
**Phase**: 1 - API Discovery & Schema Generation
**Assigned To**: Gemini 3 Pro (recommended) or GPT-5.2 Codex
**Created**: 2026-01-14
**Status**: PENDING

---

## OBJECTIVE

Analyze HiCAD API documentation and reference repositories to produce a comprehensive API discovery report. This forms the foundation for all subsequent MCP tool development.

---

## CONTEXT

You are working on the HiCAD AI Assistant project - a local-first CAD automation system. Before building the MCP server, we need to understand:
1. How to connect to HiCAD programmatically (pythonnet vs comtypes)
2. What API methods are available
3. Which methods are most useful for AI-driven automation

**Read these files first**:
- `project_genesis.md` - Project vision and architecture
- `AI_coding_standards.md` - Coding and behavioral rules

---

## INPUT ASSETS

### Local Documentation
- `docs/docs_codex/HiCAD_API/` - Thousands of HTML files containing HiCAD API documentation
  - Focus on: Classes, methods, properties, enums
  - Look for: Connection patterns, common operations, error handling

### GitHub Repositories (Fetch and Analyze)

1. **RickdeM/HicadCommunity** (PRIMARY - Most Important)
   - URL: https://github.com/RickdeM/HicadCommunity
   - Focus on:
     - `HeliosConnection` class - How to connect to HiCAD
     - `SmartCatalog` - Part/component management
     - `WalkingPath` - Assembly traversal
     - Any Python or .NET interop patterns

2. **Kast-HiCAD-API-Training/Kast.Hicad.API.Training**
   - URL: https://github.com/Kast-HiCAD-API-Training/Kast.Hicad.API.Training
   - Focus on: Training examples, common patterns, beginner-friendly code

### Existing Prototype (Review for Patterns)
- `docs/docs_gemini/hicad_mcp_server/` - Contains 4 Python files from earlier prototype attempt
  - Review what was attempted
  - Note any useful patterns or mistakes to avoid

---

## DELIVERABLES

### 1. API Discovery Report
**File**: `docs/research/hicad_api_discovery.md`

Must include:

```markdown
# HiCAD API Discovery Report

## Executive Summary
[2-3 paragraphs: Key findings, recommended approach, critical blockers if any]

## Connection Architecture
### How HiCAD Exposes Its API
- [ ] Pure .NET Assembly (pythonnet compatible)
- [ ] COM/ActiveX Interface (comtypes compatible)
- [ ] Both available
- [ ] Other (describe)

### Recommended Python Binding
**Recommendation**: [pythonnet | comtypes | hybrid]
**Rationale**: [Why this choice]
**Code Example**: [Minimal connection snippet]

## API Namespace Structure
[Describe the namespace hierarchy: ISD.CAD.*, etc.]

## Core Classes for MCP Tools
| Class | Purpose | Key Methods | MCP Tool Potential |
|-------|---------|-------------|-------------------|
| ... | ... | ... | High/Medium/Low |

## Priority Methods for Phase 2
[List 15-20 methods most useful for AI automation, grouped by category]

### Document Operations
- Method1: description
- Method2: description

### Geometry Creation
- ...

### Query/Selection
- ...

### Export/Import
- ...

## Error Handling Patterns
[How does the API report errors? Exceptions? Return codes?]

## Threading & Connection Management
[Is the API thread-safe? Singleton pattern needed? Connection pooling?]

## Gaps & Risks
[What's missing? What might block us?]

## Appendix: Raw Findings
[Detailed notes, code snippets, links]
```

### 2. Completion Report
**File**: `docs/task_completion_reports/task_1.1_completion_report.md`

```markdown
# Task 1.1 Completion Report

**Task**: HiCAD API Discovery
**Completed By**: [Model Name]
**Date**: [Date]
**Duration**: [Time spent]

## Objectives Met
- [ ] Analyzed local HTML documentation
- [ ] Reviewed RickdeM/HicadCommunity repo
- [ ] Reviewed Kast API Training repo
- [ ] Determined pythonnet vs comtypes recommendation
- [ ] Identified 15+ priority API methods
- [ ] Documented connection patterns

## Key Findings
[3-5 bullet points of most important discoveries]

## Blockers Encountered
[Any issues that need user attention]

## Recommended Next Steps
[What should happen in Task 1.2]

## Files Created/Modified
- docs/research/hicad_api_discovery.md (NEW)
- docs/task_completion_reports/task_1.1_completion_report.md (NEW)
```

---

## CONSTRAINTS

1. **DO NOT** write any Python code yet - this is research only
2. **DO NOT** modify existing code files
3. **DO** create markdown reports only
4. **DO** cite sources (file paths, GitHub URLs, line numbers)
5. **DO** flag uncertainties rather than guessing

---

## SUCCESS CRITERIA

- [ ] Discovery report is comprehensive (covers all sections above)
- [ ] pythonnet vs comtypes recommendation is justified with evidence
- [ ] At least 15 API methods identified for MCP tools
- [ ] Connection pattern is documented with code example
- [ ] No fabricated information - all claims traceable to sources

---

## ESTIMATED EFFORT

- Documentation analysis: ~60% of effort
- GitHub repo analysis: ~30% of effort
- Report writing: ~10% of effort

---

## QUESTIONS FOR USER (If Blocked)

If you cannot proceed, document your blockers in the completion report and ask:
1. Is HiCAD 2025 installed and accessible on this machine?
2. Are there additional API docs not in the docs/ folder?
3. Should I prioritize certain operations (e.g., steel detailing vs general CAD)?

---

**END OF TASK SPECIFICATION**
