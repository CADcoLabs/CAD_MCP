@echo off
setlocal enabledelayedexpansion

cd /d "C:\Users\barrya\source\repos\CAD_MCP\hicad_mcp_server\prototypes\sidecar_addin"

echo.
echo ============================================================
echo Compiling McpSidecarScript.cs with Diagnostic Logging
echo ============================================================
echo.

set CSC=C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe

if not exist "%CSC%" (
    echo ERROR: csc.exe not found at %CSC%
    exit /b 1
)

echo Compiler: %CSC%
echo Source: McpSidecarScript.cs
echo Output: McpSidecarScript.dll
echo.

"%CSC%" /target:library /out:McpSidecarScript.dll ^
  /reference:C:\HiCAD\exe\API\ISD.BaseTypes.dll ^
  /reference:C:\HiCAD\exe\API\ISD.Utilities.dll ^
  /reference:C:\HiCAD\exe\API\ISD.CAD.Base.dll ^
  /reference:C:\HiCAD\exe\API\ISD.CAD.Contexts.dll ^
  /reference:C:\HiCAD\exe\API\ISD.CAD.Creators.dll ^
  /reference:C:\HiCAD\exe\API\ISD.CAD.Data.dll ^
  /reference:C:\HiCAD\exe\API\ISD.CAD.Modifiers.dll ^
  /reference:C:\HiCAD\exe\API\ISD.CAD.IO.dll ^
  /reference:C:\HiCAD\exe\API\ISD.CAD.PartSrv.dll ^
  /reference:C:\HiCAD\exe\API\ISD.Math.dll ^
  /reference:C:\HiCAD\exe\API\ISD.Scripting.dll ^
  /reference:C:\HiCAD\exe\API\HiCAD.Contexts.dll ^
  /reference:C:\HiCAD\exe\API\HiCAD.Creators.dll ^
  /reference:C:\HiCAD\exe\API\HiCAD.Data.dll ^
  /reference:C:\HiCAD\exe\API\HiCAD.Modifiers.dll ^
  /reference:C:\HiCAD\exe\API\HiCAD.IO.dll ^
  McpSidecarScript.cs

if errorlevel 1 (
    echo.
    echo ============================================================
    echo COMPILATION FAILED
    echo ============================================================
    exit /b 1
) else (
    echo.
    echo ============================================================
    echo COMPILATION SUCCESSFUL
    echo ============================================================
    dir McpSidecarScript.dll
    echo.
    echo Now deploying to C:\HiCAD\Script\Utilities\...
    copy McpSidecarScript.dll C:\HiCAD\Script\Utilities\McpSidecarScript.dll
    if errorlevel 1 (
        echo DEPLOYMENT FAILED
        exit /b 1
    ) else (
        echo DEPLOYMENT SUCCESSFUL
        dir C:\HiCAD\Script\Utilities\McpSidecarScript.dll
        exit /b 0
    )
)
