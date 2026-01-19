# HiCAD MCP Sidecar (In-Process Pipe Host)

Purpose: run a tiny named-pipe server *inside* the HiCAD process so API calls execute on the correct STA thread and can see the active document/scene. This is a pragmatic bridge while the external pythonnet approach cannot obtain `ActiveScene`.

## Build (manual, no project file)
```powershell
$API = 'C:\HiCAD\exe\API'
csc /target:library /langversion:latest /out:McpSidecarScript.dll `
  /reference:"$API\ISD.Scripting.dll" `
  /reference:"$API\ISD.CAD.Contexts.dll" `
  /reference:"$API\ISD.CAD.Data.dll" `
  /reference:"$API\ISD.CAD.Creators.dll" `
  /reference:"$API\System.Web.Extensions.dll" `
  hicad_mcp_server\prototypes\sidecar_addin\McpSidecarScript.cs
```
- Use the 64-bit developer command prompt so the compiled DLL matches HiCAD (x64).
- If HiCAD ships additional dependencies (e.g., `ISD.Math.dll`), add them to `/reference`.

## Deploy / Run
- Copy `McpSidecarScript.dll` to a HiCAD-loadable script/add-in location (e.g., `C:\HiCAD\Script\Utilities\`).
- Execute it inside HiCAD (macro/script runner) so `McpSidecarScript.Main` runs in-process. Once loaded, it starts `\\.\pipe\hicad_mcp_sidecar` and returns immediately; the background pipe loop stays alive.
- Log file: `%TEMP%\hicad_mcp_sidecar.log`.

## Protocol (newline-delimited JSON)
- `{"command": "ping"}` → `{"status":"ok","message":"pong"}`
- `{"command": "active_scene_status"}` → `{"status":"ok","hasScene":bool,"hasMainAssembly":bool,"activeViewExists":bool}`
- `{"command": "stop"}` → shuts down the pipe host.
- Only one client at a time (NamedPipeServerStream limit = 1); connect, send a line, read a line, disconnect.

## Why this helps
- Runs in the HiCAD STA, so `Context.ActiveScene` should be populated (no COM marshalling).
- Keeps Python MCP host out-of-proc; Python just talks JSON over the named pipe.
- Minimal surface area: only basic probes are implemented; extend with additional commands once connectivity is proven.
