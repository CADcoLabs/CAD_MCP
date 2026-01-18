# Task 2.4 RAG Setup - Prompts for Haiku 4.5 (DROID-CLI)

**Context:** You are helping build a RAG database for HiCAD AI Assistant. The user has vision difficulties, so you must execute commands carefully and validate each step before proceeding.

---

## 🎯 PROMPT 1: Extract HiCAD Help TOC (JavaScript Navigation)

**Objective:** Extract the complete Table of Contents from HiCAD help site (which uses JavaScript navigation) and categorize pages by priority.

**Challenge:** The help page at https://help.isdgroup.com/help/1033/2025/hicad/hicad.html uses `javascript:void(0)` links, so we need to interact with the page to extract actual content URLs.

### Your Task:

1. **Read the TOC extractor script:**
   ```
   Read the file: C:\Users\cadco\source\repos\CAD_MCP\qwen_agent_config\extract_help_toc.py
   ```

2. **Update it to handle JavaScript navigation:**

   The current script expects direct href links, but this help site uses JavaScript. You need to:

   a) Instead of extracting href attributes, extract the TOC structure by:
      - Finding all clickable TOC items (likely `<a>` tags with onclick or `javascript:void(0)`)
      - For each TOC item, extract the text/title
      - Click the item and wait for content to load
      - Extract the actual URL from the browser address bar or content frame
      - Record: title, URL, and categorize it (COM, API, FUNC, etc.)

   b) Handle iframes if present:
      - Check if content loads in an iframe
      - If so, get the iframe's src URL after clicking TOC items

   c) Use Playwright's `page.click()` and `page.wait_for_load_state()` to handle dynamic loading

3. **Key modifications needed in `extract_help_toc.py`:**

   ```python
   # Instead of:
   link = item.find('a', recursive=False)
   url = link.get('href')  # This won't work with javascript:void(0)

   # Do this:
   async def extract_url_by_clicking(page, toc_item):
       """Click TOC item and extract resulting URL"""
       try:
           # Get selector for this TOC item
           selector = f"text={toc_item.get_text(strip=True)}"

           # Click and wait for navigation/content load
           await page.click(selector)
           await page.wait_for_load_state('networkidle', timeout=5000)

           # Check if content loaded in iframe
           frames = page.frames
           if len(frames) > 1:
               content_frame = frames[1]  # Usually second frame is content
               url = content_frame.url
           else:
               url = page.url

           return url
       except:
           return None
   ```

4. **Run the updated script:**
   ```bash
   cd C:\Users\cadco\source\repos\CAD_MCP
   python qwen_agent_config/extract_help_toc.py --base-url "https://help.isdgroup.com/help/1033/2025/hicad/hicad.html"
   ```

5. **Validate output:**
   ```bash
   # Check if files were created
   ls docs/hicad_help_toc_analysis.md
   ls docs/hicad_help_toc.json

   # Show summary
   head -50 docs/hicad_help_toc_analysis.md
   ```

6. **Expected output:**
   - `docs/hicad_help_toc_analysis.md` should contain:
     - Statistics (total pages, categories)
     - Priority sections (COM_FUNC, API_Geometry, etc.)
     - Full TOC tree
   - `docs/hicad_help_toc.json` should contain:
     - Array of URLs categorized by priority (priority_5_urls, priority_4_urls, etc.)

7. **Report back:**
   - Total pages found
   - Number of COM_FUNC pages
   - Number of API_Geometry pages
   - Top 10 priority 5 pages (titles only)

**If script fails:**
- Check if Playwright is installed: `python -m playwright install chromium`
- Try with `--no-headless` to see what's happening: `python qwen_agent_config/extract_help_toc.py --no-headless`
- Share the error message

---

## 🎯 PROMPT 2: Deduplicate NotebookLM Sources

**Objective:** Remove 192 duplicate navigation pages from NotebookLM exports.

### Your Task:

1. **Run deduplication script:**
   ```bash
   cd C:\Users\cadco\source\repos\CAD_MCP
   python qwen_agent_config/dedup_sources.py
   ```

2. **Validate output:**
   ```bash
   # Check report
   cat rag_data/dedup_report.txt

   # Verify files were moved
   ls DELETED/duplicates/ | wc -l

   # Count remaining sources
   ls rag_data/official_docs/NotebookLM_Export/Sources/*.html | wc -l
   ```

3. **Report back:**
   - How many files were deleted?
   - How many files remain?
   - Any errors?

**Expected:**
- ~210 files deleted
- ~80 unique files remain

---

## 🎯 PROMPT 3: Scrape Priority Help Pages

**Objective:** Scrape high-value COM/API documentation pages identified in PROMPT 1.

**Prerequisites:** PROMPT 1 must be complete (hicad_help_toc.json must exist)

