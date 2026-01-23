# Task 2.4: RAG Configuration - Delegation Document for GLM-4.6

**AI Model**: GLM-4.6 (via OpenCode)
**Task ID**: Task 2.4 - RAG Configuration
**Estimated Time**: 30-45 minutes (mostly automated, waiting for embeddings)
**Complexity**: Medium (execution + validation)
**Environment**: .venv-worker (already activated in OpenCode)

---

## MISSION

Execute the RAG (Retrieval-Augmented Generation) database setup pipeline for the HiCAD AI Assistant. This will build a FAISS search index from HiCAD documentation, API schemas, and code examples.

---

## YOUR TASK IS SIMPLE

**Read and execute this file:**

```
C:\Users\cadco\source\repos\CAD_MCP\HAIKU_TASK.txt
```

That file contains complete instructions for running the automated RAG setup pipeline.

---

## EXECUTION STEPS

### Step 1: Read the Task File

Read `HAIKU_TASK.txt` which contains:
- Context about what you're building
- The automated command to run
- Validation checklist
- Error handling instructions
- Expected results

### Step 2: Verify Environment

Before running the pipeline, verify dependencies:

```bash
cd C:\Users\cadco\source\repos\CAD_MCP
pip list | grep -E "playwright|sentence-transformers|faiss|beautifulsoup4"
```

**If missing**, install them:

```bash
pip install sentence-transformers faiss-cpu beautifulsoup4 playwright markdownify
python -m playwright install chromium
```

### Step 3: Run the Automated Pipeline

Execute the master automation script:

```bash
cd C:\Users\cadco\source\repos\CAD_MCP
python qwen_agent_config/run_rag_setup.py --full
```

**This will take 20-30 minutes and will:**
1. Extract HiCAD help site TOC (5 min)
2. Deduplicate NotebookLM sources (2 min)
3. Scrape priority 5 COM/API pages (2-5 min)
4. Update RAG configuration (instant)
5. Build FAISS index with embeddings (10-15 min)
6. Run integration tests (2 min)

**Watch for colored output:**
- 🔵 Blue arrows = step in progress
- ✅ Green checkmarks = success
- ⚠️ Yellow warnings = non-critical issues
- ❌ Red X = failure (report this!)

### Step 4: Validate Results

After completion, verify these files exist:

```bash
# TOC files
ls docs/hicad_help_toc_analysis.md
ls docs/hicad_help_toc.json

# Deduplication report
ls rag_data/dedup_report.txt

# Scraped help pages
ls rag_data/official_docs/help_scraped/*.html | wc -l

# FAISS index (most important!)
ls -lh rag_data/qwen_rag.index
ls -lh rag_data/qwen_rag.meta
```

**Expected outputs:**
- TOC analysis: 200-400 pages discovered
- Priority 5 pages: 40-60 scraped
- FAISS index: 10-50 MB
- Total chunks: 2,000-5,000

### Step 5: Run Integration Tests

```bash
cd C:\Users\cadco\source\repos\CAD_MCP
pytest tests/integration/test_rag_retrieval.py -v -s
```

**Expected:** 7-10 tests PASS, 0-2 SKIP

### Step 6: Create Completion Report

Create a task completion report at:

```
docs/task_completion_reports/task_2.4_completion_report.md
```

**Use this template structure:**

```markdown
# Task 2.4 Completion Report - RAG Configuration

**Task ID**: Task 2.4
**AI Model**: GLM-4.6 (OpenCode)
**Date**: 2026-01-17
**Status**: ✅ COMPLETE

## Executive Summary

[Brief summary of what was accomplished]

## Deliverables

1. ✅ TOC Extraction
   - Total pages found: [X]
   - COM_FUNC pages: [X]
   - API pages: [X]
   - Files: docs/hicad_help_toc.json, docs/hicad_help_toc_analysis.md

2. ✅ Deduplication
   - Files deleted: [X]
   - Files kept: [X]
   - Report: rag_data/dedup_report.txt

3. ✅ Help Page Scraping
   - Pages scraped: [X]
   - Directory: rag_data/official_docs/help_scraped/
   - Average file size: [X KB]

4. ✅ FAISS Index Build
   - Total chunks: [X]
   - Index size: [X MB]
   - Files: rag_data/qwen_rag.index, rag_data/qwen_rag.meta

5. ✅ Integration Tests
   - Tests passed: [X/10]
   - Tests skipped: [X]
   - All critical tests passing

## Technical Details

### Data Sources Indexed
- API Schemas: 18 files
- NotebookLM Sources: ~80 files (after deduplication)
- Scraped Help Pages: [X] files
- C# Code Examples: 15 files

### RAG Configuration
- Chunking: Semantic, 512 tokens, 128 overlap
- Embedding Model: all-MiniLM-L6-v2 (384 dimensions)
- Index Type: FAISS Flat L2
- Top-K: 5 results
- Similarity Threshold: 0.7

### Sample Query Results

**Query:** "How do I create a beam in HiCAD?"
1. [Score: X.XX] Type: [api_schema/web_page/training_pdf] - [Source]
2. [Score: X.XX] Type: [...] - [...]
3. [Score: X.XX] Type: [...] - [...]

## Issues Encountered

[List any errors, warnings, or problems and how they were resolved]

## Validation Evidence

[Include output snippets from key steps: TOC summary, test results, etc.]

## Handoff Notes

- RAG system ready for Task 2.5 (Live Integration Testing)
- All source files committed to git
- Index can be rebuilt with: `python qwen_agent_config/rag_ingest.py`
```

