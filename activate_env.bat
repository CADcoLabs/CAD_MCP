@echo off
REM Quick activation script for HiCAD AI Assistant virtual environment
REM Usage: activate_env.bat

echo ============================================================
echo HiCAD AI Assistant - Activating Virtual Environment
echo ============================================================
echo.

if not exist .venv\Scripts\activate.bat (
    echo [ERROR] Virtual environment not found!
    echo Please run: python -m venv .venv
    echo Then run: .venv\Scripts\python.exe -m pip install -r requirements.txt
    exit /b 1
)

call .venv\Scripts\activate.bat

echo [SUCCESS] Virtual environment activated!
echo Python:
python --version
echo.
echo To verify packages, run: python tools/verify_environment.py
echo ============================================================
