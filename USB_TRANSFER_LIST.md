# USB Transfer List - Files to Bring to Work

**Purpose**: Files excluded from Git that you'll need after pulling updates at work
**Total Size**: ~534 MB

---

## Quick Start

**At Home (USB is D:)**:
```cmd
copy_to_usb.bat
rem This copies ~534 MB to D:\CAD_MCP_DATA
```

**At Work (USB is E:)**:
```cmd
git pull
E:\CAD_MCP_DATA\restore_at_work.bat
pytest tests/integration/test_rag_retrieval.py -v
```

---

## Critical Files (Required for RAG to Work)

### 1. FAISS Index & Metadata (~62 MB) ⭐ REQUIRED
**Why**: Takes 10-15 minutes to rebuild, contains all embeddings

```
rag_data/qwen_rag.index          (~48 MB)
rag_data/qwen_rag.meta           (~14 MB)
```

**Alternative**: If you don't copy these, run at work:
```bash
python qwen_agent_config/rag_ingest.py  # Takes 10-15 minutes
```

---

## Optional Files (Can Regenerate But Time-Consuming)

### 2. Scraped Help Pages (94 MB) - OPTIONAL
**Why**: Takes 5-6 hours to re-scrape 2,359 pages

```
rag_data/official_docs/help_scraped/      (entire directory, 2,359 files)
rag_data/scraping_checkpoint.json         (resume point)
```

**Alternative**: Re-scrape at work (requires cookies.txt):
```bash
python qwen_agent_config/scrape_with_resume.py --cookies cookies.txt --max-pages 2500 --resume
# Time: 5-6 hours
```

### 3. NotebookLM Exports (378 MB) - RECOMMENDED
**Why**: Manually imported training data, cannot regenerate

```
rag_data/official_docs/NotebookLM_Export/    (entire directory, 86 files)
```

**Note**: If you skip this, you'll lose training PDF and YouTube transcript data in RAG.

---

## Authentication & Config Files

### 4. Browser Cookies - REQUIRED IF SCRAPING
**Why**: Needed to access help.isdgroup.com for scraping

```
cookies.txt                               (~2 KB)
```

**Note**: Only needed if you plan to re-scrape help pages at work.

---

## Backup Files (Optional)

### 5. FAISS Backups - OPTIONAL
**Why**: Safety net if index gets corrupted

```
rag_data/qwen_rag.index.backup           (~45 MB)
rag_data/qwen_rag.meta.backup            (~12 MB)
```

---

## Summary by Scenario

### Scenario A: Minimal Transfer (~62 MB)
**Just want it working immediately**
```
✅ rag_data/qwen_rag.index
✅ rag_data/qwen_rag.meta
```
Result: RAG works but missing scraped help pages and NotebookLM data

### Scenario B: Recommended (~534 MB)
**Full functionality, all data sources**
```
✅ rag_data/qwen_rag.index
✅ rag_data/qwen_rag.meta
✅ rag_data/official_docs/help_scraped/ (entire directory)
✅ rag_data/official_docs/NotebookLM_Export/ (entire directory)
✅ rag_data/scraping_checkpoint.json
✅ cookies.txt (if you plan to scrape more)
```
Result: Full RAG functionality with all data sources

### Scenario C: Rebuild Everything (~378 MB)
**Copy only source data, rebuild FAISS at work**
```
✅ rag_data/official_docs/help_scraped/ (entire directory)
✅ rag_data/official_docs/NotebookLM_Export/ (entire directory)
✅ cookies.txt
```
Then rebuild at work:
```bash
python qwen_agent_config/rag_ingest.py  # 10-15 minutes
```

---

## USB Drive Commands

**Important**: USB drive letters differ by location:
- **At Home**: D:
- **At Work**: E:

### Copy Files to USB at Home (D: drive)