---

## ERROR HANDLING

### If the automated script fails:

**Option A: Resume Manually**

See `PROMPTS_FOR_HAIKU.md` for 7 detailed step-by-step prompts:
- PROMPT 1: Extract TOC
- PROMPT 2: Deduplicate
- PROMPT 3: Scrape help pages
- PROMPT 4: Update config
- PROMPT 5: Build index
- PROMPT 6: Test
- PROMPT 7: Report

You can execute these prompts individually to complete the task.

**Option B: Partial Automation**

```bash
# Just extract TOC to see what's available
python qwen_agent_config/run_rag_setup.py --toc-only

# Just scrape priority 5 pages
python qwen_agent_config/run_rag_setup.py --scrape-only --priority 5

# Then manually run remaining steps from PROMPTS_FOR_HAIKU.md
```

### Common Errors:

**"Playwright not installed"**
```bash
python -m playwright install chromium
```

**"ModuleNotFoundError: No module named 'numpy'"**
```bash
pip install numpy sentence-transformers faiss-cpu
```

**"TOC extraction failed"**
- The help site may have changed structure
- Check terminal output for specific error
- Try with --no-headless flag to see browser: `python qwen_agent_config/extract_help_toc.py --no-headless`

**"Scraping failed"**
- TOC extraction may have failed first (check if docs/hicad_help_toc.json exists)
- Network issue - try with slower rate-limit: `--rate-limit 2.0`

**"Index building failed"**
- Check rag_ingestion.log for details
- Common: memory error on large datasets (reduce batch size if needed)
- Common: missing source files (verify sources exist before building)

---

## SUCCESS CRITERIA

**Task is complete when:**

✅ All 6 automation steps complete successfully
✅ FAISS index file exists and is >5 MB
✅ Integration tests pass (≥7/10 tests)
✅ TOC found ≥200 help pages
✅ ≥40 priority pages scraped
✅ Completion report created with validation evidence

---

## IMPORTANT NOTES

1. **Be patient**: Embedding generation takes 10-15 minutes - this is normal
2. **Watch for errors**: The script validates each step - if one fails, it stops
3. **Report everything**: The user has vision difficulties, so be descriptive in your reports
4. **Validate outputs**: Don't just run commands - check that files were created and look reasonable

---

## REFERENCE FILES

- `HAIKU_TASK.txt` - Main task instructions (simple version)
- `PROMPTS_FOR_HAIKU.md` - Detailed 7-step breakdown with validation
- `docs/RAG_STRATEGY.md` - Strategic overview of approach
- `qwen_agent_config/rag_config.json` - RAG configuration
- `qwen_agent_config/run_rag_setup.py` - Master automation script

---

## COMMIT MESSAGE TEMPLATE

After task completion:

```
Complete Task 2.4 - RAG Configuration

- Extract HiCAD help site TOC (X pages discovered)
- Deduplicate NotebookLM sources (X→X files)
- Scrape priority COM/API help pages (X pages)
- Build FAISS index with X chunks
- Integration tests pass (X/10)

RAG database ready for agent tool selection.

Co-Authored-By: GLM-4.6 <opencode@anomaly.co>
```

---

**BEGIN TASK NOW**

Read `HAIKU_TASK.txt` and execute the instructions.

Report back with:
1. Confirmation that automated script started
2. Progress updates at each step
3. Final validation results
4. Path to completion report

Good luck! 🚀
