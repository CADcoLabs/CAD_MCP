# HiCAD RAG Strategy - Smart Scraping First! 🎯

**Updated Strategy:** Extract help site TOC first, then scrape high-value API/COM pages.

---

## Why This Approach is Better

You're absolutely right - we should **map the territory first**. The HiCAD help site has:
- **COM FUNC objects** (critical API reference)
- **Interface/Class documentation**
- **Geometry APIs**
- **Element classes**
- **Action methods**
- **Design automation docs**

These are **way more valuable** than generic training materials!

---

## Step-by-Step Strategy (Tonight)

### Phase 1: Extract TOC & Analyze (5 minutes)

```bash
# Extract the complete table of contents from help site
python qwen_agent_config/extract_help_toc.py

# Output:
# - docs/hicad_help_toc_analysis.md (human-readable report)
# - docs/hicad_help_toc.json (machine-readable data)
```

**What this gives you:**
- Complete sitemap of help.isdgroup.com
- Pages categorized by type (COM_FUNC, API_Geometry, etc.)
- Priority ranking (1-5, higher = more important)
- URL lists for targeted scraping

**Example output:**
```
📊 Generating reports...

Summary:
  Total pages found: 347
  Root sections: 12

Top categories:
  - COM_FUNC: 47 pages (priority: ⭐⭐⭐⭐⭐)
  - API_Geometry: 34 pages (priority: ⭐⭐⭐⭐)
  - COM_Interface: 28 pages (priority: ⭐⭐⭐⭐⭐)
  - API_Reference: 56 pages (priority: ⭐⭐⭐⭐)
  ...

🎯 High-value pages to scrape first: 109
```

---

### Phase 2: Review TOC Analysis (10 minutes)

Open `docs/hicad_help_toc_analysis.md` and review:

**Look for sections like:**
- COM FUNC Objects (ActiveDocument, Process, Selection, etc.)
- HiCAD Elements (Edges, Faces, Solids)
- Geometry Creation APIs (Beams, Profiles, Assemblies)
- Data APIs (Properties, Attributes)
- Scripting/Automation

**The report shows:**
```markdown
## 🎯 Recommended Scraping Priority

### Priority 5 (CRITICAL - Scrape First)

- **COM FUNC Object: ActiveDocument** (COM_FUNC)
  - URL: `https://help.isdgroup.com/.../ActiveDocument.htm`
- **COM FUNC Object: Selection** (COM_FUNC)
  - URL: `https://help.isdgroup.com/.../Selection.htm`
- **API Reference: CreateBeam** (API_Geometry)
  - URL: `https://help.isdgroup.com/.../CreateBeam.htm`
...

Total: 47 pages
```

---

### Phase 3: Scrape Priority Pages (Variable Time)

Now you have **three scraping options**:

#### Option A: Scrape Only Critical Pages (Priority 5) - RECOMMENDED FIRST

```bash
# Scrape ~40-60 critical COM/API pages (takes 1-2 minutes)
python qwen_agent_config/scrape_help_pages.py \
  --url-list docs/hicad_help_toc.json \
  --priority 5 \
  --rate-limit 1.0
```

**Time:** 1-2 minutes
**Pages:** ~40-60 (COM FUNC, critical APIs)
**Perfect for:** Tonight's initial build

#### Option B: Scrape High-Value Pages (Priority 4+5)

```bash
# Scrape ~100-150 high-value pages (takes 2-4 minutes)
python qwen_agent_config/scrape_help_pages.py \
  --url-list docs/hicad_help_toc.json \
  --priority 4 \
  --rate-limit 1.0

# Or scrape both 5 and 4 in one go
python qwen_agent_config/scrape_help_pages.py \
  --url-list docs/hicad_help_toc.json \
  --rate-limit 1.0
