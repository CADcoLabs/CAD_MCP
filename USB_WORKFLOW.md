# USB Workflow - Home to Work Transfer

**Problem**: Large generated data files (~534 MB) are excluded from Git
**Solution**: Copy files via USB drive between home and work

---

## Drive Letters

| Location | USB Drive Letter |
|----------|------------------|
| **Home** | D: |
| **Work** | E: |

---

## Workflow

### At Home (Before Leaving)

**Step 1: Copy to USB** (D: drive)
```cmd
copy_to_usb.bat
```

This copies:
- FAISS index (48 MB)
- FAISS metadata (14 MB)
- Scraped help pages (94 MB)
- NotebookLM exports (378 MB)
- Checkpoint & cookies

**Time**: 5-10 minutes to copy

---

### At Work (After Arriving)

**Step 1: Pull latest code**
```cmd
git pull
```

**Step 2: Restore data from USB** (E: drive)
```cmd
E:\CAD_MCP_DATA\restore_at_work.bat
```

**Step 3: Test RAG**
```cmd
pytest tests/integration/test_rag_retrieval.py -v
```
Expected: 13/13 tests passing

**Time**: 2-3 minutes

---

## Minimal Transfer (Fast Option)

If you're in a hurry, use minimal transfer:

**At Home**:
```cmd
copy_to_usb_minimal.bat
```
Only copies FAISS index (62 MB)

**At Work**:
```cmd
E:\CAD_MCP_DATA\restore_at_work_minimal.bat
```

**Note**: RAG will work but with reduced data sources

---

## Troubleshooting

### "Can't find restore_at_work.bat"
Check USB drive letter:
- At work it should be **E:**
- Use: `dir E:\CAD_MCP_DATA`

### "Tests failing at work"
Verify files were copied:
```cmd
dir rag_data\qwen_rag.index
dir rag_data\qwen_rag.meta
dir rag_data\official_docs\help_scraped
```

### "Need to rebuild FAISS"
If index is missing or corrupted:
```cmd
python qwen_agent_config\rag_ingest.py
```
Takes 10-15 minutes

---

## Quick Reference Card

```
==============================================
HOME (D:)              →    WORK (E:)
==============================================
1. copy_to_usb.bat     →    1. git pull
   (5-10 min)          →    2. E:\CAD_MCP_DATA\restore_at_work.bat
                       →       (2-3 min)
                       →    3. pytest tests/integration/test_rag_retrieval.py -v
==============================================
```

---

## Files

- **USB_TRANSFER_LIST.md** - Detailed file list and scenarios
- **copy_to_usb.bat** - Full copy script (534 MB)
- **copy_to_usb_minimal.bat** - Minimal copy script (62 MB)
- Generated on USB:
  - **restore_at_work.bat** - Full restore script
  - **restore_at_work_minimal.bat** - Minimal restore script

---

**Last Updated**: 2026-01-18
