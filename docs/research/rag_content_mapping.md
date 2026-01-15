# RAG Content Mapping

## Content Inventory
This document lists the content sources ingested into the HiCAD RAG database.

**Date Generated**: 2026-01-15
**Total Chunks**: ~30,105

### Tier 1: API Schemas (JSON)
- **Source**: `rag_data/api_schemas/*.json`
- **Count**: 18 Files
- **Content**:
  - Class Definitions (Summary, Inheritance)
  - Method Signatures (Parameters, Return Types)
  - Properties
- **Key Assemblies**:
  - `ISD.CAD.Creators` (Geometry creation)
  - `ISD.CAD.Data` (Data management)
  - `ISD.CAD.IO` (Import/Export)

### Tier 2: Official Documentation (HTML)
- **Source**: `docs/docs_codex/HiCAD_API/**/*.htm`
- **Count**: ~8,731 Files
- **Content**:
  - Detailed API documentation
  - Usage remarks
  - Legacy examples
- **Status**: Ingested. Text extracted from HTML.

### Tier 3: Code Examples
- **C# Examples**:
  - **Source**: `docs/docs_gemini/HicadCommunity/**/*.cs`
  - **Count**: 15 Files
  - **Content**: Real-world usage from RickdeM's library.
- **Python Examples**:
  - **Source**: `hicad_mcp_server/prototypes/*.py`
  - **Count**: 6 Files
  - **Content**: Connection patterns, basic operations.

### Tier 4: Knowledge Templates
- **Source**: `rag_data/knowledge_templates/*.md`
- **Count**: 10 Files
- **Content**: Curated "How-To" guides for common tasks.
  - Create Beam
  - Export STEP
  - Query Parts
  - ...

## Coverage Analysis
- **Strengths**: High coverage of API classes and methods. Good basic examples.
- **Gaps**:
  - Complex workflow examples are limited.
  - Some HTML docs might have parsing artifacts ("Unknown" metadata).
  - Advanced specific topics (e.g., specific sheet metal folding parameters) might need more targeted examples.

## Source File Mapping
| Source Path | Type | Processor |
|-------------|------|-----------|
| `rag_data/api_schemas/*.json` | Structured API | `schema_processor` |
| `docs/docs_codex/HiCAD_API/**/*.htm` | HTML Docs | `html_processor` |
| `docs/docs_gemini/HicadCommunity/**/*.cs` | C# Code | `example_processor` |
| `hicad_mcp_server/prototypes/*.py` | Python Code | `example_processor` |
