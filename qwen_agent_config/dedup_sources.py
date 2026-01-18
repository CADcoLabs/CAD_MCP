"""
Deduplication utility for NotebookLM exported sources

Removes duplicate HTML files based on content hash (SHA256) to prevent
duplicate embeddings from polluting the RAG database.

Usage:
    python dedup_sources.py --sources-dir "rag_data/official_docs/NotebookLM_Export/Sources"

Output:
    - Moves duplicate files to DELETED/ folder
    - Creates dedup_report.txt with statistics
"""

import os
import sys
import hashlib
import shutil
import json
from pathlib import Path
from typing import Dict, List, Tuple
from collections import defaultdict

PROJECT_ROOT = Path(__file__).parent.parent
DELETED_DIR = PROJECT_ROOT / "DELETED" / "duplicates"


def calculate_file_hash(file_path: Path) -> str:
    """Calculate SHA256 hash of file content"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        # Read in chunks to handle large files
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def find_duplicates(sources_dir: Path) -> Dict[str, List[Path]]:
    """
    Find duplicate HTML files by content hash

    Returns:
        Dict mapping hash -> list of file paths with that hash
    """
    print(f"\n[SCANNING] Scanning for duplicates in {sources_dir}")

    hash_to_files: Dict[str, List[Path]] = defaultdict(list)
    html_files = list(sources_dir.glob("*.html"))

    print(f"Found {len(html_files)} HTML files")

    for i, html_file in enumerate(html_files, 1):
        if i % 50 == 0:
            print(f"  Processed {i}/{len(html_files)} files...")

        file_hash = calculate_file_hash(html_file)
        hash_to_files[file_hash].append(html_file)

    # Filter to only hashes with duplicates
    duplicates = {h: files for h, files in hash_to_files.items() if len(files) > 1}

    return duplicates


def identify_low_value_content(file_path: Path) -> Tuple[bool, str]:
    """
    Check if file contains low-value content (navigation, empty pages, etc.)

    Returns:
        (is_low_value, reason)
    """
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read(2000)  # Read first 2KB

        # Check file size
        file_size = file_path.stat().st_size
        if file_size < 1000:  # Less than 1KB
            return True, "File too small (<1KB)"

        # Check for navigation-only content
        nav_indicators = [
            "Skip To Main ContentAccountSettingsLogout",
            "Your search for   returned   result(s)",
            "Submit Search   Home",
            "All Files",
            "Create Profile   Email Notifications",
        ]
        if any(indicator in content for indicator in nav_indicators):
            return True, "Navigation/template page only"

        # Check for mostly whitespace
        if len(content.strip()) < 100:
            return True, "Nearly empty content"

        return False, "OK"

    except Exception as e:
        return False, f"Error checking: {e}"


def move_to_deleted(file_path: Path, reason: str) -> None:
    """Move file and its JSON metadata to DELETED folder"""
    DELETED_DIR.mkdir(parents=True, exist_ok=True)

    # Move HTML file
    dest_html = DELETED_DIR / file_path.name
    shutil.move(str(file_path), str(dest_html))

    # Move associated JSON file if exists
    json_file = file_path.with_suffix(".json")
    if json_file.exists():
        dest_json = DELETED_DIR / json_file.name
        shutil.move(str(json_file), str(dest_json))

    # Also check for "metadata.json" pattern
    metadata_file = file_path.parent / f"{file_path.stem} metadata.json"
    if metadata_file.exists():
        dest_metadata = DELETED_DIR / metadata_file.name
        shutil.move(str(metadata_file), str(dest_metadata))


def deduplicate(sources_dir: Path, dry_run: bool = False) -> Dict:
    """
    Remove duplicate files, keeping the first occurrence

    Args:
        sources_dir: Directory containing HTML source files
        dry_run: If True, only report what would be deleted

    Returns:
        Statistics dictionary
    """
    sources_dir = Path(sources_dir)

    if not sources_dir.exists():
        print(f"[ERROR] Error: {sources_dir} does not exist")
        sys.exit(1)

    # Find duplicates by content hash
    duplicates = find_duplicates(sources_dir)

    stats = {
        "total_html_files": len(list(sources_dir.glob("*.html"))),
        "unique_content_hashes": 0,
        "duplicate_groups": len(duplicates),
        "files_to_delete": 0,
        "low_value_files": 0,
        "kept_files": 0,
        "duplicate_details": [],
    }

    # Process duplicates
    for file_hash, file_list in duplicates.items():
        # Keep first file, delete the rest
        keep_file = file_list[0]
        delete_files = file_list[1:]

        stats["duplicate_details"].append(
            {
                "hash": file_hash[:16],
                "count": len(file_list),
                "kept": keep_file.name,
                "deleted": [f.name for f in delete_files],
            }
        )

        for dup_file in delete_files:
            stats["files_to_delete"] += 1
            if not dry_run:
                move_to_deleted(dup_file, f"Duplicate of {keep_file.name}")
                print(f"  [DELETED] Deleted duplicate: {dup_file.name}")

    # Check remaining files for low-value content
    print(f"\n[CHECKING] Checking for low-value content...")
    remaining_files = list(sources_dir.glob("*.html"))

    for html_file in remaining_files:
        is_low_value, reason = identify_low_value_content(html_file)
        if is_low_value:
            stats["low_value_files"] += 1
            if not dry_run:
                move_to_deleted(html_file, reason)
                print(f"  [REMOVED] Removed low-value: {html_file.name} ({reason})")

    # Calculate final stats
    stats["kept_files"] = len(list(sources_dir.glob("*.html")))
    stats["unique_content_hashes"] = (
        stats["total_html_files"] - stats["files_to_delete"]
    )

    return stats


def generate_report(stats: Dict, output_path: Path) -> None:
    """Generate deduplication report"""
    report = f"""# Deduplication Report
