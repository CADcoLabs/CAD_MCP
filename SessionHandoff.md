# Session Handoff

**Last Updated**: 2026-01-20 (Session 21) | **Current Phase**: 3 (Live Integration Testing)

---

## STATUS AT A GLANCE

| Phase | Status | Notes |
|-------|--------|-------|
| Phase 0 | COMPLETE | Environment setup done |
| Phase 1 | COMPLETE | Tasks 1.1-1.4 done |
| Phase 2 | COMPLETE | All tool tasks done: 2.1, 2.1a-b, 2.2a-c. 11 tools, 89% coverage |
| Phase 3 | IN PROGRESS | Tasks 2.3, 2.4 done. 2.5 BLOCKED on ActiveScene + COM macro output |

**Active Task**: Task 2.5 - Live Integration Testing (BLOCKED)
**Blocker**: External MCP process cannot see active HiCAD scene (ActiveScene null). Sidecar rebuilt/deployed but still needs in-process load to bring up the pipe before tests can resume.
**Orchestrator**: Codex GPT-5.2

---

## TASK SUMMARY

| Task | AI | Grade | Status |
|------|-----|-------|--------|
| 1.1-1.4 Research | Various | B- to A+ | Complete |
| 2.1 MCP Core | Qwen-Coder | D+ | REJECTED |
| 2.1a Revision | Codex | B+ | APPROVED |
| 2.1b API Fix | Opus | A | COMPLETE |
| 2.2a Geometry | Codex | A (93.05%) | COMPLETE |
| 2.2b Data Tools | Gemini 3 Pro | A (93.85%) | COMPLETE |
| 2.2c File Tools | Codex | A (93.05%) | COMPLETE |
| 2.3 Agent Integration | Gemini 3 Pro | A (93.25%) | COMPLETE |
| 2.4 RAG Configuration | Sonnet 4.5 + User | A (95%) | COMPLETE |
| 2.5 Live Integration | Codex GPT-5.2 | TBD | IN PROGRESS - BLOCKED on ActiveScene |

---

## TASK 2.5 - LIVE INTEGRATION TESTING (IN PROGRESS)

**Assigned**: Codex GPT-5.2 (Interim Project Orchestrator)
**Status**: Blocked by ActiveScene null in external process
**Started**: 2026-01-18

### What Was Fixed / Verified
- ISD.Math.dll load now succeeds when PATH is set to include `C:\HiCAD\exe` and `C:\HiCAD\exe\API`.
- Concrete contexts are in `HiCAD.Contexts` (ISD.CAD.Contexts types are abstract).
- HiCAD factories must be initialized via `HiCAD.*.AssemblyInit.InitFactories()` before creators work.
- Creator dimensions require `ISD.BaseTypes.OrientedExtent` and `ISD.BaseTypes.Radius`.
- Version and session info now work via COM fallback:
  - `HiCAD.CadClickInterface.GetVersion()` -> `30.2.2.451`
  - `HiCAD.InternalInterface.GetCurrentDrawingName()` -> active drawing path
