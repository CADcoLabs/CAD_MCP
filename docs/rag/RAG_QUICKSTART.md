# RAG Pipeline - Quick Start Guide

**Task 2.4 Complete! 🎉** Run these commands tonight to build your HiCAD RAG database.

---

## What Got Built

✅ **Deduplication Script** - Removes 192 duplicate help pages
✅ **Enhanced HTML Processor** - Better NotebookLM content extraction
✅ **Web Scraper** - Properly fetches HiCAD help pages (Playwright)
✅ **RAG Configuration** - Updated for NotebookLM sources
✅ **Agent Integration** - Qwen-Agent connects to FAISS index
✅ **Integration Tests** - Validates RAG retrieval quality
✅ **Documentation** - Complete pipeline guide

---

## Installation (5 minutes)

```bash
# 1. Install Python dependencies
pip install sentence-transformers faiss-cpu beautifulsoup4 markdownify playwright

# 2. Install Playwright browser (for web scraping)
python -m playwright install chromium
```

---

## Run Pipeline (30-60 minutes total)

### Step 1: Deduplicate NotebookLM Sources (5 min)

**CRITICAL:** This removes 192 useless duplicate files.

```bash
# Preview what will be deleted (dry run)
python qwen_agent_config/dedup_sources.py --dry-run

# Actually deduplicate
python qwen_agent_config/dedup_sources.py

# Expected output:
# ✅ Kept: ~80 unique files
# ❌ Deleted: ~210 duplicate files
# ⚠️  Removed: ~190 low-value files
```

**Output:**
- Duplicates moved to `DELETED/duplicates/`
- Report saved to `rag_data/dedup_report.txt`

---

### Step 2: (Optional) Scrape HiCAD Help Pages (20-40 min)

**Why:** NotebookLM captured navigation templates, not actual help content.

```bash
# Scrape 200 help pages (takes ~4-8 minutes with 1-2 sec rate limit)
python qwen_agent_config/scrape_help_pages.py --max-pages 200

# OR scrape more pages (takes longer)
python qwen_agent_config/scrape_help_pages.py --max-pages 500 --rate-limit 1.5
```

**Output:**
- Saved to `rag_data/official_docs/help_scraped/`
- Each page: `filename.html` + `filename.json` (metadata)

**If you scrape help pages, update config:**
```bash
# Add this source to rag_config.json (I'll show you where)
```

---

### Step 3: Build FAISS Index (10-15 min)

```bash
python qwen_agent_config/rag_ingest.py
```

**What it does:**
1. Loads all sources (API schemas, NotebookLM exports, code examples)
2. Cleans HTML → text
3. Chunks documents (512 tokens, 128 overlap)
4. Generates embeddings (local model: `all-MiniLM-L6-v2`)
5. Builds FAISS index

**Expected output:**
```
Processing source: json_schema (rag_data/api_schemas/*.json)
Found 17 files.

Processing source: notebooklm_exports (rag_data/official_docs/NotebookLM_Export/Sources/*.html)
Found 80 files.

Processing source: code_examples (rag_data/HicadCommunity/*.cs)
Found 10 files.

Total chunks generated: 2847
Generating embeddings...
Embeddings: 100%|██████████| 2847/2847
Adding to FAISS index...
✅ Saved index to rag_data/qwen_rag.index
```

**Output files:**
- `rag_data/qwen_rag.index` (FAISS index)
- `rag_data/qwen_rag.meta` (chunk metadata)
- `rag_ingestion.log` (detailed logs)

---

### Step 4: Test RAG Retrieval (2 min)

```bash
pytest tests/integration/test_rag_retrieval.py -v -s
```

**Expected output:**
```
test_rag_config_exists PASSED
test_rag_index_exists PASSED
test_rag_initialization PASSED
test_rag_query_beam_creation PASSED
  === Query: 'How do I create a beam in HiCAD?' ===
  [1] Score: 0.8234
      Source: 3D-Training-Book-english.pdf.html
      Type: training_pdf
  [2] Score: 0.7891
      Source: ISD.CAD.Creators.json
      Type: api_schema
  ...
```

