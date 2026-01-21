# Next AI Handoff (Session 25) - Quick Start

Status: Phase 3 Task 2.5 (Live Integration Testing) still blocked on sweep/attach. Goal for next session: reliably create visible geometry (box/cylinder/extrusion) inside HiCAD via sidecar + MCP, then debug sweep/attach.

Key facts
- Sidecar DLL deployed to `C:\HiCAD\Script\Utilities\McpSidecarScript.dll` (validating build also exists). Pipe default: `\\.\pipe\hicad_mcp_sidecar`. Keep only one sidecar host loaded to avoid "All pipe instances are busy".
- Use `HICAD_SIDECAR_MODE=force` so tool calls route in-process. HiCAD must have a main assembly open; sidecar `active_scene_status` should show `hasMainAssembly=True`.
- Current LLM defaults: `LM_STUDIO_URL=http://localhost:1234/v1`, `LM_STUDIO_MODEL=qwen3-4b-instruct-2507`. Tool-friendlier: `qwen3-7b-thinking`. Prompt was updated to stop disclaimers and to run connection checks proactively (restart UI to pick it up).
- MCP tools (11) load via `qwen_agent_config/mcp_servers.json`. RAG is available; status is injected into the system prompt at agent creation.
- Known blockers: sweep-based creators still raise Feature Tree errors; created parts sometimes not attached under Main Assembly (attach method not found). Boxes/extrusions have reported success via sidecar but may not attach/appear.

Minimal environment prep
1) HiCAD: open/create a document with a main assembly; load the sidecar DLL (see README in `hicad_mcp_server/prototypes/sidecar_addin`). Ensure pipe path matches env (`\\.\pipe\hicad_mcp_sidecar`).
2) Shell env (PowerShell example):
   ```powershell
   set HICAD_SIDECAR_MODE=force
   set HICAD_SIDECAR_PIPE=\\.\pipe\hicad_mcp_sidecar
   set HICAD_SIDECAR_CONNECT_TIMEOUT=1.0
   set HICAD_SIDECAR_RESPONSE_TIMEOUT=30
   set HICAD_SIDECAR_RETRIES=2
   set HICAD_SIDECAR_RETRY_DELAY=0.5
   set LM_STUDIO_URL=http://localhost:1234/v1
   set LM_STUDIO_MODEL=qwen3-7b-thinking   # recommended for tools
   ```
3) Start LM Studio (or other OpenAI-compatible server), load the model, click “Start Server” on the same host/port as `LM_STUDIO_URL`.

Quick smoke tests (no LLM)
- Sidecar connectivity & box creation through router (non-LLM):
  ```powershell
  .venv-worker\Scripts\python.exe -m hicad_mcp_server.sidecar.diagnostics `
    --tool hicad_create_part `
    --tool-args "{\"part_type\":\"box\",\"parameters\":{\"width\":300,\"height\":300,\"depth\":300},\"position\":[0,0,0]}"
  ```
  Expect `ping ok`, `active_scene_status ok`, and `tool ok`. If `tool` skipped, sidecar not reachable; if success but part not visible, attachment to Main Assembly likely failed.
- If diagnostics fail, rerun with `--fake` to verify client plumbing; then check HiCAD has main assembly + sidecar DLL loaded.

Web UI path
- Launch: `demo_run.cmd` (or `python qwen_agent_config/run_web_ui.py`). The launcher now loads `.env` and warns if the LLM endpoint is unreachable.
- After restart, ask a direct tool call: `Create a 300x300x300 box at origin using hicad_create_part via sidecar and report the result.` Updated prompt should avoid disclaimers. If the assistant stalls, issue a direct command: “Run hicad_get_session_info now” or “Run hicad_create_part with these args: …”

Next investigative steps
1) Verify box creation appears in HiCAD: run the diagnostic above; if success reported but no visible part, focus on attachment. Check HiCAD Feature Tree/errors. Consider adding a reflection-based attach helper in sidecar if missing.
2) Test cylinder/extrusion similarly. Extrusions need 3-point sweepline; already fixed in sidecar.
3) Sweep failure: likely missing edge selection/order-of-operations. Investigate PathSweepCreator usage in sidecar C# (McpSidecarScript.cs). Add more logging in the sidecar DLL if needed.
4) File tools: once geometry works, retest import/export minimally.
5) UI polish (low priority): squeeze send/upload row, maximize chat vertical fill.

Recent code changes (Session 25)
- `qwen_agent_config/system_prompt.txt`: explicitly state RAG/MCP/HiCAD access; instruct model to run diagnostics without asking.
- `qwen_agent_config/agent_config.py`: inject runtime status (RAG availability, MCP tool count) into system prompt.
- `qwen_agent_config/run_web_ui.py`: loads `.env`, supports LOCAL_LLM_HOST/QWEN_MODEL_NAME fallbacks, adds `/models` connectivity check with `httpx`, better logging.
- `qwen_agent_config/custom_web_ui.py`: catches LLM connection errors and shows a friendly message instead of crashing Gradio.

If time permits
- Add a minimal attach helper that tries reflection to add the created part under Main Assembly if sidecar reports success but HiCAD tree is empty.
- Capture screenshots or logs from HiCAD when sweeps fail to narrow down required selection/ordering.

Reminders
- Follow AGENTS.md: no file deletions (use DELETED/), no Python files in repo root, use ASCII. Use `rg` for search. Update SessionHandoff.md after changes.
- Don’t forget to restart the UI after prompt/config edits so the model picks them up.