**Full transfer (Scenario B - Recommended)**:
```cmd
rem Create directory structure on USB
mkdir D:\CAD_MCP_DATA\rag_data\official_docs

rem Copy FAISS indices
copy rag_data\qwen_rag.index D:\CAD_MCP_DATA\rag_data\
copy rag_data\qwen_rag.meta D:\CAD_MCP_DATA\rag_data\

rem Copy scraped help pages
xcopy /E /I rag_data\official_docs\help_scraped D:\CAD_MCP_DATA\rag_data\official_docs\help_scraped

rem Copy NotebookLM exports
xcopy /E /I rag_data\official_docs\NotebookLM_Export D:\CAD_MCP_DATA\rag_data\official_docs\NotebookLM_Export

rem Copy checkpoint and cookies
copy rag_data\scraping_checkpoint.json D:\CAD_MCP_DATA\rag_data\
copy cookies.txt D:\CAD_MCP_DATA\
```

**OR use the automated script**:
```cmd
copy_to_usb.bat
rem (defaults to D: drive at home)
```

**Minimal transfer (Scenario A)**:
```cmd
mkdir D:\CAD_MCP_DATA\rag_data
copy rag_data\qwen_rag.index D:\CAD_MCP_DATA\rag_data\
copy rag_data\qwen_rag.meta D:\CAD_MCP_DATA\rag_data\
```

**OR use the automated minimal script**:
```cmd
copy_to_usb_minimal.bat
rem (defaults to D: drive at home)
```

### Restore Files at Work (E: drive)

After pulling from GitHub:
```cmd
rem Copy from USB to project (USB is E: at work)
xcopy /E /I E:\CAD_MCP_DATA\rag_data rag_data
copy E:\CAD_MCP_DATA\cookies.txt .
```

**OR use the automated restore script on USB**:
```cmd
E:\CAD_MCP_DATA\restore_at_work.bat
```

---

## At Work: Post-Pull Checklist

After `git pull` and copying USB files:

1. **Verify files exist**:
```bash
ls -lh rag_data/qwen_rag.index       # Should show ~48 MB
ls -lh rag_data/qwen_rag.meta        # Should show ~14 MB
ls rag_data/official_docs/help_scraped/ | wc -l  # Should show 2359
```

2. **Test RAG**:
```bash
pytest tests/integration/test_rag_retrieval.py -v
# Expected: 13/13 tests passing
```

3. **Quick query test**:
```python
from qwen_agent_config.rag_ingest import HiCADRAG
rag = HiCADRAG("qwen_agent_config/rag_config.json")
rag.load()
results = rag.query("Create a beam", top_k=3)
print(f"Found {len(results)} results")  # Should show 3
```

4. **If RAG index missing**:
```bash
python qwen_agent_config/rag_ingest.py
# Takes: 10-15 minutes
# Result: Rebuilds qwen_rag.index and qwen_rag.meta
```

---

## USB Drive Size Requirements

| Scenario | Size Needed | Files |
|----------|-------------|-------|
| Minimal (A) | 62 MB | FAISS index only |
| Source Only (C) | 472 MB | Scraped + NotebookLM |
| **Recommended (B)** | **534 MB** | Everything |
| With Backups | ~591 MB | Everything + backups |

**Recommendation**: Use Scenario B (534 MB) - Full transfer
- Any USB drive 1 GB or larger will work
- Ensures immediate functionality at work
- No waiting for rebuilds or re-scraping

---

## Troubleshooting at Work

### "RAG index not found"
- Check if you copied `qwen_rag.index` and `qwen_rag.meta`
- If missing, run: `python qwen_agent_config/rag_ingest.py`

### "No chunks to index"
- Check if source data exists:
  - `rag_data/official_docs/help_scraped/`
  - `rag_data/official_docs/NotebookLM_Export/`
- If missing, copy from USB

### Tests failing
- Run: `pytest tests/integration/test_rag_retrieval.py -v`
- Check which tests fail to identify missing files

---

## Quick Reference Card

**USB → Work Transfer Steps**:
1. Copy files to USB drive (use Scenario B commands above)
2. At work: `git pull`
3. At work: Copy files from USB to project
4. At work: Run `pytest tests/integration/test_rag_retrieval.py -v`
5. If tests pass → ✅ Ready for Task 2.5

**Time Savings**:
- With USB: Ready in ~5 minutes (copy time)
- Without USB: 6+ hours (re-scrape + rebuild)

---

**Last Updated**: 2026-01-18
**Branch**: 002d2
