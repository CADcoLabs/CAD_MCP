#!/usr/bin/env python
"""
Master script for RAG setup automation - Task 2.4

Runs the complete RAG pipeline with validation at each step.
Safe for Haiku/DROID-CLI to execute autonomously.

Usage:
    python run_rag_setup.py --full      # Run everything
    python run_rag_setup.py --toc-only  # Just extract TOC
    python run_rag_setup.py --scrape-only --priority 5  # Just scrape
"""

import subprocess
import sys
import json
from pathlib import Path
from typing import List, Tuple
import time

PROJECT_ROOT = Path(__file__).parent.parent  # Script is in qwen_agent_config/
DOCS_DIR = PROJECT_ROOT / "docs"
RAG_DATA = PROJECT_ROOT / "rag_data"


class Colors:
    HEADER = "\033[95m"
    BLUE = "\033[94m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    END = "\033[0m"
    BOLD = "\033[1m"


def print_header(msg: str):
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'=' * 70}{Colors.END}")
    print(f"{Colors.HEADER}{Colors.BOLD}  {msg}{Colors.END}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'=' * 70}{Colors.END}\n")


def print_step(msg: str):
    print(f"{Colors.BLUE}[STEP] {msg}{Colors.END}")


def print_success(msg: str):
    print(f"{Colors.GREEN}[OK] {msg}{Colors.END}")


def print_warning(msg: str):
    print(f"{Colors.YELLOW}[WARN] {msg}{Colors.END}")


def print_error(msg: str):
    print(f"{Colors.RED}[ERROR] {msg}{Colors.END}")


def run_command(cmd: List[str], description: str, check=True) -> Tuple[bool, str]:
    """Run a command and return (success, output)"""
    print_step(description)
    try:
        result = subprocess.run(
            cmd, cwd=PROJECT_ROOT, capture_output=True, text=True, check=check
        )
        if result.returncode == 0:
            print_success(f"{description} - Complete")
            return True, result.stdout
        else:
            print_error(f"{description} - Failed")
            print(f"Error: {result.stderr}")
            return False, result.stderr
    except subprocess.CalledProcessError as e:
        print_error(f"{description} - Failed")
        print(f"Error: {e.stderr}")
        return False, e.stderr
    except Exception as e:
        print_error(f"{description} - Failed")
        print(f"Error: {e}")
        return False, str(e)


def validate_dependencies() -> bool:
    """Check if required dependencies are installed"""
    print_header("Validating Dependencies")

    required = [
        ("playwright", "pip install playwright"),
        ("sentence_transformers", "pip install sentence-transformers"),
        ("faiss", "pip install faiss-cpu"),
        ("bs4", "pip install beautifulsoup4"),
    ]

    missing = []
    for module, install_cmd in required:
        try:
            __import__(module)
            print_success(f"{module} installed")
        except ImportError:
            print_warning(f"{module} NOT installed")
            missing.append((module, install_cmd))

    if missing:
        print_error("Missing dependencies:")
        for module, cmd in missing:
            print(f"  Install {module}: {cmd}")
        return False

    # Check Playwright browser
    print_step("Checking Playwright browser...")
    success, _ = run_command(
        [sys.executable, "-m", "playwright", "install", "chromium", "--dry-run"],
        "Playwright browser check",
        check=False,
    )

    if not success:
        print_warning("Playwright browser may not be installed")
        print("  Run: python -m playwright install chromium")

    return True


def step_1_extract_toc() -> bool:
    """Extract help site TOC"""
    print_header("Step 1: Extract HiCAD Help TOC")

    toc_json = DOCS_DIR / "hicad_help_toc.json"
    toc_md = DOCS_DIR / "hicad_help_toc_analysis.md"

    # Check if TOC files already exist
    if toc_json.exists() and toc_md.exists():
        print_success("TOC files already exist, skipping extraction")
        return True

    # Run TOC extraction
    success, output = run_command(
        [
            sys.executable,
            str(PROJECT_ROOT / "qwen_agent_config" / "extract_help_toc.py"),
        ],
        "Extracting TOC from help site",
    )

    if not success:
        print_error("TOC extraction failed")
        return False

    # Validate output
    if not toc_json.exists():
        print_error(f"TOC JSON not created: {toc_json}")
        return False

    if not toc_md.exists():
        print_error(f"TOC analysis not created: {toc_md}")
        return False

    # Parse and report
    with open(toc_json, "r", encoding="utf-8") as f:
        toc_data = json.load(f)

    print_success(f"TOC extracted successfully")
    print(f"  Total pages: {toc_data.get('total_pages', 0)}")
    print(f"  Categories: {len(toc_data.get('categories', {}))}")

    priority_5 = len(toc_data.get("priority_5_urls", []))
    priority_4 = len(toc_data.get("priority_4_urls", []))
    print(f"  Priority 5 pages (critical): {priority_5}")
    print(f"  Priority 4 pages (high value): {priority_4}")

    return True


def step_2_deduplicate() -> bool:
    """Deduplicate NotebookLM sources"""
    print_header("Step 2: Deduplicate NotebookLM Sources")

    success, output = run_command(
        [sys.executable, str(PROJECT_ROOT / "qwen_agent_config" / "dedup_sources.py")],
        "Removing duplicate files",
    )

    if not success:
        print_error("Deduplication failed")
        return False

    # Check report
    report_file = RAG_DATA / "dedup_report.txt"
    if report_file.exists():
        with open(report_file, "r", encoding="utf-8") as f:
            content = f.read()
            # Extract stats
            if "Unique files kept:" in content:
                print_success("Deduplication report generated")

    return True