- COM entry points discovered on `HiCADApp.HiCADApp`: `CallMac`, `Run`, `RunSpecific`, `SetMacString`, `GetMacString`.
- COM macro execution attempted with probe macro/script; no output file created.
- Reflection probe (`hicad_mcp_server/prototypes/reflection_test.py`) confirms `ActiveScene` property exists on ISD/HiCAD context types and `Scene` types live in `ISD.CAD.Data`/`HiCAD.Data`; `HiCAD.Data` reports missing `ISD.HybridEnums.dll` dependency when loaded directly.
- Added sidecar client + fake server + tests to exercise the named-pipe protocol without HiCAD.
- Added HiCAD RAG memory integration to Qwen-Agent and optional MCP loading, plus a web UI launcher.
- Routed geometry/data/file tools through sidecar (auto/force/off modes) with new pipe router and env flags.
- Sidecar C# script extended to execute geometry/data/file tool commands in-process.
- Sidecar add-in updated to compile with .NET 4 (C# 5) and corrected IO settings types; DLL rebuilt and redeployed to `C:\HiCAD\Script\Utilities\McpSidecarScript.dll`.
- Added sidecar diagnostics runner (`hicad_mcp_server/sidecar/diagnostics.py`) and router/unit test coverage for sidecar routing/error mapping.
- Added friendly error hints for sidecar/ActiveScene failures in error mapper.

### Current Critical Blocker
- `HiCAD.Data.SceneManager.get_active()` returns null in the external MCP process.
- `HiCAD.Contexts.UnconstrainedContext.CreatePart(...)` fails with null ActiveScene.
- `SceneManager.new_scene_slot(...)` triggers AccessViolation when called externally.
- `HiCAD.Scripting.APIInit.Init()` completes but does not establish active scene; `InitContexts()` hangs externally.
- `HiCADApp.HiCADApp` macro execution (`CallMac`/`RunSpecific`) runs but produces no observable output (probe file not created).
- `com_macro_handshake.py` with `RunSpecific` failed to Set/Get MacString ("Parameter not optional"); direct `RunSpecific` attempt hung, so DLL still not loading in-process and pipe is absent.

### Task 2.5 Requirements Progress (12 Steps)
1. Verify HiCAD running - DONE
2. Fix connection manager - DONE (PATH/DLL + factories + HiCAD contexts)
3. Test MCP server standalone connectivity - DONE (server starts, tools register)
4. Run agent integration tests - DONE (tool discovery passes, LLM invocation skipped)
5. Test RAG retrieval with live queries - DONE (13/13 passing)
6. Test version tools (3) - PARTIAL (version/session ok via COM; assemblies listed ok)
7. Test geometry tools (3) - BLOCKED (ActiveScene null)
8. Test data query tools (3) - BLOCKED (ActiveScene null)
9. Test file I/O tools (2) - BLOCKED (ActiveScene null)
10. Test end-to-end workflow - NOT STARTED
11. Test error handling and recovery - PARTIAL (errors captured, no recovery path)
12. Measure performance metrics - NOT STARTED

### Evidence / Artifacts
- Task report: `docs/task_completion_reports/task_2.5_completion_report.md`
- Task report (offline sidecar/tests): `docs/task_completion_reports/task_2.5_offline_sidecar_completion_report.md`
- Diagnostic script: `hicad_mcp_server/prototypes/diagnose_scripting.py`
- Probe script: `hicad_mcp_server/prototypes/active_scene_probe.cs`
- Reflection probe (updated): `hicad_mcp_server/prototypes/reflection_test.py`
- In-process sidecar prototype: `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs`, `hicad_mcp_server/prototypes/sidecar_addin/README.md`, `hicad_mcp_server/prototypes/sidecar_addin/pipe_client.py`
- Compiled sidecar DLL (x64, .NET 4.x): `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.dll`
- Sidecar tool router: `hicad_mcp_server/sidecar/router.py`
- Sidecar diagnostics runner: `hicad_mcp_server/sidecar/diagnostics.py`
- COM macro handshake probe: `hicad_mcp_server/prototypes/com_macro_handshake.py`
- DLL staged for HiCAD scripts: copied to `C:\HiCAD\Script\Utilities\McpSidecarScript.dll` (host not running until loaded in HiCAD; pipe_client currently times out because pipe is absent)
- External probe copies (outside repo):
  - `C:\HiCAD\Script\Utilities\ActiveSceneProbe.cs`
  - `C:\HiCAD\MAKRO3D\ActiveSceneProbe.mac`
  - `C:\HiCAD\sys\ActiveSceneProbe.mac`
- Key code updates:
  - `hicad_mcp_server/connection_manager.py` (PATH/DLL, factory init, HiCAD contexts)
  - `hicad_mcp_server/tools/geometry_tools.py` (OrientedExtent/Radius + creators init)
  - `hicad_mcp_server/tools/data_tools.py` (data factories init)
  - `hicad_mcp_server/tools/file_tools.py` (IO factories init)
  - `hicad_mcp_server/tools/version_tools.py` (COM fallback)
  - `hicad_mcp_server/sidecar/router.py` (sidecar tool routing, auto/force/off modes)
  - `hicad_mcp_server/sidecar/diagnostics.py` (sidecar env/pipe/tool diagnostics)
  - `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs` (tool execution in-process)
  - `hicad_mcp_server/prototypes/com_macro_handshake.py` (COM Set/GetMacString probe)
  - `.env.template` (sidecar env flags)
  - `AGENTS.md` (repo agent instructions)
  - `qwen_agent_config/agent_config.py` (Assistant signature fix)
  - `hicad_mcp_server/sidecar/client.py` (named-pipe client with retries/timeouts)
  - `hicad_mcp_server/sidecar/fake_server.py` (in-memory pipe server for tests)
  - `qwen_agent_config/hicad_rag_memory.py` (HiCAD RAG adapter for Qwen-Agent)
  - `qwen_agent_config/run_web_ui.py` (Gradio UI launcher with RAG + MCP fallback)
  - `tests/unit/test_sidecar_client_unit.py` (sidecar client tests)
  - `tests/unit/test_sidecar_router_unit.py` (sidecar router tests)
  - `tests/unit/test_geometry_tools_unit.py` (sidecar routing test)
  - `tests/unit/test_data_tools_unit.py` (sidecar routing test)
  - `tests/unit/test_file_tools_unit.py` (sidecar routing test)
  - `tests/unit/test_error_mapper_unit.py` (sidecar/ActiveScene hints)

---

## ENVIRONMENT

- **Python**: 3.13.11 (`.venv-worker` for execution)
- **FastMCP**: 2.9.2
- **HiCAD**: 2025 API
- **COM ProgIDs Verified**:
  - `HiCADApp.HiCADApp`
  - `HiCAD.InternalInterface`
  - `HiCAD.CadClickInterface`

---

## KEY RESOURCES

**Qwen-Agent Configuration**:
- `qwen_agent_config/agent_config.py`
- `qwen_agent_config/mcp_servers.json`
- `qwen_agent_config/system_prompt.txt`

**RAG Pipeline**:
- `qwen_agent_config/rag_ingest.py`
- `tests/integration/test_rag_retrieval.py`

**MCP Tools**:
- `docs/tool_specifications.md`
- `hicad_mcp_server/tools/*.py`

---

## NEXT STEPS

### Development Tasks
1. Load `C:\HiCAD\Script\Utilities\McpSidecarScript.dll` inside HiCAD, then set `HICAD_SIDECAR_MODE=force` and re-run geometry/data/file tools through the pipe.
2. If macro execution is still needed, determine correct COM invocation/signature for `CallMac`/`RunSpecific` to load the DLL (current attempts either hang or fail parameter validation).
3. Once sidecar tools execute in-process, complete Task 2.5 steps 7-12 (geometry/data/file tools, end-to-end flow, perf metrics).
4. Validate chat UI + RAG on non-HiCAD machines:
   - Ensure an OpenAI-compatible LLM server is running (LM Studio/vLLM/etc.).
   - Run `qwen_agent_config/run_web_ui.py` (set `HICAD_USE_MCP=0` to skip MCP).
5. Update `SessionHandoff.md` and task report with results.

---

## RECENT CHANGES (Session 18)

- Added a named-pipe client module with retries/timeouts and a fake pipe server for tests.
- Integrated HiCAD RAG memory into Qwen-Agent; MCP is optional with graceful failure.
- Added a Qwen-Agent web UI launcher for chat with RAG + MCP fallback.

### Tests / Validation
- `PYTHONPATH=. pytest tests/unit/test_sidecar_client_unit.py -v` (pass)
- `python -m py_compile qwen_agent_config/hicad_rag_memory.py qwen_agent_config/run_web_ui.py` (pass)

---

## RISKS & BLOCKERS

**Phase 3 Critical Path**:
- ActiveScene null in external MCP process (blocks all live tool execution)
- SceneManager calls from external process can crash (AccessViolation)
- COM macro execution produces no observable output (cannot verify in-process execution)
- `HiCAD.Scripting.APIInit.InitContexts` hangs externally (risk of deadlock)

---

## LAST SESSION

**Session 16 - COM macro probing + APIInit hang**:
- Fixed ISD.Math load by setting PATH in-process.
- Switched to `HiCAD.Contexts.UnconstrainedContext` and factory init.
- Added COM fallback for version/session info.
- Tools still blocked by ActiveScene null in external process.
- Probed `HiCADApp.HiCADApp` COM methods; `CallMac`/`RunSpecific` run without observable output.
- Added probe script/macro to test in-process execution (no output file created).
- `HiCAD.Scripting.APIInit.InitContexts` hangs externally.
- Updated Task 2.5 completion report with new diagnostics.

**Session 17 - Reflection check + sidecar prototype**:
- Updated reflection probe to list assemblies/types; verified `ActiveScene` property exists on HiCAD/ISD context types and `Scene` lives in `ISD.CAD.Data`/`HiCAD.Data` (missing dependency `ISD.HybridEnums.dll` when loading `HiCAD.Data` directly).
- Added in-process sidecar pipe host prototype (`McpSidecarScript.cs`) to run inside HiCAD on the UI thread and expose a named pipe for `ping`/`active_scene_status`/`stop`.
- Added Python pipe client (`pipe_client.py`) and README with compile/run steps; next action is to compile DLL against HiCAD DLLs, load in HiCAD, and call `active_scene_status` via pipe to confirm scene visibility.
- Compiled sidecar with Program.Run entrypoint; deployed to `C:\HiCAD\Script\Utilities\McpSidecarScript.dll`. Loaded in HiCAD and verified via `pipe_client.py`: `ping` → pong; `active_scene_status` → hasScene=True, activeViewExists=True, hasMainAssembly=False (need to create/open a document/main assembly before running geometry/tools).

**Session 18 - RAG integration + UI launcher + sidecar client tests**:
- Added named-pipe client + fake server to exercise sidecar protocol without HiCAD.
- Integrated HiCAD RAG memory into Qwen-Agent and made MCP optional with graceful failure.
- Added `qwen_agent_config/run_web_ui.py` for the Qwen-Agent Gradio UI; fixed import path for direct script execution.
- Validated sidecar unit tests and python module compilation.

---

## RECENT CHANGES (Session 19)

- Fixed UI scrolling so the page no longer scrolls; only the chat panel scrolls.
- Replaced Chinese UI labels with English in the right panel (Agents, Plugins, Suggested prompts).
- Added custom UI wrapper: `qwen_agent_config/custom_web_ui.py`.
- Updated UI launcher to use the custom wrapper: `qwen_agent_config/run_web_ui.py`.

### Notes
- If `python qwen_agent_config/run_web_ui.py` fails with `No module named 'qwen_agent'`, run with `.venv-worker`:
  - `.venv-worker\Scripts\python.exe qwen_agent_config\run_web_ui.py`

---

## RECENT CHANGES (Session 20)

- Added sidecar tool routing in the MCP host (auto/force/off modes) and new sidecar env flags in `.env.template`.
- Extended the in-process sidecar C# script to execute geometry/data/file tools via the pipe.
- Added COM macro handshake probe for Set/GetMacString (`hicad_mcp_server/prototypes/com_macro_handshake.py`).
- Added repo-level `AGENTS.md` for agent instructions.

### Notes
- Recompile and redeploy `hicad_mcp_server/prototypes/sidecar_addin/McpSidecarScript.cs` before testing tool calls.

---

## RECENT CHANGES (Session 21)

- Added sidecar diagnostics runner (`hicad_mcp_server/sidecar/diagnostics.py`) to validate env/pipe/tool routing.
- Added router/unit tests for sidecar/tool routing and new error-hint tests (56 tests passing).
- Updated sidecar C# add-in for .NET 4/C# 5 compatibility and correct IO settings constructors; rebuilt DLL and copied to `C:\HiCAD\Script\Utilities\McpSidecarScript.dll`.
- COM macro attempt to load DLL still blocked (`RunSpecific` hang, `SetMacString` error: "Parameter not optional").

### Tests / Validation
- `PYTHONPATH=. pytest tests/unit/test_sidecar_router_unit.py tests/unit/test_geometry_tools_unit.py tests/unit/test_data_tools_unit.py tests/unit/test_file_tools_unit.py tests/unit/test_error_mapper_unit.py -q` (56/56 pass)

---

**End of Handoff** | Updated 2026-01-20 (Session 20) | Orchestrator: Codex GPT-5.2
