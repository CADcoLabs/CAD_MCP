@echo off
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /target:library /out:McpSidecarScript.dll ^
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
