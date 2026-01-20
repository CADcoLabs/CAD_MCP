# HiCAD MCP Sidecar (In-Process Pipe Host)

Purpose: run a tiny named-pipe server *inside* the HiCAD process so API calls execute on the correct STA thread and can see the active document/scene. This is a pragmatic bridge while the external pythonnet approach cannot obtain `ActiveScene`.

## Build (manual, no project file)
```powershell
$API = 'C:\HiCAD\exe\API'
$EXE = 'C:\HiCAD\exe'
$FX  = 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319' # contains System.Web.Extensions.dll
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /target:library `
  /out:hicad_mcp_server\prototypes\sidecar_addin\McpSidecarScript.dll `
  /reference:"$API\ISD.Scripting.dll" `
  /reference:"$API\ISD.CAD.Contexts.dll" `
  /reference:"$API\ISD.CAD.Data.dll" `
  /reference:"$API\ISD.CAD.Creators.dll" `
  /reference:"$API\ISD.CAD.IO.dll" `
  /reference:"$API\ISD.CAD.Base.dll" `
  /reference:"$API\ISD.BaseTypes.dll" `
  /reference:"$API\ISD.Math.dll" `
  /reference:"$API\HiCAD.Creators.dll" `
  /reference:"$API\HiCAD.Data.dll" `
  /reference:"$API\HiCAD.IO.dll" `
  /reference:"$EXE\ISD.HybridEnums.dll" `
  /reference:"$FX\System.Web.Extensions.dll" `
  hicad_mcp_server\prototypes\sidecar_addin\McpSidecarScript.cs
```
- Use the 64-bit compiler so the DLL matches HiCAD (x64).
- Keep `ISD.HybridEnums.dll` and `ISD.Math.dll` on the reference list to satisfy `HiCAD.Data` dependencies.

## Deploy / Run
- Copy `McpSidecarScript.dll` to a HiCAD-loadable script/add-in location (e.g., `C:\HiCAD\Script\Utilities\`).
- Execute it inside HiCAD (macro/script runner) so `McpSidecarScript.Main` runs in-process. Once loaded, it starts `\\.\pipe\hicad_mcp_sidecar` and returns immediately; the background pipe loop stays alive.
- Log file: `%TEMP%\hicad_mcp_sidecar.log`.

## Protocol (newline-delimited JSON)
- `{"command": "ping"}` -> `{"status":"ok","message":"pong"}`
- `{"command": "active_scene_status"}` -> `{"status":"ok","hasScene":bool,"hasMainAssembly":bool,"activeViewExists":bool}`
- `{"command": "tool", "tool": "<tool_name>", "args": {...}}` -> `{"status":"ok","result":{...}}`
- `{"command": "stop"}` -> shuts down the pipe host.
- Only one client at a time (NamedPipeServerStream limit = 1); connect, send a line, read a line, disconnect.

## Why this helps
- Runs in the HiCAD STA, so `Context.ActiveScene` should be populated (no COM marshalling).
- Keeps Python MCP host out-of-proc; Python just talks JSON over the named pipe.
- Minimal surface area: only basic probes are implemented; extend with additional commands once connectivity is proven.







Run this in CMD:

$env:HICAD_SIDECAR_MODE='force'                                                                                                                                
$env:HICAD_SIDECAR_PIPE='\\.\pipe\hicad_mcp_sidecar'                                                                                                           
$env:HICAD_SIDECAR_CONNECT_TIMEOUT='1.0'                                                                                                                       
$env:HICAD_SIDECAR_RESPONSE_TIMEOUT='30'                                                                                                                       
$env:HICAD_SIDECAR_RETRIES='2'                                                                                                                                 
$env:HICAD_SIDECAR_RETRY_DELAY='0.5'                                                                                                                           
$env:PYTHONPATH='.'                                                                                                                                            
@'                                                                                                                                                             
from hicad_mcp_server.sidecar.router import get_sidecar_router                                                                                                 
router = get_sidecar_router()                                                                                                                                  
print(router.execute_tool('hicad_create_beam', {'profile':'IPE300','height':300,'position':[0,0,0]}))                                                          
'@ | .venv-worker\Scripts\python.exe -                                                                                                                         
Get-Content $env:TEMP\\hicad_mcp_sidecar.log





