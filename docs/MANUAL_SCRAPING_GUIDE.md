# Manual Help Site Scraping Guide

The HiCAD help site blocks automated scraping. This guide shows how to extract the data manually.

## Step 1: Extract Table of Contents

1. **Open the help site in your browser:**
   - URL: https://help.isdgroup.com/help/1033/2025/hicad/

2. **Open Developer Tools:**
   - Press `F12` or right-click and select "Inspect"

3. **Go to Console tab**

4. **Run the extraction script:**
   - Open: `qwen_agent_config/extract_toc_manual.js`
   - Copy the entire contents
   - Paste into the Console and press Enter

5. **Copy the JSON output:**
   - The script will display a JSON structure
   - Copy everything between the first `{` and last `}`
   - Save to: `docs/hicad_help_toc.json`

## Step 2: Download Priority Pages

After extracting the TOC, we need to download the high-priority pages.

### Option A: Browser Extension (Recommended)

Use a browser extension like "Save All Resources" or "SingleFile" to download pages:

1. Open the TOC JSON file
2. Copy URLs from `priority_5_urls` array (highest priority)
3. Use extension to save each page with its full URL path
4. Save to: `rag_data/official_docs/help_scraped/`

### Option B: Manual Save (Simple but slow)

1. Open each priority URL in browser
2. Right-click → "Save Page As..." → "Webpage, Complete"
3. Save with filename pattern: `page_001.html`, `page_002.html`, etc.
4. Save to: `rag_data/official_docs/help_scraped/`

### Option C: Python Script with Session Cookies

1. Login to the help site in your browser (if needed)
2. Export cookies using a browser extension
3. Run the scraping script with cookies:

```bash
python qwen_agent_config/scrape_with_cookies.py --cookies cookies.txt
```

## Step 3: Rebuild RAG Index

After downloading the pages:

```bash
cd C:\Users\cadco\source\repos\CAD_MCP
.venv-worker\Scripts\python.exe qwen_agent_config\rag_ingest.py
```

## Target Pages

Focus on these categories (in order):
1. **Priority 5** (Critical): COM_FUNC, COM interfaces, Beam/Column creation
2. **Priority 4** (High): API reference, Geometry operations, Actions
3. **Priority 3** (Medium): Examples, tutorials

**Target**: 40-60 pages minimum from Priority 5 and 4 categories.
