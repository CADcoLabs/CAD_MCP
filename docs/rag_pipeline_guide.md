# HiCAD RAG Pipeline Guide

**Task 2.4 - RAG Configuration & Knowledge Base Setup**

This guide covers the complete RAG (Retrieval-Augmented Generation) pipeline for the HiCAD AI Assistant, including data preparation, deduplication, ingestion, and retrieval.

---

## Table of Contents

1. [Overview](#overview)
2. [Quick Start](#quick-start)
3. [Data Sources](#data-sources)
4. [Step-by-Step Pipeline](#step-by-step-pipeline)
5. [Web Scraping Help Pages](#web-scraping-help-pages)
6. [Testing & Validation](#testing--validation)
7. [Troubleshooting](#troubleshooting)

---

## Overview

The RAG pipeline enables the HiCAD AI Assistant to:
- Search HiCAD API documentation (17 JSON schemas)
- Reference training materials (PDFs, YouTube transcripts)
- Find code examples (C# and Python)
- Access official help pages (web-scraped)

**Architecture:**
```
Raw Sources → Deduplication → HTML Cleaning → Chunking → Embeddings → FAISS Index → Agent RAG
```

**Key Components:**
- `qwen_agent_config/dedup_sources.py` - Remove duplicate files
- `qwen_agent_config/rag_ingest.py` - Main ingestion pipeline
- `qwen_agent_config/scrape_help_pages.py` - Web scraper for help pages
- `qwen_agent_config/processors/` - Content processors (HTML, JSON, code)
- `qwen_agent_config/rag_config.json` - Pipeline configuration

---

## Quick Start

### Prerequisites

```bash
# Install dependencies
pip install sentence-transformers faiss-cpu beautifulsoup4 markdownify playwright

# Install Playwright browser (for web scraping)
python -m playwright install chromium
```

### Run Full Pipeline

```bash
# 1. Deduplicate NotebookLM sources (CRITICAL STEP)
python qwen_agent_config/dedup_sources.py

# 2. (Optional) Scrape official help pages
python qwen_agent_config/scrape_help_pages.py --max-pages 200

# 3. Build FAISS index
python qwen_agent_config/rag_ingest.py

# 4. Test retrieval
pytest tests/integration/test_rag_retrieval.py -v
```

---

## Data Sources

### Current Sources

| Source Type | Location | Count | Processor | Priority |
|-------------|----------|-------|-----------|----------|
| API Schemas | `rag_data/api_schemas/*.json` | 17 | `schema_processor` | ⭐⭐⭐⭐⭐ |
| Training PDFs | `rag_data/official_docs/NotebookLM_Export/Sources/*.html` | ~80 | `html_processor` | ⭐⭐⭐⭐⭐ |
| YouTube Transcripts | `rag_data/official_docs/NotebookLM_Export/Sources/*.html` | ~60 | `html_processor` | ⭐⭐⭐⭐ |
| Code Examples | `rag_data/HicadCommunity/*.cs` | ~10 | `example_processor` | ⭐⭐⭐⭐ |
| Web-Scraped Help | `rag_data/official_docs/help_scraped/*.html` | 0-500 | `html_processor` | ⭐⭐⭐⭐⭐ |

### Known Issues

**❌ NotebookLM Help Pages (192 duplicates)**
- NotebookLM captured navigation templates instead of actual help content
- **Solution**: Run deduplication script to remove useless duplicates
- **Better solution**: Use web scraper to fetch real content

---

## Step-by-Step Pipeline

### Step 1: Deduplication (CRITICAL)

**Problem:** NotebookLM created 192 identical copies of navigation pages.

```bash
# Dry run (preview what will be deleted)
python qwen_agent_config/dedup_sources.py --dry-run

# Actual deduplication
python qwen_agent_config/dedup_sources.py

# Output:
# ✅ Kept: ~80 unique files
# ❌ Deleted: ~210 duplicate files
# ⚠️  Removed: ~190 low-value files (navigation pages)
```

**What it does:**
1. Calculates SHA256 hash of each HTML file
2. Keeps first occurrence, moves duplicates to `DELETED/duplicates/`
3. Filters out low-value content (navigation, empty pages)
4. Generates `rag_data/dedup_report.txt`

**Output:**
```
DELETED/duplicates/
├── https_help.isdgroup.com_help_1033_2025_hicad(1).html
├── https_help.isdgroup.com_help_1033_2025_hicad(2).html
├── ... (191 more duplicates)
```

### Step 2: Build FAISS Index

```bash
python qwen_agent_config/rag_ingest.py
```

**What it does:**
1. Loads all sources defined in `rag_config.json`
2. Processes HTML → Clean text (using `html_processor.py`)
3. Processes JSON schemas → Readable chunks
4. Generates embeddings using `all-MiniLM-L6-v2` (local model)
5. Builds FAISS index for fast similarity search
6. Saves:
   - `rag_data/qwen_rag.index` (FAISS index)
   - `rag_data/qwen_rag.meta` (Metadata pickle)

**Configuration (`rag_config.json`):**
```json
{
  "vector_database": {
    "type": "faiss",
    "embedding_model": "qwen-embedding",
    "dimension": 1024,
    "index_type": "flat"
  },
  "chunking": {
    "strategy": "semantic",
    "chunk_size": 512,
    "chunk_overlap": 128,
    "min_chunk_size": 100
  },
  "content_sources": [
    {
      "type": "notebooklm_exports",
      "path": "rag_data/official_docs/NotebookLM_Export/Sources/*.html",
      "processor": "html_processor"
    }
  ]
}
```

**Expected Output:**
```
Processing source: json_schema (rag_data/api_schemas/*.json)
Found 17 files.
Ingesting json_schema: 100%|██████████| 17/17

Processing source: notebooklm_exports (rag_data/official_docs/NotebookLM_Export/Sources/*.html)
Found 80 files.
Ingesting notebooklm_exports: 100%|██████████| 80/80

Total chunks generated: 2847
Generating embeddings...
Embeddings: 100%|██████████| 2847/2847
Adding to FAISS index...
✅ Saved index to rag_data/qwen_rag.index and metadata to rag_data/qwen_rag.meta
```

### Step 3: Verify Agent Integration

```python
# Test agent can access RAG
from qwen_agent_config.agent_config import create_agent, get_agent_info

agent = create_agent(use_rag=True)
info = get_agent_info(agent)

print(f"RAG Enabled: {info['rag_enabled']}")
print(f"RAG Index: {info['rag_index_path']}")
```

---

## Web Scraping Help Pages

NotebookLM failed to capture the actual help content. Use the web scraper to fix this:

### Basic Usage

```bash
# Scrape 200 pages from HiCAD help site
python qwen_agent_config/scrape_help_pages.py --max-pages 200

# Output directory:
# rag_data/official_docs/help_scraped/
```

### Advanced Options

```bash
# Custom URL and output
python qwen_agent_config/scrape_help_pages.py \
  --base-url "https://help.isdgroup.com/help/1033/2025/hicad/" \
  --output-dir "rag_data/help_2025" \
  --max-pages 500 \
  --rate-limit 2.0  # 2 seconds between requests

# Dry run (discover URLs only)
python qwen_agent_config/scrape_help_pages.py --dry-run --max-pages 50

# Run with visible browser (for debugging)
python qwen_agent_config/scrape_help_pages.py --no-headless
```

### What It Does

1. Loads page using Playwright (handles JavaScript)
2. Extracts main content (skips navigation)
3. Saves HTML + JSON metadata
4. Follows internal links (stays within help site)
5. Respects rate limiting (default: 1 second between requests)

**Output:**
```
rag_data/official_docs/help_scraped/
├── hicad_basics.html
├── hicad_basics.json
├── beam_creation_api.html
├── beam_creation_api.json
├── ...
```

### After Scraping

1. Update `rag_config.json` to include scraped pages:
   ```json
   {
     "type": "web_scraped_help",
     "path": "rag_data/official_docs/help_scraped/*.html",
     "processor": "html_processor"
   }
   ```

2. Rebuild FAISS index:
   ```bash
   python qwen_agent_config/rag_ingest.py
   ```

---

## Testing & Validation

### Run Integration Tests

```bash
# Full test suite
pytest tests/integration/test_rag_retrieval.py -v

# Specific test
pytest tests/integration/test_rag_retrieval.py::TestRAGPipeline::test_rag_query_beam_creation -v

# With detailed output
pytest tests/integration/test_rag_retrieval.py -v -s
```

### Manual Query Testing

```python
from qwen_agent_config.rag_ingest import HiCADRAG

# Load RAG database
rag = HiCADRAG("qwen_agent_config/rag_config.json")
rag.load()

# Test queries
queries = [
    "How do I create a beam in HiCAD?",
    "What are the available geometry creation methods?",
    "How do I traverse an assembly structure?",
    "What is the ICN in HiCAD?"
]

for query in queries:
    print(f"\n🔍 Query: {query}")
    results = rag.query(query, top_k=3)

    for i, result in enumerate(results, 1):
        print(f"  [{i}] Score: {result['score']:.4f}")
        print(f"      Type: {result['metadata']['type']}")
        print(f"      Source: {result['metadata']['source']}")
```

### Quality Metrics

**Target metrics (Task 2.4):**
- ✅ ≥80% RAG semantic search accuracy (top-3 results relevant)
- ✅ ≥500 unique document chunks
- ✅ ≥3 different source types (API schemas, PDFs, code examples)
- ✅ Query latency <1 second

---

## Troubleshooting

### Issue: No chunks generated

**Symptom:**
```
Total chunks generated: 0
⚠️  No chunks to index!
```

**Solutions:**
1. Check if deduplication removed all files:
   ```bash
   ls rag_data/official_docs/NotebookLM_Export/Sources/*.html | wc -l
   ```
2. Verify `rag_config.json` paths are correct
3. Check processor errors in `rag_ingestion.log`

### Issue: FAISS index not found

**Symptom:**
```
⚠️  RAG index not found. Run: python qwen_agent_config/rag_ingest.py
```

**Solution:**
```bash
python qwen_agent_config/rag_ingest.py
```

### Issue: Playwright not installed

**Symptom:**
```
⚠️  Playwright not installed. Install with: pip install playwright
```

**Solution:**
```bash
pip install playwright
python -m playwright install chromium
```

### Issue: Poor retrieval quality

**Symptoms:**
- Irrelevant results for queries
- Top results don't match query intent

**Solutions:**
1. **Check chunk quality:**
   ```python
   rag.load()
   print(rag.metadata[0]['text_content'][:500])  # Sample chunk
   ```

2. **Adjust chunking parameters in `rag_config.json`:**
   ```json
   "chunking": {
     "chunk_size": 256,  # Smaller chunks (default: 512)
     "chunk_overlap": 64  # More overlap (default: 128)
   }
   ```

3. **Try different embedding model:**
   Edit `rag_ingest.py` line 36:
   ```python
   self.embedding_model_name = "BAAI/bge-large-en-v1.5"  # Better quality
   ```

4. **Rebuild index after changes:**
   ```bash
   python qwen_agent_config/rag_ingest.py
   ```

### Issue: Web scraper getting blocked

**Symptom:**
```
Error scraping https://...: Timeout 30000ms exceeded
```

**Solutions:**
1. Increase rate limiting:
   ```bash
   python qwen_agent_config/scrape_help_pages.py --rate-limit 3.0
   ```

2. Run in visible browser mode to debug:
   ```bash
   python qwen_agent_config/scrape_help_pages.py --no-headless --max-pages 10
   ```

3. Use smaller batch:
   ```bash
   # Scrape in batches of 50
   python qwen_agent_config/scrape_help_pages.py --max-pages 50
   ```

---

## File Structure Reference

```
CAD_MCP/
├── qwen_agent_config/
│   ├── rag_config.json                    # Pipeline configuration
│   ├── rag_ingest.py                      # Main ingestion script
│   ├── dedup_sources.py                   # Deduplication utility
│   ├── scrape_help_pages.py               # Web scraper
│   ├── agent_config.py                    # Agent RAG integration
│   └── processors/
│       ├── html_processor.py              # HTML cleaning (enhanced for NotebookLM)
│       ├── schema_processor.py            # JSON schema processing
│       └── example_processor.py           # Code example processing
├── rag_data/
│   ├── api_schemas/                       # 17 JSON API schemas
│   ├── official_docs/
│   │   ├── NotebookLM_Export/Sources/     # Deduplicated HTML sources
│   │   └── help_scraped/                  # Web-scraped help pages
│   ├── HicadCommunity/                    # C# code examples
│   ├── qwen_rag.index                     # FAISS index (generated)
│   ├── qwen_rag.meta                      # Chunk metadata (generated)
│   └── dedup_report.txt                   # Deduplication report (generated)
├── tests/integration/
│   └── test_rag_retrieval.py              # RAG integration tests
├── DELETED/duplicates/                    # Archived duplicate files
└── docs/
    └── rag_pipeline_guide.md              # This document
```

---

## Next Steps (Phase 3)

After completing Task 2.4:
- ✅ Task 2.5: Live Integration Testing (validate with running HiCAD)
- ✅ Task 3.1: GUI Development (chat interface)
- ✅ Task 3.2: Optimization (query latency, context window)

---

**Document Version:** 1.0
**Last Updated:** 2026-01-17
**Task:** 2.4 - RAG Configuration