### Your Task:

1. **Check if TOC JSON exists:**
   ```bash
   ls docs/hicad_help_toc.json
   ```

2. **Review priority 5 pages:**
   ```bash
   # Show first 10 priority 5 URLs
   python -c "import json; data=json.load(open('docs/hicad_help_toc.json')); print('\n'.join(data.get('priority_5_urls', [])[:10]))"
   ```

3. **Scrape priority 5 pages (CRITICAL COM/API docs):**
   ```bash
   python qwen_agent_config/scrape_help_pages.py \
     --url-list docs/hicad_help_toc.json \
     --priority 5 \
     --rate-limit 1.5
   ```

4. **Validate scraped pages:**
   ```bash
   # Count scraped files
   ls rag_data/official_docs/help_scraped/*.html | wc -l

   # Check first scraped file
   ls rag_data/official_docs/help_scraped/ | head -1

   # Verify it's not just navigation (check file size)
   ls -lh rag_data/official_docs/help_scraped/ | head -5
   ```

5. **Report back:**
   - How many pages scraped?
   - Average file size (should be >2KB for real content)
   - Any errors?

**Expected:**
- 40-60 pages scraped
- Each file 2KB-50KB (not 738 bytes like duplicates)

**If you have time, optionally scrape priority 4 too:**
```bash
python qwen_agent_config/scrape_help_pages.py \
  --url-list docs/hicad_help_toc.json \
  --priority 4 \
  --rate-limit 1.5
```

---

## 🎯 PROMPT 4: Update RAG Configuration

**Objective:** Add scraped help pages to RAG configuration.

### Your Task:

1. **Read current RAG config:**
   ```bash
   cat qwen_agent_config/rag_config.json
   ```

2. **Check if web_scraped_help source already exists:**
   - If it exists, skip this prompt
   - If not, continue

3. **Add scraped help source to config:**

   Edit `qwen_agent_config/rag_config.json` and add this entry to the `content_sources` array:

   ```json
   {
     "type": "web_scraped_help",
     "path": "rag_data/official_docs/help_scraped/*.html",
     "processor": "html_processor",
     "notes": "Priority COM/API pages from help.isdgroup.com"
   }
   ```

4. **Validate JSON syntax:**
   ```bash
   python -c "import json; json.load(open('qwen_agent_config/rag_config.json')); print('✅ Valid JSON')"
   ```

5. **Report back:**
   - Configuration updated successfully?
   - Total number of content sources now?

---

## 🎯 PROMPT 5: Build FAISS Index

**Objective:** Generate embeddings and build FAISS index from all sources.

**Prerequisites:** PROMPT 2, 3, 4 must be complete

### Your Task:

1. **Verify all sources are ready:**
   ```bash
   # Check API schemas
   ls rag_data/api_schemas/*.json | wc -l  # Should be ~17

   # Check deduplicated NotebookLM
   ls rag_data/official_docs/NotebookLM_Export/Sources/*.html | wc -l  # Should be ~80

   # Check scraped help pages
   ls rag_data/official_docs/help_scraped/*.html | wc -l  # Should be 40-150

   # Check code examples
   ls rag_data/HicadCommunity/*.cs | wc -l  # Should be ~10
   ```

2. **Run RAG ingestion:**
   ```bash
   cd C:\Users\cadco\source\repos\CAD_MCP
   python qwen_agent_config/rag_ingest.py
   ```

3. **Monitor progress:**
   - Watch for "Processing source: ..." messages
   - Each source should show file count
   - "Total chunks generated: ..." should be >1000
   - "Generating embeddings..." will take 5-10 minutes

4. **Validate output:**
   ```bash
   # Check if index was created
   ls -lh rag_data/qwen_rag.index
   ls -lh rag_data/qwen_rag.meta

   # Index should be 5-50MB depending on chunks
   ```

5. **Check ingestion log:**
   ```bash
   tail -50 rag_ingestion.log
   ```

6. **Report back:**
   - Total chunks generated?
   - Index file size?
   - Any errors?

**Expected:**
- Total chunks: 2,000-4,000
- Index size: 10-50MB
- No errors

**If it fails:**
- Check error in `rag_ingestion.log`
- Verify sentence-transformers is installed: `pip list | grep sentence`
- If memory error, reduce batch size in script

---

## 🎯 PROMPT 6: Test RAG Retrieval

**Objective:** Validate RAG is working and returning relevant results.

**Prerequisites:** PROMPT 5 must be complete

### Your Task:

1. **Run integration tests:**
   ```bash
   cd C:\Users\cadco\source\repos\CAD_MCP
   pytest tests/integration/test_rag_retrieval.py -v -s
   ```

