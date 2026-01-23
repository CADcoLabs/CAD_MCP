@echo off
setlocal

REM HiCAD demo launcher: starts Qwen-Agent Gradio UI with MCP + RAG.
REM Prereqs: LM Studio running with a Qwen model; HiCAD open with main assembly;
REM          load McpSidecarScript_validating.dll inside HiCAD before running.

set "REPO=%~dp0"
if "%REPO:~-1%"=="\" set "REPO=%REPO:~0,-1%"
set "PYTHON=%REPO%\.venv-worker\Scripts\python.exe"

if not exist "%PYTHON%" (
  echo [ERROR] Python env not found at %PYTHON%
  exit /b 1
)

set "PYTHONPATH=%REPO%"
set "LM_STUDIO_URL=http://localhost:1234/v1"
set "LM_STUDIO_MODEL=qwen3-4b-instruct-2507"
set "HICAD_USE_MCP=1"
set "HICAD_API_PATH=C:\HiCAD\exe\API"
set "HICAD_SIDECAR_MODE=force"
set "HICAD_SIDECAR_PIPE=\\.\pipe\hicad_mcp_sidecar"
set "HICAD_SIDECAR_CONNECT_TIMEOUT=1.0"
set "HICAD_SIDECAR_RESPONSE_TIMEOUT=30"
set "HICAD_SIDECAR_RETRIES=2"
set "HICAD_SIDECAR_RETRY_DELAY=0.5"
REM UI Host Configuration:
REM   127.0.0.1 = Local access only (home/single machine)
REM   0.0.0.0   = Network access (work/multiple machines)
REM   For work, also update LM_STUDIO_URL to http://YOUR_MACHINE_IP:1234/v1
set "QWEN_UI_HOST=127.0.0.1"
REM set "QWEN_UI_HOST=0.0.0.0"
set "QWEN_UI_PORT=7860"

echo Launching HiCAD Qwen-Agent web UI with MCP + RAG...
pushd "%REPO%"
"%PYTHON%" qwen_agent_config\run_web_ui.py
set EXITCODE=%ERRORLEVEL%
popd
exit /b %EXITCODE%
