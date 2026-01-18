# RAG Data Directory

This directory contains data sources and generated indices for the HiCAD RAG (Retrieval-Augmented Generation) system.

---

## Directory Structure

```
rag_data/
├── api_schemas/              # JSON schemas (tracked in Git)
│   └── *.json               # 18 API class schemas
├── HicadCommunity/          # C# code examples (tracked in Git)
│   └── *.cs                 # 11 example files
├── official_docs/           # Large data (NOT in Git)
│   ├── help_scraped/        # 2,359 scraped HTML pages (~10 MB)
│   └── NotebookLM_Export/   # Training materials (~2 MB)
├── qwen_rag.index           # FAISS vector index (~50 MB, generated)
├── qwen_rag.meta            # Chunk metadata (~50 MB, generated)
├── scraping_checkpoint.json # Scraping progress (generated)
└── dedup_report.txt         # Deduplication report (generated)
```

---

## What's Tracked in Git

✅ **Small source files** (tracked):
- `api_schemas/*.json` - API class definitions (18 files, <1 MB)
- `HicadCommunity/*.cs` - Code examples (11 files, <500 KB)

❌ **Large/generated files** (excluded):
- `official_docs/` - Scraped help pages and exports (~12 MB)
- `qwen_rag.index` - FAISS vector index (~50 MB)
- `qwen_rag.meta` - Chunk metadata (~50 MB)
- `*.json` (except api_schemas) - Checkpoints and reports

**Total excluded**: ~112 MB

---

## How to Rebuild Missing Data

If you've just cloned this repository, you're missing the large data files. Here's how to get them:

### Option 1: Copy from Existing Installation (Fastest)

```bash
# If you have access to another machine with the data
scp -r user@host:CAD_MCP/rag_data/official_docs/ rag_data/
scp user@host:CAD_MCP/rag_data/qwen_rag.* rag_data/
```

### Option 2: Regenerate from Scratch (20-30 minutes)

```bash
# 1. Extract TOC from help.isdgroup.com
#    Use browser console script: docs/extract_toc_manual_v2.js
#    Saves to: docs/hicad_help_toc.json

# 2. Scrape help pages (requires cookies.txt with valid session)
python qwen_agent_config/scrape_with_resume.py \
  --cookies cookies.txt \
  --max-pages 2500 \
  --resume

# 3. Build FAISS index
python qwen_agent_config/rag_ingest.py

# 4. Validate
pytest tests/integration/test_rag_retrieval.py -v
```

### Option 3: Use Pre-packaged Archive (If Available)

```bash
# Extract data archive (if provided separately)
tar -xzf cad_mcp_rag_data.tar.gz -C rag_data/
```

---

## Quick Start (After Data is Available)

```python
from qwen_agent_config.rag_ingest import HiCADRAG

# Load RAG database
rag = HiCADRAG("qwen_agent_config/rag_config.json")
rag.load()

# Query (default: excludes code examples)
results = rag.query("How do I create a beam?", top_k=5)
for r in results:
    print(f"{r['score']:.4f} - {r['metadata']['type']}")
```

---

## Data Sources

| Source | Files | Size | Description |
|--------|-------|------|-------------|
| API Schemas | 18 | <1 MB | JSON schemas for HiCAD API classes |
| Code Examples | 11 | <500 KB | C# examples from HicadCommunity |
| Scraped Help | 2,359 | ~10 MB | Official help pages from help.isdgroup.com |
| NotebookLM | 86 | ~2 MB | Training materials (PDFs, YouTube, help) |
| FAISS Index | 1 | ~50 MB | Vector embeddings (32,457 chunks) |
| Metadata | 1 | ~50 MB | Chunk text and metadata |

**Total size**: ~112 MB (excluding tracked files)

---

## Troubleshooting

### "qwen_rag.index not found"
Run: `python qwen_agent_config/rag_ingest.py`

### "No chunks to index"
You're missing source files. See "How to Rebuild Missing Data" above.

### "Playwright not installed"
```bash
pip install playwright
python -m playwright install chromium
```

### "403 Forbidden" when scraping
- Scraping requires valid cookies from help.isdgroup.com
- Export cookies using browser extension (e.g., "Get cookies.txt")
- Place in `cookies.txt` in project root

---

## References

- **Setup Guide**: `docs/RAG_QUICKSTART.md`
- **Pipeline Details**: `docs/rag_pipeline_guide.md`
- **Recovery Guide**: `docs/REPOSITORY_OPTIMIZATION.md`
- **Filtered Retrieval**: `docs/FILTERED_RETRIEVAL_SUMMARY.md`

---

**Note**: This directory is optimized for development. Large files are excluded from Git to keep the repository lean. All data can be regenerated or copied from existing installations.