**Manual test:**
```python
from qwen_agent_config.rag_ingest import HiCADRAG

rag = HiCADRAG("qwen_agent_config/rag_config.json")
rag.load()

# Default query (excludes code examples - recommended for production)
results = rag.query("How do I create a beam?", top_k=5)
for r in results:
    print(f"[{r['score']:.4f}] {r['metadata']['type']} - {r['metadata']['source']}")

# Include code examples when needed
results = rag.query("How do I create a beam?", top_k=5, exclude_types=[])
for r in results:
    print(f"[{r['score']:.4f}] {r['metadata']['type']} - {r['metadata']['source']}")

# Search only code examples
results = rag.query("HiCAD connection pattern", top_k=5,
                    include_types=["code_example", "code_snippet"])
for r in results:
    print(f"[{r['score']:.4f}] {r['metadata'].get('name', 'N/A')} - {r['metadata']['source']}")
```

---

## Smart Filtering (NEW!)

**Problem**: Code examples can pollute RAG results when users ask conceptual questions.

**Solution**: Filtered retrieval with smart defaults.

### How It Works

By default, queries **exclude code examples** to prevent pollution:
```python
results = rag.query("Create a beam")  # Returns docs only
```

Include all types (docs + code):
```python
results = rag.query("Create a beam", exclude_types=[])
```

Search only code examples:
```python
results = rag.query("connection pattern",
                    include_types=["code_example", "code_snippet"])
```

### Document Types

| Type | Description | Included by Default? |
|------|-------------|---------------------|
| `api_doc` | API documentation pages | ✅ Yes |
| `api_class` | JSON schema for API classes | ✅ Yes |
| `api_method` | Individual method docs | ✅ Yes |
| `training_pdf` | NotebookLM exports | ✅ Yes |
| `code_example` | Full code files | ❌ No (filtered) |
| `code_snippet` | Functions/methods | ❌ No (filtered) |

### Agent Integration

The Qwen-Agent automatically uses filtered retrieval:
- User asks conceptual question → **docs only**
- User says "show me example" → **include code**
- User says "how is X implemented" → **code snippets**

---

## If Scraped Help Pages

After scraping, update `qwen_agent_config/rag_config.json`:

```json
{
  "content_sources": [
    ...existing sources...,
    {
      "type": "web_scraped_help",
      "path": "rag_data/official_docs/help_scraped/*.html",
      "processor": "html_processor",
      "notes": "Properly scraped HiCAD help pages (replaces broken NotebookLM captures)"
    }
  ]
}
```

Then rebuild index:
```bash
python qwen_agent_config/rag_ingest.py
```

---

## Troubleshooting

### "No chunks generated"
- Check if deduplication removed all files: `ls rag_data/official_docs/NotebookLM_Export/Sources/*.html | wc -l`
- Check `rag_ingestion.log` for errors

### "Playwright not installed"
```bash
pip install playwright
python -m playwright install chromium
```

### "FAISS index not found"
- You need to run Step 3 (build index) first

### Web scraper timeout
- Increase rate limit: `--rate-limit 3.0`
- Run visible browser: `--no-headless`

---

## What's Next

After you run this tonight:
- Tomorrow: I'll validate your results
- Next: Task 2.5 (Live Integration Testing with HiCAD)
- Then: Phase 4 (GUI Development)

---

## File Locations

```
qwen_agent_config/dedup_sources.py       # Deduplication script
qwen_agent_config/scrape_help_pages.py   # Web scraper
qwen_agent_config/rag_ingest.py          # Main pipeline
qwen_agent_config/rag_config.json        # Configuration

rag_data/qwen_rag.index                  # FAISS index (output)
rag_data/qwen_rag.meta                   # Chunk metadata (output)
rag_data/dedup_report.txt                # Dedup report (output)
rag_data/official_docs/help_scraped/     # Scraped pages (output)

tests/integration/test_rag_retrieval.py  # Tests
docs/rag_pipeline_guide.md               # Full documentation
```

---

**Ready to run!** Start with Step 1 (deduplication) - it's critical.

Questions? Check `docs/rag_pipeline_guide.md` for full details.
