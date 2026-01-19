"""
Reflection helper to verify which HiCAD/ISD assemblies and surface types are available.

Key goals:
- Confirm whether Scene/Context-related types exist (SceneManager, ActiveScene property holders, etc.).
- Confirm add-in / app entry points (IHiCADAddin, HiCADApp, Application).
"""

import os
import sys
import clr
import System
from System.Reflection import Assembly

hicad_api_path = r"C:\HiCAD\exe\API"
if hicad_api_path not in sys.path:
    print("Adding HiCAD API path to sys.path...")
    sys.path.append(hicad_api_path)

hicad_exe_path = r"C:\HiCAD\exe"
for path_candidate in (hicad_exe_path, hicad_api_path):
    if path_candidate and path_candidate not in os.environ.get("PATH", "").split(os.pathsep):
        os.environ["PATH"] = path_candidate + os.pathsep + os.environ.get("PATH", "")
    if hasattr(os, "add_dll_directory"):
        try:
            os.add_dll_directory(path_candidate)
        except Exception as dll_err:
            print(f"Warning: could not add DLL directory {path_candidate}: {dll_err}")

# Assemblies to load and inspect
assemblies_to_inspect = [
    "ISD.Scripting",
    "ISD.CAD.Contexts",
    "ISD.CAD.Data",
    "ISD.CAD.Creators",
    "ISD.CAD.IO",
    "HiCAD.Contexts",
    "HiCAD.Data",
    "HiCAD.Creators",
    "HiCAD.IO",
    "HiCAD.Scripting",
]

# Type/name probes we care about
type_keywords = [
    "SceneManager",
    "Scene",
    "Context",
    "UnconstrainedContext",
    "ActiveScene",
    "HiCADApp",
    "Application",
    "IHiCADAddin",
    "Addin",
]


def get_loaded_assembly(name: str):
    """Try to resolve an assembly reference after clr.AddReference."""
    asm = Assembly.LoadWithPartialName(name)
    if asm is not None:
        return asm

    import System

    for candidate in System.AppDomain.CurrentDomain.GetAssemblies():
        if candidate.FullName.startswith(name):
            return candidate
    return None


for assembly_name in assemblies_to_inspect:
    print(f"\n=== Inspecting {assembly_name} ===")
    try:
        clr.AddReference(assembly_name)
    except Exception as e:
        print(f"Failed to load {assembly_name}: {e}")
        continue

    assembly = get_loaded_assembly(assembly_name)
    if assembly is None:
        print(f"Could not get assembly reference for {assembly_name}")
        continue

    try:
        types = assembly.GetTypes()
    except System.Reflection.ReflectionTypeLoadException as e:
        loader_errors = [str(le) for le in e.LoaderExceptions if le]
        print(
            f"Type load failure in {assembly_name}: "
            f"{len(loader_errors)} loader errors, continuing with partial types"
        )
        if loader_errors:
            for msg in loader_errors[:5]:
                print(f"    LoaderError: {msg}")
            if len(loader_errors) > 5:
                print(f"    ... and {len(loader_errors) - 5} more")
        types = [t for t in e.Types if t is not None]

    public_types = []
    for t in types:
        try:
            if t is not None and not t.IsNested:
                public_types.append(t)
        except Exception as nested_err:
            print(f"    Skipping type due to IsNested error: {nested_err}")
    print(f"Found {len(types)} types ({len(public_types)} public) in {assembly_name}")

    # Sample a few public types to confirm load health
    for t in public_types[:8]:
        print(f"  {t.FullName}")
    if len(public_types) > 8:
        print(f"  ... and {len(public_types) - 8} more")

    # Probe for keyword matches
    matches = [
        t.FullName for t in public_types if any(k in t.Name for k in type_keywords)
    ]
    if matches:
        print("  Keyword type hits:")
        for m in matches[:20]:
            print(f"    {m}")
        if len(matches) > 20:
            print(f"    ... and {len(matches) - 20} more")

    # Probe for types that expose an ActiveScene property
    active_scene_types = []
    for t in public_types:
        try:
            if t.GetProperty("ActiveScene") is not None:
                active_scene_types.append(t.FullName)
        except Exception:
            continue
    if active_scene_types:
        print("  Types exposing ActiveScene property:")
        for m in active_scene_types[:20]:
            print(f"    {m}")
        if len(active_scene_types) > 20:
            print(f"    ... and {len(active_scene_types) - 20} more")

    # Probe for entry-point-ish types
    for probe in ("IHiCADAddin", "HiCADApp", "Application"):
        probe_hits = [t.FullName for t in public_types if t.Name == probe]
        if probe_hits:
            print(f"  Found {probe}: {probe_hits}")