Generated: {Path.cwd()}

## Summary
- Total HTML files scanned: {stats["total_html_files"]}
- Duplicate groups found: {stats["duplicate_groups"]}
- Files deleted (duplicates): {stats["files_to_delete"]}
- Low-value files removed: {stats["low_value_files"]}
- Unique files kept: {stats["kept_files"]}

## Duplicate Details
"""

    for detail in stats["duplicate_details"]:
        report += f"\n### Group (hash: {detail['hash']}...)\n"
        report += f"- **Kept**: {detail['kept']}\n"
        report += f"- **Deleted**: {detail['count'] - 1} duplicates\n"
        for deleted_file in detail["deleted"][:5]:  # Show first 5
            report += f"  - {deleted_file}\n"
        if len(detail["deleted"]) > 5:
            report += f"  - ... and {len(detail['deleted']) - 5} more\n"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"\n[REPORT] Report saved to: {output_path}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Deduplicate NotebookLM source files")
    parser.add_argument(
        "--sources-dir",
        type=Path,
        default=PROJECT_ROOT
        / "rag_data"
        / "official_docs"
        / "NotebookLM_Export"
        / "Sources",
        help="Directory containing HTML source files",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report what would be deleted without actually deleting",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=PROJECT_ROOT / "rag_data" / "dedup_report.txt",
        help="Path to save deduplication report",
    )

    args = parser.parse_args()

    print("=" * 60)
    print("  HiCAD RAG Source Deduplication")
    print("=" * 60)

    if args.dry_run:
        print("\n[WARN] DRY RUN MODE - No files will be deleted\n")

    stats = deduplicate(args.sources_dir, dry_run=args.dry_run)

    print("\n" + "=" * 60)
    print("  Deduplication Complete")
    print("=" * 60)
    print(f"[OK] Kept: {stats['kept_files']} unique files")
    print(f"[DELETED] Deleted: {stats['files_to_delete']} duplicate files")
    print(f"[REMOVED] Removed: {stats['low_value_files']} low-value files")

    if not args.dry_run:
        generate_report(stats, args.report)
        print(f"\n[INFO] Deleted files moved to: {DELETED_DIR}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
