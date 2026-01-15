"""HiCAD API schema extraction using pythonnet reflection."""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple
import xml.etree.ElementTree as ET

import clr
import System
from System import Array
from System.Reflection import BindingFlags, ReflectionTypeLoadException


PRIORITY_NAMESPACES = [
    "ISD.Scripting",
    "ISD.CAD.Creators",
    "ISD.CAD.Contexts",
    "ISD.CAD.Data",
    "ISD.CAD.Bridge.Helios",
    "ISD.CAD.IO",
    "ISD.CAD.Interface",
]


DEFAULT_DLLS = [
    "HiCAD.Data.dll",
    "HiCAD.Interface.dll",
    "ISD.BaseTypes.dll",
    "ISD.CAD.Base.dll",
    "ISD.CAD.Contexts.dll",
    "ISD.CAD.Creators.dll",
    "ISD.CAD.Data.dll",
    "ISD.CAD.Interface.dll",
    "ISD.CAD.IO.dll",
    "ISD.CAD.Modifiers.dll",
    "ISD.CAD.PartSrv.dll",
    "ISD.Core.API.dll",
    "ISD.Math.dll",
    "ISD.Scripting.dll",
    "ISD.Utilities.dll",
    "ISD.CAD.Bridge.Helios.dll",
    "Helios.API.dll",
]


def _text_content(elem: Optional[ET.Element]) -> str:
    if elem is None:
        return ""
    text = " ".join(" ".join(elem.itertext()).split())
    return text.strip()


def load_xml_docs(xml_path: Path) -> Dict[str, Dict[str, Any]]:
    if not xml_path.exists():
        return {}

    try:
        tree = ET.parse(xml_path)
    except ET.ParseError:
        return {}

    root = tree.getroot()
    members = root.find("members")
    if members is None:
        return {}

    doc_map: Dict[str, Dict[str, Any]] = {}
    for member in members.findall("member"):
        name = member.attrib.get("name")
        if not name:
            continue

        params: Dict[str, str] = {}
        for param in member.findall("param"):
            param_name = param.attrib.get("name")
            if param_name:
                params[param_name] = _text_content(param)

        doc_map[name] = {
            "summary": _text_content(member.find("summary")),
            "remarks": _text_content(member.find("remarks")),
            "returns": _text_content(member.find("returns")),
            "value": _text_content(member.find("value")),
            "example": _text_content(member.find("example")),
            "params": params,
        }

    return doc_map


def format_doc_type_def(type_obj: System.Type) -> str:
    full_name = type_obj.FullName or type_obj.Name
    return full_name.replace("+", ".")


def format_doc_type(type_obj: System.Type) -> str:
    if type_obj.IsByRef:
        return f"{format_doc_type(type_obj.GetElementType())}@"
    if type_obj.IsPointer:
        return f"{format_doc_type(type_obj.GetElementType())}*"
    if type_obj.IsArray:
        rank = type_obj.GetArrayRank()
        commas = "," * (rank - 1)
        return f"{format_doc_type(type_obj.GetElementType())}[{commas}]"
    if type_obj.IsGenericParameter:
        if type_obj.DeclaringMethod is not None:
            return f"``{type_obj.GenericParameterPosition}"
        return f"`{type_obj.GenericParameterPosition}"
    if type_obj.IsGenericType:
        generic_def = type_obj.GetGenericTypeDefinition()
        base_name = generic_def.FullName or generic_def.Name
        base_name = base_name.replace("+", ".").split("`")[0]
        args = ",".join(format_doc_type(arg) for arg in type_obj.GetGenericArguments())
        return f"{base_name}{{{args}}}"
    full_name = type_obj.FullName or type_obj.Name
    return full_name.replace("+", ".")


def doc_id_for_type(type_obj: System.Type) -> str:
    return f"T:{format_doc_type_def(type_obj)}"


def doc_id_for_method(method_info: System.Reflection.MethodBase) -> str:
    type_name = format_doc_type_def(method_info.DeclaringType)
    name = method_info.Name
    if name == ".ctor":
        name = "#ctor"
    elif name == ".cctor":
        name = "#cctor"
    if method_info.IsGenericMethodDefinition:
        name = f"{name}``{len(method_info.GetGenericArguments())}"
    params = list(method_info.GetParameters())
    param_sig = ""
    if params:
        param_sig = "(" + ",".join(format_doc_type(p.ParameterType) for p in params) + ")"
    return f"M:{type_name}.{name}{param_sig}"