```

**Time:** 2-5 minutes
**Pages:** ~100-150 (COM + API + Geometry + Scripting)
**Perfect for:** Complete API reference

#### Option C: Full Site Scrape (All Pages)

```bash
# Scrape everything (takes 6-10 minutes for 300-400 pages)
python qwen_agent_config/scrape_help_pages.py --max-pages 400
```

**Time:** 6-10 minutes
**Pages:** 300-400 (everything)
**Perfect for:** Comprehensive knowledge base

---

### Phase 4: Deduplicate NotebookLM Sources (2 minutes)

```bash
# Remove 192 useless duplicate navigation pages
python qwen_agent_config/dedup_sources.py
```

**Output:**
- Keeps: ~80 unique NotebookLM files (training PDFs, YouTube transcripts)
- Deletes: ~210 duplicates/low-value files

---

### Phase 5: Update RAG Config (1 minute)

Add scraped help pages to `qwen_agent_config/rag_config.json`:

```json
{
  "content_sources": [
    ...existing sources...,
    {
      "type": "web_scraped_help",
      "path": "rag_data/official_docs/help_scraped/*.html",
      "processor": "html_processor",
      "notes": "Priority API/COM pages from help.isdgroup.com"
    }
  ]
}
```

---

### Phase 6: Build FAISS Index (10-15 minutes)

```bash
python qwen_agent_config/rag_ingest.py
```

**What gets indexed:**
- ✅ 17 API schemas (JSON)
- ✅ ~80 NotebookLM sources (deduplicated)
- ✅ ~10 code examples (HicadCommunity)
- ✅ 40-400 scraped help pages (depending on Phase 3 choice)

**Expected output:**
```
Processing source: json_schema (17 files)
Processing source: notebooklm_exports (80 files)
Processing source: web_scraped_help (47 files)  ← NEW!
Processing source: code_examples (10 files)

Total chunks generated: 3,247
Generating embeddings...
✅ Saved index to rag_data/qwen_rag.index
```

---

### Phase 7: Test RAG (2 minutes)

```bash
pytest tests/integration/test_rag_retrieval.py -v -s
```

**Expected results:**
```
test_rag_query_beam_creation PASSED
  [1] Score: 0.8456 - web_page (CreateBeam API reference)  ← From scraped help!
  [2] Score: 0.8234 - training_pdf (3D Training Book)
  [3] Score: 0.7891 - api_schema (ISD.CAD.Creators.json)
```

---

## Recommended Timeline for Tonight

### Minimal (15 min) - Get Priority 5 Pages
1. Extract TOC (5 min)
2. Review analysis (2 min)
3. Scrape priority 5 (2 min)
4. Deduplicate (2 min)
5. Build index (10 min)
6. Test (2 min)

### Recommended (25 min) - Get All High-Value Pages
1. Extract TOC (5 min)
2. Review analysis (5 min)
3. Scrape priority 4+5 (5 min)
4. Deduplicate (2 min)
5. Build index (12 min)
6. Test (2 min)

### Comprehensive (35 min) - Everything
1. Extract TOC (5 min)
2. Review analysis (5 min)
3. Full site scrape (10 min)
4. Deduplicate (2 min)
5. Build index (15 min)
6. Test (3 min)

---

## Key Files Created

```
qwen_agent_config/
├── extract_help_toc.py          ⭐ NEW - TOC extraction
├── scrape_help_pages.py         ✏️ UPDATED - Now supports --url-list --priority
├── dedup_sources.py             ✅ Ready
└── rag_ingest.py                ✅ Ready

docs/
├── hicad_help_toc_analysis.md   (will be generated)
└── hicad_help_toc.json          (will be generated)
```

---

## What You'll Learn from TOC Analysis

The analysis will show you:

1. **Exact COM FUNC objects available** (ActiveDocument, Process, Selection, etc.)
2. **API method names** (CreateBeam, TraverseAssembly, etc.)
3. **Documentation structure** (how help site is organized)
4. **Missing gaps** (what APIs have docs, what don't)
5. **Priority targets** (what to scrape first for max value)

**This is gold for Task 2.4** - you'll know exactly what's available before committing to a long scrape.

---

## Tomorrow's Session

After you run this tonight:
1. Share the TOC analysis findings
2. I'll validate scraping quality
3. We'll check RAG retrieval for COM/API queries
4. Create Task 2.4 completion report

---

## Quick Commands Reference

```bash
# 1. Extract TOC (5 min)
python qwen_agent_config/extract_help_toc.py

# 2. Scrape priority 5 pages (2 min) - RECOMMENDED
python qwen_agent_config/scrape_help_pages.py --url-list docs/hicad_help_toc.json --priority 5

# 3. Deduplicate NotebookLM (2 min)
python qwen_agent_config/dedup_sources.py

# 4. Build RAG index (10-15 min)
python qwen_agent_config/rag_ingest.py

# 5. Test (2 min)
pytest tests/integration/test_rag_retrieval.py -v
```

---

**Ready to map the HiCAD API documentation!** 🚀

Start with TOC extraction - it's fast and will show you exactly what treasure is waiting on that help site.