2. **Review test output:**
   - All tests should PASS (some may SKIP if index doesn't exist, but it should now)
   - Look for query results in output
   - Check if scraped help pages appear in top results

3. **Manual test queries:**
   ```bash
   python -c "
   from qwen_agent_config.rag_ingest import HiCADRAG
   rag = HiCADRAG('qwen_agent_config/rag_config.json')
   rag.load()

   queries = [
       'How do I create a beam in HiCAD?',
       'What is the ActiveDocument COM object?',
       'How do I select elements in HiCAD?'
   ]

   for q in queries:
       print(f'\n🔍 {q}')
       results = rag.query(q, top_k=3)
       for i, r in enumerate(results, 1):
           meta = r['metadata']
           print(f'  [{i}] Score: {r[\"score\"]:.4f}')
           print(f'      Type: {meta.get(\"type\", \"unknown\")}')
           print(f'      Source: {meta.get(\"source\", \"unknown\")[:60]}')
   "
   ```

4. **Validate results:**
   - COM object query should return web_page or api_schema sources
   - Beam creation should return training_pdf or api_schema
   - Scores should be >0.5 (higher = better)

5. **Report back:**
   - Test results (pass/fail counts)?
   - Sample query results (top 3 for one query)?
   - Are scraped help pages showing up in results?

**Expected:**
- 6-8 tests PASS
- 0-2 tests SKIP
- Query results have diverse source types (web_page, training_pdf, api_schema)

---

## 🎯 PROMPT 7: Generate Summary Report

**Objective:** Create a summary of what was accomplished.

### Your Task:

Create a summary report with:

1. **TOC Analysis:**
   - Total pages discovered
   - Categories breakdown (COM_FUNC: X pages, API_Geometry: Y pages, etc.)

2. **Scraping Results:**
   - Pages scraped by priority
   - File sizes range

3. **Deduplication:**
   - Files deleted
   - Files kept

4. **RAG Index:**
   - Total chunks
   - Index size
   - Source breakdown

5. **Test Results:**
   - Tests passed
   - Sample query with results

6. **Files Created:**
   - List all new files in rag_data/ and docs/

Save this report to: `docs/task_2.4_execution_summary.md`

---

## ⚠️ ERROR HANDLING

### If any step fails:

1. **Copy the full error message**
2. **Check the relevant log file:**
   - TOC extraction: Terminal output
   - Scraping: Terminal output
   - RAG ingestion: `rag_ingestion.log`
   - Tests: Terminal output

3. **Try these common fixes:**
   - Playwright not installed: `python -m playwright install chromium`
   - Missing dependencies: `pip install sentence-transformers faiss-cpu beautifulsoup4 markdownify playwright`
   - Permission error: Check if running in correct directory

4. **Report the error with context:**
   - Which prompt/step failed?
   - Full error message
   - What was the last successful output?

---

## 📋 CHECKLIST FOR HAIKU

Before starting:
- [ ] Verify Python environment is activated (`.venv-worker`)
- [ ] Check current directory: `pwd` (should be CAD_MCP root)
- [ ] Verify dependencies: `pip list | grep -E "playwright|sentence-transformers|faiss"`

After each prompt:
- [ ] Validate output files exist
- [ ] Check file sizes are reasonable
- [ ] Look for error messages
- [ ] Report results before proceeding

---

## 🎯 EXECUTION ORDER

**Run prompts in order:**
1. PROMPT 1 (TOC extraction) - CRITICAL FIRST STEP
2. PROMPT 2 (Deduplication) - Can run parallel to PROMPT 1
3. PROMPT 3 (Scraping) - Requires PROMPT 1 complete
4. PROMPT 4 (Update config) - Quick, can run after PROMPT 3
5. PROMPT 5 (Build index) - Requires PROMPT 2, 3, 4 complete
6. PROMPT 6 (Test) - Requires PROMPT 5 complete
7. PROMPT 7 (Report) - Final summary

**Estimated total time:** 30-45 minutes

---

## 🚀 QUICK START FOR HAIKU

### Option A: Fully Automated (RECOMMENDED)

**Run the master automation script:**

```bash
cd C:\Users\cadco\source\repos\CAD_MCP
python qwen_agent_config/run_rag_setup.py --full
```

This runs all 6 steps automatically with validation at each stage:
1. Extract TOC
2. Deduplicate NotebookLM sources
3. Scrape priority 5 help pages
4. Update RAG config
5. Build FAISS index
6. Run tests

**Time:** 20-30 minutes (mostly waiting for embeddings)

**If it fails at any step:**
- Read the error message
- The script validates each step before proceeding
- You can resume manually from the failed step using prompts below

### Option B: Manual Step-by-Step

Execute PROMPTS 1-7 in order, validating each step before proceeding.
Use this if the automated script fails or you want more control.

### Option C: Partial Automation

```bash
# Just extract TOC (5 min)
python qwen_agent_config/run_rag_setup.py --toc-only

# Just scrape priority 5 (2 min)
python qwen_agent_config/run_rag_setup.py --scrape-only --priority 5

# Just scrape priority 4 (5 min)
python qwen_agent_config/run_rag_setup.py --scrape-only --priority 4
```

Good luck! Report back with results. 🎯



























● Perfect! Fixed. Here's your complete Task 2.4 RAG setup package:

  ---
  ✅ Everything is Ready for Haiku!

  You're right about that help site being a goldmine - it has all the COM objects, FUNC objects, API methods, and interface documentation you need!

  📦 What I Built (Updated - No root .py files!)

  Core Scripts (all in qwen_agent_config/):

  1. extract_help_toc.py (423 lines) - Extracts TOC from JavaScript/iframe-based help site
  2. scrape_help_pages.py (370 lines) - Scrapes pages with priority targeting
  3. dedup_sources.py (262 lines) - Removes 192 duplicate NotebookLM files
  4. run_rag_setup.py (365 lines) - Master automation script ⭐ NEW!

  Documentation:

  5. HAIKU_TASK.txt - Simple copy-paste task for Haiku
  6. PROMPTS_FOR_HAIKU.md - 7 detailed prompts with validation
  7. RAG_STRATEGY.md - Strategic overview
  8. docs/rag_pipeline_guide.md - Complete technical guide

  ---
  🎯 Simple Instructions for Haiku (Copy-Paste This)

  Open DROID-CLI and paste:

  Read the file: C:\Users\cadco\source\repos\CAD_MCP\HAIKU_TASK.txt
  Then execute the instructions in that file.

  That's it! The HAIKU_TASK.txt file contains everything Haiku needs to:
  1. Run the automated pipeline
  2. Validate each step
  3. Report results
  4. Handle errors

  ---
  🚀 What Haiku Will Do (20-30 minutes)

  The automation script (qwen_agent_config/run_rag_setup.py --full) will:

  1. Extract TOC (5 min) → Discover all help pages, categorize by priority
  2. Deduplicate (2 min) → Remove 192 useless nav pages
  3. Scrape Priority 5 (2-5 min) → Get critical COM/API docs
  4. Update Config (instant) → Add scraped pages to RAG
  5. Build Index (10-15 min) → Generate embeddings, create FAISS
  6. Test (2 min) → Validate retrieval quality

  Output files:
  - docs/hicad_help_toc_analysis.md - Shows all available COM/API pages
  - docs/hicad_help_toc.json - URLs categorized by priority
  - rag_data/qwen_rag.index - FAISS search index (10-50MB)
  - rag_data/qwen_rag.meta - Chunk metadata

  ---
  🔍 What You'll Discover in the TOC

  The help site likely has (Haiku will report exact counts):
  - COM FUNC Objects: ActiveDocument, Process, Selection, PartByReferencedPart, Variant, etc.
  - API Methods: CreateBeam, TraverseAssembly, geometry creation, etc.
  - HiCAD Elements: Edge, Face, Solid classes
  - Geometrical Data: Points, vectors, transformations
  - Actions: Commands and operations
  - Design Automation: Scripting, macros, COM interfaces

  This is exactly what you need for the RAG database!

  ---
  ⚡ If You Want to Run It Yourself (Optional)

  If you can see well enough or want to monitor:

  cd C:\Users\cadco\source\repos\CAD_MCP
  python qwen_agent_config/run_rag_setup.py --full

  Or just the TOC to see what's there:
  python qwen_agent_config/run_rag_setup.py --toc-only
  cat docs/hicad_help_toc_analysis.md

  ---
  📊 Expected Results

  After Haiku completes:
  - TOC: 200-400 pages discovered
  - Priority 5: 40-60 critical COM/API pages
  - Scraped: 40-60 pages (2-10KB each, not 738 bytes!)
  - Index: 2,000-4,000 chunks, 10-50MB
  - Sources: API schemas + NotebookLM + scraped help + code examples
  - Tests: Mostly PASS

  ---
  🎉 Why This is Better Than NotebookLM

  NotebookLM captured:
  - ❌ Navigation templates (738 bytes)
  - ❌ JavaScript links that don't work
  - ❌ 192 identical duplicates

  Our scraper gets:
  - ✅ Actual content (2-50KB per page)
  - ✅ Proper URLs from iframe navigation
  - ✅ Categorized by type (COM, API, FUNC)
  - ✅ Prioritized (scrape critical pages first)

  ---
  Ready to unleash Haiku! Give it the HAIKU_TASK.txt and it will handle everything. Report back tomorrow with the TOC analysis - I'm excited to see what API goldmine we find! 🏆




















