def doc_id_for_property(prop_info: System.Reflection.PropertyInfo) -> str:
    type_name = format_doc_type_def(prop_info.DeclaringType)
    return f"P:{type_name}.{prop_info.Name}"


def doc_id_for_event(event_info: System.Reflection.EventInfo) -> str:
    type_name = format_doc_type_def(event_info.DeclaringType)
    return f"E:{type_name}.{event_info.Name}"


def friendly_type_name(type_obj: System.Type) -> str:
    if type_obj.IsByRef:
        return f"{friendly_type_name(type_obj.GetElementType())}&"
    if type_obj.IsPointer:
        return f"{friendly_type_name(type_obj.GetElementType())}*"
    if type_obj.IsArray:
        rank = type_obj.GetArrayRank()
        commas = "," * (rank - 1)
        return f"{friendly_type_name(type_obj.GetElementType())}[{commas}]"
    if type_obj.IsGenericParameter:
        return type_obj.Name
    if type_obj.IsGenericType:
        generic_def = type_obj.GetGenericTypeDefinition()
        base_name = generic_def.FullName or generic_def.Name
        base_name = base_name.replace("+", ".").split("`")[0]
        args = ", ".join(friendly_type_name(arg) for arg in type_obj.GetGenericArguments())
        return f"{base_name}<{args}>"
    full_name = type_obj.FullName or type_obj.Name
    return full_name.replace("+", ".")


def is_priority_namespace(ns: Optional[str]) -> bool:
    if not ns:
        return False
    return any(ns == p or ns.startswith(f"{p}.") for p in PRIORITY_NAMESPACES)


def enum_values(type_obj: System.Type) -> List[Dict[str, Any]]:
    names = System.Enum.GetNames(type_obj)
    values = System.Enum.GetValues(type_obj)
    items: List[Dict[str, Any]] = []
    for name, value in zip(names, values):
        items.append({"name": str(name), "value": int(value)})
    return items


def serialize_default_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, System.Enum):
        return str(value)
    if isinstance(value, System.Type):
        return value.FullName
    if hasattr(value, "ToString"):
        return value.ToString()
    return str(value)


def safe_default_value(param: System.Reflection.ParameterInfo) -> Any:
    if not param.IsOptional:
        return None
    try:
        return serialize_default_value(param.DefaultValue)
    except Exception:  # noqa: BLE001
        return None


def collect_enum_types(types: Iterable[System.Type]) -> List[str]:
    enum_names = set()
    for t in types:
        if t is None:
            continue
        if t.IsEnum:
            enum_names.add(friendly_type_name(t))
        elif t.IsByRef or t.IsArray or t.IsPointer:
            elem = t.GetElementType()
            if elem is not None and elem.IsEnum:
                enum_names.add(friendly_type_name(elem))
        elif t.IsGenericType:
            for arg in t.GetGenericArguments():
                if arg.IsEnum:
                    enum_names.add(friendly_type_name(arg))
    return sorted(enum_names)


