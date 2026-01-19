@echo off
REM USB Transfer Script - Copy Required Files to USB Drive
REM Run this script AT HOME before bringing USB to work
REM Home USB drive: D:

echo ============================================
echo CAD_MCP USB Transfer Script (AT HOME)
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
echo This will copy ~534 MB of data (FAISS index + scraped pages + NotebookLM exports)
echo.
pause

REM Create directory structure
echo Creating directory structure...
if not exist "%USB_DIR%" mkdir "%USB_DIR%"
if not exist "%USB_DIR%\rag_data" mkdir "%USB_DIR%\rag_data"
if not exist "%USB_DIR%\rag_data\official_docs" mkdir "%USB_DIR%\rag_data\official_docs"
echo OK
echo.

REM Copy FAISS index
echo [1/5] Copying FAISS index (~48 MB)...
copy /Y rag_data\qwen_rag.index "%USB_DIR%\rag_data\" >nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to copy qwen_rag.index
    pause
    exit /b 1
)
echo OK
echo.

REM Copy FAISS metadata
echo [2/5] Copying FAISS metadata (~14 MB)...
copy /Y rag_data\qwen_rag.meta "%USB_DIR%\rag_data\" >nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to copy qwen_rag.meta
    pause
    exit /b 1
)
echo OK
echo.

REM Copy scraped help pages
echo [3/5] Copying scraped help pages (94 MB, 2359 files)...
echo This may take 2-3 minutes...
xcopy /E /I /Y rag_data\official_docs\help_scraped "%USB_DIR%\rag_data\official_docs\help_scraped" >nul
if %ERRORLEVEL% NEQ 0 (
    echo WARNING: Failed to copy help_scraped directory
    echo You can re-scrape these at work if needed
)
echo OK
echo.

REM Copy NotebookLM exports
echo [4/5] Copying NotebookLM exports (378 MB, 86 files)...
echo This may take 3-4 minutes...
xcopy /E /I /Y rag_data\official_docs\NotebookLM_Export "%USB_DIR%\rag_data\official_docs\NotebookLM_Export" >nul
if %ERRORLEVEL% NEQ 0 (
    echo WARNING: Failed to copy NotebookLM_Export directory
    echo RAG will work but without training data
)
echo OK
echo.

REM Copy checkpoint and cookies
echo [5/5] Copying checkpoint and cookies...
copy /Y rag_data\scraping_checkpoint.json "%USB_DIR%\rag_data\" >nul 2>nul
copy /Y cookies.txt "%USB_DIR%\" >nul 2>nul
echo OK
echo.

REM Create a restore script on USB
echo Creating restore script on USB...
(
echo @echo off
echo REM Restore files from USB to project
echo echo Restoring CAD_MCP data files...
echo.
echo REM Copy all rag_data files
echo xcopy /E /I /Y rag_data ..\..\rag_data
echo.
echo REM Copy cookies
echo copy /Y cookies.txt ..\..
echo.
echo echo.
echo echo Files restored successfully!
echo echo Run: pytest tests/integration/test_rag_retrieval.py -v
echo pause
) > "%USB_DIR%\restore_at_work.bat"
echo OK
echo.

echo ============================================
echo Transfer Complete!
echo ============================================
echo.
echo Files copied to: %USB_DIR%
echo.
echo At work (USB will be E: drive):
echo   1. git pull
echo   2. Run: E:\CAD_MCP_DATA\restore_at_work.bat
echo   3. Test: pytest tests/integration/test_rag_retrieval.py -v
echo.
echo See USB_TRANSFER_LIST.md for detailed instructions
echo.
pause
