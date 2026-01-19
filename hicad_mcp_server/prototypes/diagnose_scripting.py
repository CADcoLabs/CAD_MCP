"""
Diagnostic script for ISD.Scripting.ScriptBase behavior with pythonnet.
"""

import os
import sys
import clr
import importlib


def main() -> int:
    hicad_exe_path = r"C:\HiCAD\exe"
    hicad_api_path = r"C:\HiCAD\exe\API"
    dll_paths = [hicad_exe_path, hicad_api_path]

    path_entries = os.environ.get("PATH", "").split(os.pathsep)
    for dll_path in dll_paths:
        if dll_path not in path_entries:
            path_entries.insert(0, dll_path)
    os.environ["PATH"] = os.pathsep.join(path_entries)

    if hasattr(os, "add_dll_directory"):
        for dll_path in dll_paths:
            try:
                os.add_dll_directory(dll_path)
            except Exception as exc:
                print(f"Failed to add DLL directory {dll_path}: {exc}")
    for dll_path in dll_paths:
        if dll_path not in sys.path:
            sys.path.append(dll_path)

    print("Loading ISD.Scripting...")
    clr.AddReference("ISD.Scripting")
    from ISD.Scripting import ScriptBase  # noqa: PLC0415

    print(f"ScriptBase type: {type(ScriptBase)}")
    public_attrs = [attr for attr in dir(ScriptBase) if not attr.startswith("_")]
    print(f"ScriptBase public attrs (sample): {public_attrs[:15]}")

    for attr_name in ("BaseContext", "HasContext", "InitContext", "DisposeContext"):
        try:
            value = getattr(ScriptBase, attr_name)
            print(f"ScriptBase.{attr_name}: {value}")
        except Exception as exc:
            print(f"ScriptBase.{attr_name} access error: {exc}")

    try:
        instance = ScriptBase()
        print(f"ScriptBase() instance created: {instance}")
        print(f"Instance attrs (sample): {[a for a in dir(instance) if not a.startswith('_')][:10]}")
    except Exception as exc:
        print(f"ScriptBase() instantiation error: {exc}")

    for attr_name in ("Current", "Instance", "GetInstance", "GetCurrent", "Initialize"):
        if hasattr(ScriptBase, attr_name):
            print(f"Found ScriptBase.{attr_name}")

    try:
        clr.AddReference("ISD.CAD.Contexts")
        contexts_module = importlib.import_module("ISD.CAD.Contexts")
        for context_name in ("UnconstrainedContext", "DrawingContext", "PartContext"):
            context_cls = getattr(contexts_module, context_name, None)
            if context_cls is None:
                continue
            try:
                context = context_cls()
                print(f"Created {context_name}: {context}")
                if hasattr(ScriptBase, "InitContext"):
                    ScriptBase.InitContext(context)
                    print(f"InitContext succeeded with {context_name}")
                break
            except Exception as exc:
                print(f"Failed to create/init {context_name}: {exc}")
    except Exception as exc:
        print(f"Context diagnostics skipped: {exc}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
