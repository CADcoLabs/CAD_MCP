"""Validate generated HiCAD API schema data against Draft 7 schema."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List

from jsonschema import Draft7Validator


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate schema output files.")
    parser.add_argument(
        "--schema",
        default=r"hicad_mcp_server\\schema_generator\\api_schema_data_schema.json",
        help="Path to data schema definition",
    )
    parser.add_argument(
        "--data-dir",
        default=r"rag_data\\api_schemas",
        help="Directory containing generated schema files",
    )
    args = parser.parse_args()

    schema_path = Path(args.schema)
    data_dir = Path(args.data_dir)

    schema = json.loads(schema_path.read_text(encoding="ascii"))
    validator = Draft7Validator(schema)

    errors: List[str] = []
    files = sorted(data_dir.glob("*.json"))
    for path in files:
        if path.name == "schema_generation_summary.json":
            continue
        data = json.loads(path.read_text(encoding="ascii"))
        file_errors = [e for e in validator.iter_errors(data)]
        if file_errors:
            for error in file_errors:
                errors.append(f"{path.name}: {error.message}")

    if errors:
        print("Validation failed:")
        for error in errors:
            print(f"- {error}")
        return 2

    print(f"Validated {len(files) - 1} schema files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
