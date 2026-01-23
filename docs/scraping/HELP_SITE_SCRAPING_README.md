# HiCAD Help Site Scraping - User Action Required

## Problem

The HiCAD help site at `https://help.isdgroup.com/help/1033/2025/hicad/` blocks all automated scraping attempts with 403 Forbidden errors. However, you can access it manually in your browser, which means we can extract the data with your help.

## Why This Matters

Official HiCAD documentation is critical for the RAG system's credibility and completeness. Currently, the RAG index contains:
- ✅ 21,246 chunks from API schemas (70.6%)
- ✅ 8,727 chunks from NotebookLM docs (29.0%)
- ❌ Only 1 chunk from help site (placeholder data)

**Target**: Add 40-60 official help pages (200-500 new chunks focusing on COM functions, API methods, and geometry operations).

## Solution Overview

We have two approaches:

### **Option A: Quick & Simple** (Recommended for 10-20 pages)
Manually save individual pages from your browser.

### **Option B: Semi-Automated** (Recommended for 40+ pages)
Use browser cookies to enable Python script scraping.

---

## Option A: Manual Page Saving (Quick Start)

### Step 1: Extract Table of Contents

1. **Open the help site**: https://help.isdgroup.com/help/1033/2025/hicad/

2. **Open Developer Tools**:
   - Press `F12`
   - Or right-click → "Inspect"

3. **Go to Console tab**

4. **Run the extractor script**:
   - Open file: `CAD_MCP/qwen_agent_config/extract_toc_manual.js`
   - Copy the entire contents
   - Paste into the Console
   - Press Enter

5. **Copy the JSON output**:
   - The script will print a large JSON object
   - Scroll to find the line that says `=== COPY THE JSON BELOW ===`
   - Copy everything from the first `{` to the last `}`
   - Save it to: `CAD_MCP/docs/hicad_help_toc.json`

### Step 2: Identify Priority Pages

The script will show you categories and priorities. Focus on:

**Priority 5 (Critical)** - COM_FUNC, COM interfaces, Beam/Column creation
**Priority 4 (High)** - API reference, Geometry operations

The script output shows you which URLs are in these categories.

### Step 3: Manually Save Pages

For each priority URL:

1. Open the URL in your browser
2. Right-click → "Save Page As..."
3. Choose "Webpage, Complete" or "HTML Only"
4. Save to: `CAD_MCP/rag_data/official_docs/help_scraped/`
5. Use descriptive filenames like: `com_func_createbeam.html`, `api_geometry_profile.html`

**Target**: At least 40 pages from Priority 4-5 categories.

### Step 4: Rebuild RAG Index

After saving pages, run:

```cmd
cd C:\Users\cadco\source\repos\CAD_MCP
.venv-worker\Scripts\python.exe qwen_agent_config\rag_ingest.py
```

---

## Option B: Cookie-Based Semi-Automated (Faster for Many Pages)

### Step 1: Extract TOC (Same as Option A Step 1)

Follow Option A, Step 1 to get the TOC JSON.

### Step 2: Export Browser Cookies

**Method 1: Using Browser Extension**

1. Install extension: "Get cookies.txt LOCALLY" or "cookies.txt"
2. Visit: https://help.isdgroup.com/help/1033/2025/hicad/
3. Click the extension icon
4. Export cookies
5. Save as: `CAD_MCP/cookies.txt`

**Method 2: Manual Console Method**

1. Open help site in browser
2. Press F12 → Console tab
3. Type: `document.cookie`
4. Copy the output
5. You'll paste this when running the script interactively

### Step 3: Run Automated Scraper

**With cookies.txt file**:
```cmd
cd C:\Users\cadco\source\repos\CAD_MCP
.venv-worker\Scripts\python.exe qwen_agent_config\scrape_with_cookies.py --cookies cookies.txt --max-pages 60
```

**Or interactively**:
```cmd
.venv-worker\Scripts\python.exe qwen_agent_config\scrape_with_cookies.py --interactive --max-pages 60
```
(You'll be prompted to paste the cookie string)

**Test first** (recommended):
```cmd
.venv-worker\Scripts\python.exe qwen_agent_config\scrape_with_cookies.py --cookies cookies.txt --test-only
```

### Step 4: Rebuild RAG Index

After scraping completes:

```cmd
.venv-worker\Scripts\python.exe qwen_agent_config\rag_ingest.py
```

---

## Verification

After rebuilding the index, check:

```cmd
.venv-worker\Scripts\python.exe -c "
import pickle
from pathlib import Path

meta = pickle.load(open('rag_data/qwen_rag.meta', 'rb'))
help_chunks = sum(1 for m in meta if 'help_scraped' in m.get('source', ''))
print(f'Help site chunks in RAG: {help_chunks}')
print(f'Target: >= 200 chunks from official help')
"
```

---

## Expected Results

- **Before**: 30,098 chunks (99.6% NotebookLM + API schemas, 0.4% placeholder)
- **After**: 30,300-30,500 chunks (with 200-500 new official help chunks)

This will provide the RAG system with authoritative COM function and API documentation directly from the official source.

---

## Questions?

If you encounter issues:
1. Check browser console for JavaScript errors
2. Verify cookies are recent (< 24 hours old)
3. Try different browser (Chrome, Firefox, Edge)
4. Ask for help - we can troubleshoot together

---

**Ready to proceed?** Start with Option A Step 1 (TOC extraction) - it only takes 2 minutes!