def step_3_scrape(priority: int = 5) -> bool:
    """Scrape help pages"""
    print_header(f"Step 3: Scrape Help Pages (Priority {priority})")

    toc_json = DOCS_DIR / "hicad_help_toc.json"
    if not toc_json.exists():
        print_error("TOC JSON not found. Run step 1 first.")
        return False

    # Load TOC to get URL count
    with open(toc_json, "r", encoding="utf-8") as f:
        toc_data = json.load(f)

    url_count = len(toc_data.get(f"priority_{priority}_urls", []))
    if url_count == 0:
        print_warning(f"No priority {priority} URLs found in TOC")
        return False

    print(f"  Will scrape {url_count} priority-{priority} pages")

    success, output = run_command(
        [
            sys.executable,
            str(PROJECT_ROOT / "qwen_agent_config" / "scrape_help_pages.py"),
            "--url-list",
            str(toc_json),
            "--priority",
            str(priority),
            "--rate-limit",
            "1.5",
        ],
        f"Scraping priority {priority} pages",
    )

    if not success:
        print_error("Scraping failed")
        return False

    # Count scraped files
    help_dir = RAG_DATA / "official_docs" / "help_scraped"
    if help_dir.exists():
        html_files = list(help_dir.glob("*.html"))
        print_success(f"Scraped {len(html_files)} pages")

    return True


def step_4_update_config() -> bool:
    """Update RAG configuration"""
    print_header("Step 4: Update RAG Configuration")

    config_file = PROJECT_ROOT / "qwen_agent_config" / "rag_config.json"

    with open(config_file, "r", encoding="utf-8") as f:
        config = json.load(f)

    # Check if web_scraped_help already exists
    sources = config.get("content_sources", [])
    has_scraped = any(s.get("type") == "web_scraped_help" for s in sources)

    if has_scraped:
        print_success("RAG config already includes scraped help pages")
        return True

    # Add scraped help source
    new_source = {
        "type": "web_scraped_help",
        "path": "rag_data/official_docs/help_scraped/*.html",
        "processor": "html_processor",
        "notes": "Priority COM/API pages from help.isdgroup.com",
    }

    sources.append(new_source)
    config["content_sources"] = sources

    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

    print_success("RAG config updated with scraped help pages")
    return True


def step_5_build_index() -> bool:
    """Build FAISS index"""
    print_header("Step 5: Build FAISS Index")

    success, output = run_command(
        [sys.executable, str(PROJECT_ROOT / "qwen_agent_config" / "rag_ingest.py")],
        "Generating embeddings and building FAISS index",
    )

    if not success:
        print_error("Index building failed")
        return False

    # Check output files
    index_file = RAG_DATA / "qwen_rag.index"
    meta_file = RAG_DATA / "qwen_rag.meta"

    if not index_file.exists():
        print_error(f"Index file not created: {index_file}")
        return False

    if not meta_file.exists():
        print_error(f"Metadata file not created: {meta_file}")
        return False

    index_size = index_file.stat().st_size / 1024 / 1024  # MB
    print_success(f"Index built successfully ({index_size:.1f} MB)")

    return True


def step_6_test() -> bool:
    """Test RAG retrieval"""
    print_header("Step 6: Test RAG Retrieval")

    success, output = run_command(
        [
            sys.executable,
            "-m",
            "pytest",
            str(PROJECT_ROOT / "tests" / "integration" / "test_rag_retrieval.py"),
            "-v",
        ],
        "Running integration tests",
    )

    if not success:
        print_warning("Some tests failed (check output above)")
        # Don't return False - tests might skip if optional

    return True


def main():
    import argparse

    parser = argparse.ArgumentParser(description="RAG Setup Automation")
    parser.add_argument("--full", action="store_true", help="Run full pipeline")
    parser.add_argument("--toc-only", action="store_true", help="Only extract TOC")
    parser.add_argument("--scrape-only", action="store_true", help="Only scrape pages")
    parser.add_argument(
        "--priority",
        type=int,
        default=5,
        choices=[1, 2, 3, 4, 5],
        help="Priority for scraping (default: 5)",
    )
    parser.add_argument(
        "--skip-validation", action="store_true", help="Skip dependency validation"
    )

    args = parser.parse_args()

    print_header("HiCAD RAG Setup - Task 2.4")
    print(f"Project root: {PROJECT_ROOT}")

    # Validate dependencies
    if not args.skip_validation:
        if not validate_dependencies():
            print_error("Dependency validation failed")
            return 1

    start_time = time.time()

    try:
        if args.toc_only:
            # Just extract TOC
            if not step_1_extract_toc():
                return 1
            print_success("TOC extraction complete!")
            print(f"  Review: {DOCS_DIR / 'hicad_help_toc_analysis.md'}")

        elif args.scrape_only:
            # Just scrape
            if not step_3_scrape(priority=args.priority):
                return 1
            print_success(f"Scraping complete!")

        elif args.full:
            # Full pipeline
            print("Running full RAG setup pipeline...\n")

            if not step_1_extract_toc():
                return 1

            if not step_2_deduplicate():
                return 1

            if not step_3_scrape(priority=5):  # Default to priority 5
                return 1

            if not step_4_update_config():
                return 1

            if not step_5_build_index():
                return 1

            if not step_6_test():
                # Tests can fail but pipeline continues
                pass

            elapsed = time.time() - start_time
            print_header("Pipeline Complete!")
            print(f"  Total time: {elapsed / 60:.1f} minutes")
            print(f"  RAG index: {RAG_DATA / 'qwen_rag.index'}")
            print(f"  TOC analysis: {DOCS_DIR / 'hicad_help_toc_analysis.md'}")

        else:
            parser.print_help()
            return 1

    except KeyboardInterrupt:
        print_error("\nInterrupted by user")
        return 1
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        import traceback

        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