def method_to_dict(method_info: System.Reflection.MethodInfo, doc_map: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    doc = doc_map.get(doc_id_for_method(method_info), {})
    params = []
    for param in method_info.GetParameters():
        param_name = param.Name or ""
        params.append(
            {
                "name": param_name,
                "type": friendly_type_name(param.ParameterType),
                "is_optional": bool(param.IsOptional),
                "default": safe_default_value(param),
                "is_out": bool(param.IsOut),
                "is_ref": bool(param.ParameterType.IsByRef and not param.IsOut),
                "is_params": bool(param.IsDefined(System.ParamArrayAttribute, False)),
                "doc": doc.get("params", {}).get(param_name, ""),
            }
        )

    return {
        "name": method_info.Name,
        "return_type": friendly_type_name(method_info.ReturnType),
        "is_static": bool(method_info.IsStatic),
        "is_generic": bool(method_info.IsGenericMethodDefinition),
        "generic_args": [arg.Name for arg in method_info.GetGenericArguments()],
        "parameters": params,
        "summary": doc.get("summary", ""),
        "remarks": doc.get("remarks", ""),
        "returns": doc.get("returns", ""),
    }


def constructor_to_dict(ctor_info: System.Reflection.ConstructorInfo, doc_map: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    doc = doc_map.get(doc_id_for_method(ctor_info), {})
    params = []
    for param in ctor_info.GetParameters():
        param_name = param.Name or ""
        params.append(
            {
                "name": param_name,
                "type": friendly_type_name(param.ParameterType),
                "is_optional": bool(param.IsOptional),
                "default": safe_default_value(param),
                "is_out": bool(param.IsOut),
                "is_ref": bool(param.ParameterType.IsByRef and not param.IsOut),
                "is_params": bool(param.IsDefined(System.ParamArrayAttribute, False)),
                "doc": doc.get("params", {}).get(param_name, ""),
            }
        )

    return {
        "parameters": params,
        "summary": doc.get("summary", ""),
        "remarks": doc.get("remarks", ""),
    }


def property_to_dict(prop_info: System.Reflection.PropertyInfo, doc_map: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    getter = prop_info.GetGetMethod(True)
    setter = prop_info.GetSetMethod(True)
    doc = doc_map.get(doc_id_for_property(prop_info), {})
    return {
        "name": prop_info.Name,
        "type": friendly_type_name(prop_info.PropertyType),
        "has_getter": getter is not None,
        "has_setter": setter is not None,
        "getter_public": bool(getter and getter.IsPublic),
        "setter_public": bool(setter and setter.IsPublic),
        "is_static": bool((getter or setter) and (getter or setter).IsStatic),
        "summary": doc.get("summary", ""),
        "remarks": doc.get("remarks", ""),
        "value": doc.get("value", ""),
    }


def event_to_dict(event_info: System.Reflection.EventInfo, doc_map: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    doc = doc_map.get(doc_id_for_event(event_info), {})
    return {
        "name": event_info.Name,
        "handler_type": friendly_type_name(event_info.EventHandlerType),
        "summary": doc.get("summary", ""),
        "remarks": doc.get("remarks", ""),
    }


def type_to_dict(type_obj: System.Type, doc_map: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    type_doc = doc_map.get(doc_id_for_type(type_obj), {})
    methods = [
        method_to_dict(m, doc_map)
        for m in type_obj.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static)
    ]
    constructors = [
        constructor_to_dict(c, doc_map)
        for c in type_obj.GetConstructors(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static)
    ]
    properties = [
        property_to_dict(p, doc_map)
        for p in type_obj.GetProperties(
            BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly
        )
    ]
    events = [
        event_to_dict(e, doc_map)
        for e in type_obj.GetEvents(
            BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly
        )
    ]

    referenced_types: List[System.Type] = []
    referenced_types.extend([m.ReturnType for m in type_obj.GetMethods()])
    for m in type_obj.GetMethods():
        referenced_types.extend([p.ParameterType for p in m.GetParameters()])
    referenced_types.extend([p.PropertyType for p in type_obj.GetProperties()])

    return {
        "name": type_obj.Name,
        "full_name": format_doc_type_def(type_obj),
        "namespace": type_obj.Namespace or "",
        "kind": "enum" if type_obj.IsEnum else "interface" if type_obj.IsInterface else "struct" if type_obj.IsValueType else "class",
        "is_public": bool(type_obj.IsPublic or type_obj.IsNestedPublic),
        "is_abstract": bool(type_obj.IsAbstract),
        "is_sealed": bool(type_obj.IsSealed),
        "base_type": friendly_type_name(type_obj.BaseType) if type_obj.BaseType else "",
        "interfaces": [friendly_type_name(i) for i in type_obj.GetInterfaces()],
        "summary": type_doc.get("summary", ""),
        "remarks": type_doc.get("remarks", ""),
        "methods": methods,
        "constructors": constructors,
        "properties": properties,
        "events": events,
        "enum_values": enum_values(type_obj) if type_obj.IsEnum else [],
        "referenced_enums": collect_enum_types(referenced_types),
        "is_priority_namespace": is_priority_namespace(type_obj.Namespace),
    }


def build_schema_for_assembly(assembly_path: Path, output_dir: Path) -> Tuple[Optional[Path], Dict[str, Any]]:
    asm = System.Reflection.Assembly.LoadFrom(str(assembly_path))

    xml_doc = None
    if assembly_path.suffix.lower() == ".dll":
        xml_path = assembly_path.with_suffix(".xml")
        if not xml_path.exists():
            xml_path = Path(str(assembly_path.with_suffix(".XML")))
        if xml_path.exists():
            xml_doc = xml_path

    doc_map = load_xml_docs(xml_doc) if xml_doc else {}

    type_load_errors: List[str] = []
    try:
        types = [t for t in asm.GetExportedTypes()]
    except ReflectionTypeLoadException as exc:
        types = [t for t in exc.Types if t is not None]
        type_load_errors = [str(err) for err in exc.LoaderExceptions if err is not None]
    classes = [type_to_dict(t, doc_map) for t in types]

    namespaces = sorted({t.Namespace or "" for t in types})

    stats = {
        "types_total": len(types),
        "classes_total": len([t for t in types if t.IsClass]),
        "interfaces_total": len([t for t in types if t.IsInterface]),
        "enums_total": len([t for t in types if t.IsEnum]),
        "structs_total": len([t for t in types if t.IsValueType and not t.IsEnum]),
        "methods_total": sum(len(c["methods"]) for c in classes),
        "properties_total": sum(len(c["properties"]) for c in classes),
        "events_total": sum(len(c["events"]) for c in classes),
    }

    schema = {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "assembly": {
            "name": asm.GetName().Name,
            "full_name": asm.FullName,
            "path": str(assembly_path),
        },
        "xml_doc_path": str(xml_doc) if xml_doc else "",
        "namespaces": namespaces,
        "classes": classes,
        "statistics": stats,
        "type_load_errors": type_load_errors,
    }

    output_path = output_dir / f"{assembly_path.stem}.json"
    with output_path.open("w", encoding="ascii") as handle:
        json.dump(schema, handle, indent=2, ensure_ascii=True)

    return output_path, stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract HiCAD API schemas via reflection.")
    parser.add_argument("--api-dir", default=r"C:\\HiCAD\\exe\\API", help="HiCAD API directory")
    parser.add_argument("--exe-dir", default=r"C:\\HiCAD\\exe", help="HiCAD base exe directory")
    parser.add_argument("--output-dir", default=r"rag_data\\api_schemas", help="Output directory")
    parser.add_argument("--dll", action="append", default=[], help="Override DLL list (repeatable)")
    args = parser.parse_args()

    api_dir = Path(args.api_dir)
    exe_dir = Path(args.exe_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    dlls = args.dll if args.dll else DEFAULT_DLLS

    errors: List[str] = []
    summary: Dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "assemblies": [],
        "errors": errors,
    }

    os.environ.setdefault("PATH", os.environ.get("PATH", ""))
    os.environ["PATH"] = f"{api_dir};{exe_dir};" + os.environ["PATH"]

    def resolve_assembly(sender: Any, args: Any) -> Any:
        requested = args.Name.split(",")[0] + ".dll"
        for directory in (api_dir, exe_dir):
            candidate = directory / requested
            if candidate.exists():
                return System.Reflection.Assembly.LoadFrom(str(candidate))
        return None

    System.AppDomain.CurrentDomain.AssemblyResolve += resolve_assembly

    for dll_name in dlls:
        assembly_path = api_dir / dll_name
        if not assembly_path.exists():
            assembly_path = exe_dir / dll_name
        if not assembly_path.exists():
            errors.append(f"Missing DLL: {dll_name}")
            continue
        try:
            output_path, stats = build_schema_for_assembly(assembly_path, output_dir)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Failed to load {dll_name}: {exc}")
            continue

        summary["assemblies"].append(
            {
                "name": dll_name,
                "path": str(assembly_path),
                "schema_path": str(output_path),
                "statistics": stats,
            }
        )

    summary_path = output_dir / "schema_generation_summary.json"
    with summary_path.open("w", encoding="ascii") as handle:
        json.dump(summary, handle, indent=2, ensure_ascii=True)

    print(json.dumps(summary, indent=2))
    return 0 if not errors else 2


if __name__ == "__main__":
    raise SystemExit(main())
