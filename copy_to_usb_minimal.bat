@echo off
REM USB Transfer Script - MINIMAL (FAISS index only)
REM Run this script AT HOME for fastest transfer (~62 MB)
REM Home USB drive: D:

echo ============================================
echo CAD_MCP USB Transfer Script (MINIMAL - AT HOME)
echo ============================================
echo.

REM Check if USB drive letter is provided (default: D: at home)
if "%1"=="" (
    set USB_DRIVE=D:
    echo Using default home USB drive: D:
) else (
    set USB_DRIVE=%1
    echo Using specified drive: %1
)
echo.
pause

set USB_DIR=%USB_DRIVE%\CAD_MCP_DATA

echo Home USB Drive: %USB_DRIVE%
echo Target Directory: %USB_DIR%
echo.
echo This will copy ~62 MB (FAISS index only - MINIMAL)
echo.
echo NOTE: This skips scraped help pages and NotebookLM exports
echo       RAG will work but with reduced data sources
echo.
pause

REM Create directory structure
echo Creating directory structure...
if not exist "%USB_DIR%" mkdir "%USB_DIR%"
if not exist "%USB_DIR%\rag_data" mkdir "%USB_DIR%\rag_data"
echo OK
echo.

REM Copy FAISS index
echo [1/2] Copying FAISS index (~48 MB)...
copy /Y rag_data\qwen_rag.index "%USB_DIR%\rag_data\" >nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to copy qwen_rag.index
    pause
    exit /b 1
)
echo OK
echo.

REM Copy FAISS metadata
echo [2/2] Copying FAISS metadata (~14 MB)...
copy /Y rag_data\qwen_rag.meta "%USB_DIR%\rag_data\" >nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to copy qwen_rag.meta
    pause
    exit /b 1
)
echo OK
echo.

REM Create a restore script on USB
echo Creating restore script on USB...
(
echo @echo off
echo REM Restore MINIMAL files from USB to project
echo echo Restoring CAD_MCP data files (MINIMAL)...
echo.
echo REM Copy FAISS files
echo copy /Y rag_data\qwen_rag.index ..\..\rag_data\
echo copy /Y rag_data\qwen_rag.meta ..\..\rag_data\
echo.
echo echo.
echo echo Files restored successfully!
echo echo.
echo echo NOTE: This was a MINIMAL restore
echo echo Missing: Scraped help pages and NotebookLM exports
echo echo RAG will work but with HiCAD API docs only
echo echo.
echo echo Run: pytest tests/integration/test_rag_retrieval.py -v
echo pause
) > "%USB_DIR%\restore_at_work_minimal.bat"
echo OK
echo.

echo ============================================
echo Transfer Complete! (MINIMAL)
echo ============================================
echo.
echo Files copied to: %USB_DIR%
echo Size: ~62 MB
echo.
echo WHAT'S INCLUDED:
echo   - FAISS index and metadata
echo.
echo WHAT'S MISSING:
echo   - Scraped help pages (94 MB)
echo   - NotebookLM exports (378 MB)
echo.
echo At work (USB will be E: drive):
echo   1. git pull
echo   2. Run: E:\CAD_MCP_DATA\restore_at_work_minimal.bat
echo   3. Test: pytest tests/integration/test_rag_retrieval.py -v
echo.
echo To get full data later, use copy_to_usb.bat instead
echo.
pause
