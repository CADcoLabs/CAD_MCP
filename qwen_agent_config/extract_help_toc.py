"""
HiCAD Help Site - Table of Contents Extractor

Extracts the sitemap/TOC structure from HiCAD help site to help prioritize
which sections to scrape first. Identifies high-value API/COM documentation.

Usage:
    python extract_help_toc.py --output toc_analysis.md

Output:
    - Full TOC structure (hierarchical)
    - Section categorization (API, COM, FUNC, etc.)
    - Link inventory with priorities
"""

import asyncio
import json
import re
from pathlib import Path
from typing import List, Dict, Set, Optional, Tuple
from collections import defaultdict
from urllib.parse import urljoin, urlparse, urldefrag
import time

try:
    from playwright.async_api import async_playwright, Page
    from bs4 import BeautifulSoup

    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    print("⚠️  Playwright not installed. Install with: pip install playwright")
    PLAYWRIGHT_AVAILABLE = False
    async_playwright = None
    Page = None
    BeautifulSoup = None

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent


class TOCNode:
    """Represents a node in the Table of Contents tree"""

    def __init__(self, title: str, url: Optional[str] = None, level: int = 0):
        self.title = title
        self.url = url
        self.level = level
        self.children: List[TOCNode] = []
        self.category: Optional[str] = None  # API, COM, FUNC, etc.
        self.priority: int = 0  # 1-5, higher = more important

    def add_child(self, child: "TOCNode"):
        self.children.append(child)

    def to_dict(self) -> Dict:
        return {
            "title": self.title,
            "url": self.url,
            "level": self.level,
            "category": self.category,
            "priority": self.priority,
            "children": [c.to_dict() for c in self.children],
        }

    def count_descendants(self) -> int:
        """Count total number of descendant nodes"""
        return len(self.children) + sum(c.count_descendants() for c in self.children)


class HelpSiteTOCExtractor:
    """Extract and analyze HiCAD help site structure"""

    def __init__(
        self, base_url: str = "https://help.isdgroup.com/help/1033/2025/hicad/"
    ):
        self.base_url = base_url.rstrip("/")
        self.root_nodes: List[TOCNode] = []
        self.all_links: Dict[str, TOCNode] = {}  # url -> node
        self.categories: Dict[str, List[TOCNode]] = defaultdict(list)

    async def extract_toc_from_page(self, page: Page) -> List[TOCNode]:
        """
        Extract TOC from the help site's navigation structure

        Special handling for HiCAD help which uses:
        - Frameset with separate TOC and content frames
        - JavaScript navigation (javascript:void(0) links)
        - Dynamic content loading
        """
        try:
            logger.info(f"Loading help page: {self.base_url}")
            await page.goto(self.base_url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_load_state("networkidle", timeout=15000)

            # Check if page uses frames (common for old-style help systems)
            frames = page.frames
            logger.info(f"Found {len(frames)} frame(s)")

            # Strategy 1: Frameset with TOC frame
            if len(frames) > 1:
                logger.info("Detected frameset - searching for TOC frame...")
                toc_frame = None

                # Find TOC frame (usually named 'toc', 'navigation', or 'left')
                for frame in frames:
                    frame_name = frame.name.lower() if frame.name else ""
                    frame_url = frame.url.lower() if frame.url else ""

                    if any(
                        kw in frame_name or kw in frame_url
                        for kw in ["toc", "nav", "tree", "left", "sidebar"]
                    ):
                        toc_frame = frame
                        logger.info(f"Found TOC frame: {frame.name} - {frame.url}")
                        break

                if toc_frame:
                    # Extract TOC from frame
                    html = await toc_frame.content()
                    soup = BeautifulSoup(html, "html.parser")

                    # Find TOC container in frame
                    toc_container = soup.body or soup
                    logger.info("Extracting TOC from frame...")

                    # Parse TOC and click items to get actual URLs
                    nodes = await self._parse_toc_with_clicks(
                        page, toc_frame, toc_container
                    )
                    return nodes

            # Strategy 2: Single page with embedded TOC
            html = await page.content()
            soup = BeautifulSoup(html, "html.parser")

            # Look for common TOC containers
            toc_containers = [
                soup.find("nav", class_=re.compile("toc|navigation|sidebar", re.I)),
                soup.find("div", class_=re.compile("toc|navigation|sidebar", re.I)),
                soup.find("div", id=re.compile("toc|navigation|sidebar", re.I)),
                soup.find("aside"),
                soup.find("div", role="navigation"),
            ]

            toc_container = next((c for c in toc_containers if c), None)

            if not toc_container:
                # Find the largest <ul> or <ol> (likely TOC)
                lists = soup.find_all(["ul", "ol"])
                if lists:
                    toc_container = max(lists, key=lambda l: len(l.find_all("a")))

            if not toc_container:
                logger.error("Could not find TOC container")
                return []

            # Parse TOC structure with clicks
            logger.info("Parsing TOC structure with JavaScript handling...")
            nodes = await self._parse_toc_with_clicks(page, None, toc_container)

            return nodes

        except Exception as e:
            logger.error(f"Error extracting TOC: {e}")
            import traceback

            traceback.print_exc()
            return []

    async def _parse_toc_with_clicks(
        self,
        page: Page,
        toc_frame: Optional,
        toc_container,
        level: int = 0,
        max_items: int = 200,
    ) -> List[TOCNode]:
        """
        Parse TOC by clicking items to extract actual URLs

        Handles javascript:void(0) links by clicking and observing content frame
        """
        nodes = []
        item_count = 0

        # Get all TOC items
        toc_items = (
            toc_container.find_all("a", recursive=True)
            if hasattr(toc_container, "find_all")
            else []
        )

        # If no links, try list items
        if not toc_items:
            toc_items = (
                toc_container.find_all("li", recursive=True)
                if hasattr(toc_container, "find_all")
                else []
            )

        logger.info(f"Found {len(toc_items)} TOC items to process (max: {max_items})")

        for item in toc_items[:max_items]:
            if item_count >= max_items:
                logger.info(f"Reached max items limit ({max_items})")
                break

            try:
                # Get title
                title = item.get_text(strip=True)
                if not title or len(title) < 2:
                    continue

                # Try to click and get URL
                url = await self._click_and_extract_url(page, title, toc_frame)

                if url and url != self.base_url:
                    node = TOCNode(title=title, url=url, level=level)
                    node.category = self._categorize_node(title, url)
                    node.priority = self._prioritize_node(node.category, title, url)

                    nodes.append(node)
                    self.all_links[url] = node
                    self.categories[node.category].append(node)

                    item_count += 1

                    if item_count % 10 == 0:
                        logger.info(
                            f"  Processed {item_count}/{min(len(toc_items), max_items)} items..."
                        )

            except Exception as e:
                logger.debug(f"Error processing TOC item '{title[:50]}': {e}")
                continue

        logger.info(f"Successfully extracted {len(nodes)} TOC nodes")
        return nodes

    async def _click_and_extract_url(
        self, page: Page, item_text: str, toc_frame: Optional
    ) -> Optional[str]:
        """
        Click a TOC item and extract the resulting content URL

        Returns the URL of the loaded content
        """
        try:
            # Try to click the item by text
            # If in a frame, click in that frame
            if toc_frame:
                await toc_frame.click(f"text={item_text}", timeout=2000)
            else:
                await page.click(f"text={item_text}", timeout=2000)

            # Wait a bit for content to load
            await asyncio.sleep(0.3)

            # Check if there's a content frame (common in framesets)
            frames = page.frames
            if len(frames) > 1:
                # Find content frame (usually named 'content', 'main', 'right')
                for frame in frames:
                    frame_name = frame.name.lower() if frame.name else ""
                    if any(
                        kw in frame_name for kw in ["content", "main", "right", "body"]
                    ):
                        return frame.url

                # If no named content frame, take the non-TOC frame
                for frame in frames:
                    if frame != toc_frame and frame.url != "about:blank":
                        return frame.url

            # Single page - get current URL
            return page.url

        except Exception as e:
            # logger.debug(f"Could not click '{item_text[:50]}': {e}")
            return None

    def _parse_toc_tree(
        self, container, level: int = 0, base_url: str = ""
    ) -> List[TOCNode]:
        """Recursively parse TOC tree structure"""
        nodes = []

        # Find all list items at this level
        for item in container.find_all("li", recursive=False):
            # Get the link and title
            link = item.find("a", recursive=False)
            if not link:
                # Check if there's a span or div with text
                text_elem = item.find(["span", "div"], recursive=False)
                title = (
                    text_elem.get_text(strip=True)
                    if text_elem
                    else item.get_text(strip=True)[:100]
                )
                url = None
            else:
                title = link.get_text(strip=True)
                url = urljoin(base_url, link.get("href", ""))
                url, _ = urldefrag(url)  # Remove fragment

            if not title:
                continue

            node = TOCNode(title=title, url=url, level=level)

            # Categorize
            node.category = self._categorize_node(title, url)
            node.priority = self._prioritize_node(node.category, title, url)

            # Find nested lists (children)
            nested_list = item.find(["ul", "ol"], recursive=False)
            if nested_list:
                node.children = self._parse_toc_tree(
                    nested_list, level=level + 1, base_url=base_url
                )

            nodes.append(node)
            if url:
                self.all_links[url] = node
                self.categories[node.category].append(node)

        return nodes

    def _categorize_node(self, title: str, url: Optional[str]) -> str:
        """Categorize TOC node based on title/URL"""
        title_lower = title.lower()
        url_lower = (url or "").lower()

        # High-priority API/COM categories
        if any(kw in title_lower for kw in ["com", "automation", "api"]):
            if "func" in title_lower:
                return "COM_FUNC"
            elif "interface" in title_lower or "class" in title_lower:
                return "COM_Interface"
            elif "object" in title_lower:
                return "COM_Object"
            return "COM_General"

        if "func object" in title_lower or "func-object" in title_lower:
            return "FUNC_Object"

        if any(kw in title_lower for kw in ["element", "geometry", "geometrical"]):
            return "API_Geometry"

        if any(kw in title_lower for kw in ["action", "command", "operation"]):
            return "API_Action"

        if any(kw in title_lower for kw in ["data", "property", "attribute"]):
            return "API_Data"

        if any(kw in title_lower for kw in ["script", "vbs", "macro"]):
            return "Scripting"

        if any(kw in title_lower for kw in ["example", "sample", "tutorial"]):
            return "Example"

        if any(kw in title_lower for kw in ["reference", "method", "function"]):
            return "API_Reference"

        if any(
            kw in title_lower for kw in ["guide", "introduction", "getting started"]
        ):
            return "Guide"

        # Check URL patterns
        if url_lower:
            if "api" in url_lower:
                return "API_Reference"
            if "com" in url_lower:
                return "COM_General"

        return "General"

    def _prioritize_node(self, category: str, title: str, url: Optional[str]) -> int:
        """Assign priority (1-5, higher = more important)"""
        priority_map = {
            "COM_FUNC": 5,
            "COM_Interface": 5,
            "COM_Object": 5,
            "FUNC_Object": 5,
            "API_Geometry": 4,
            "API_Action": 4,
            "API_Data": 4,
            "API_Reference": 4,
            "Scripting": 3,
            "Example": 3,
            "COM_General": 2,
            "Guide": 2,
            "General": 1,
        }

        base_priority = priority_map.get(category, 1)

        # Boost priority for specific keywords
        title_lower = title.lower()
        if any(
            kw in title_lower
            for kw in ["beam", "profile", "assembly", "part", "create"]
        ):
            base_priority = min(5, base_priority + 1)

        return base_priority

    def generate_markdown_report(self, output_path: Path) -> None:
        """Generate a comprehensive Markdown report"""
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("# HiCAD Help Site - Table of Contents Analysis\n\n")
            f.write(f"**Base URL:** {self.base_url}\n\n")
            f.write("---\n\n")

            # Statistics
            total_nodes = len(self.all_links)
            f.write("## Statistics\n\n")
            f.write(f"- **Total pages identified:** {total_nodes}\n")
            f.write(f"- **Root sections:** {len(self.root_nodes)}\n\n")

            # Category breakdown
            f.write("## Categories\n\n")
            f.write("| Category | Count | Priority | Description |\n")
            f.write("|----------|-------|----------|-------------|\n")

            category_stats = sorted(
                [
                    (cat, len(nodes), max((n.priority for n in nodes), default=0))
                    for cat, nodes in self.categories.items()
                ],
                key=lambda x: (-x[2], -x[1]),  # Sort by priority desc, then count desc
            )

            category_desc = {
                "COM_FUNC": "COM FUNC objects - HIGH VALUE",
                "COM_Interface": "COM Interfaces/Classes - HIGH VALUE",
                "COM_Object": "COM Objects - HIGH VALUE",
                "FUNC_Object": "FUNC Objects - HIGH VALUE",
                "API_Geometry": "Geometry creation/manipulation APIs",
                "API_Action": "Action/command APIs",
                "API_Data": "Data structures and properties",
                "API_Reference": "General API reference",
                "Scripting": "VBS/Macro scripting",
                "Example": "Code examples and tutorials",
                "COM_General": "General COM documentation",
                "Guide": "User guides",
                "General": "General documentation",
            }

            for cat, count, priority in category_stats:
                desc = category_desc.get(cat, "")
                f.write(
                    f"| {cat} | {count} | {'⭐' * priority} {priority}/5 | {desc} |\n"
                )

            f.write("\n---\n\n")

            # Priority sections to scrape first
            f.write("## 🎯 Recommended Scraping Priority\n\n")
            f.write("### Priority 5 (CRITICAL - Scrape First)\n\n")
            high_priority = [n for n in self.all_links.values() if n.priority >= 5]
            if high_priority:
                for node in sorted(high_priority, key=lambda n: n.title):
                    f.write(f"- **{node.title}** ({node.category})\n")
                    f.write(f"  - URL: `{node.url}`\n")
                f.write(f"\n**Total: {len(high_priority)} pages**\n\n")

            f.write("### Priority 4 (High Value)\n\n")
            med_priority = [n for n in self.all_links.values() if n.priority == 4]
            if med_priority:
                for node in sorted(
                    med_priority[:20], key=lambda n: n.title
                ):  # Show first 20
                    f.write(f"- {node.title} ({node.category})\n")
                if len(med_priority) > 20:
                    f.write(f"- ... and {len(med_priority) - 20} more\n")
                f.write(f"\n**Total: {len(med_priority)} pages**\n\n")

            # Full TOC tree
            f.write("---\n\n")
            f.write("## Full Table of Contents\n\n")
            for root in self.root_nodes:
                self._write_toc_tree(f, root)

            # URL list for targeted scraping
            f.write("\n---\n\n")
            f.write("## URL Lists for Targeted Scraping\n\n")

            for priority in [5, 4, 3]:
                urls = [
                    n.url
                    for n in self.all_links.values()
                    if n.priority == priority and n.url
                ]
                if urls:
                    f.write(f"### Priority {priority} URLs ({len(urls)} pages)\n\n")
                    f.write("```\n")
                    for url in sorted(urls)[:50]:  # First 50
                        f.write(f"{url}\n")
                    if len(urls) > 50:
                        f.write(f"... and {len(urls) - 50} more\n")
                    f.write("```\n\n")

        logger.info(f"[OK] Report saved to: {output_path}")

    def _write_toc_tree(self, f, node: TOCNode, indent: str = ""):
        """Recursively write TOC tree to file"""
        priority_emoji = "⭐" * node.priority if node.priority > 0 else ""
        category_tag = f"[{node.category}]" if node.category != "General" else ""

        if node.url:
            f.write(f"{indent}- **{node.title}** {priority_emoji} {category_tag}\n")
            f.write(f"{indent}  - `{node.url}`\n")
        else:
            f.write(f"{indent}- {node.title}\n")

        for child in node.children:
            self._write_toc_tree(f, child, indent + "  ")

    def save_json(self, output_path: Path) -> None:
        """Save TOC structure as JSON"""
        data = {
            "base_url": self.base_url,
            "total_pages": len(self.all_links),
            "categories": {cat: len(nodes) for cat, nodes in self.categories.items()},
            "toc": [node.to_dict() for node in self.root_nodes],
            "priority_5_urls": [
                n.url for n in self.all_links.values() if n.priority == 5 and n.url
            ],
            "priority_4_urls": [
                n.url for n in self.all_links.values() if n.priority == 4 and n.url
            ],
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

        logger.info(f"[OK] JSON saved to: {output_path}")


async def main():
    import argparse

    parser = argparse.ArgumentParser(description="Extract HiCAD help site TOC")
    parser.add_argument(
        "--base-url",
        default="https://help.isdgroup.com/help/1033/2025/hicad/",
        help="Base URL of HiCAD help site",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "docs" / "hicad_help_toc_analysis.md",
        help="Output Markdown file",
    )
    parser.add_argument(
        "--json",
        type=Path,
        default=PROJECT_ROOT / "docs" / "hicad_help_toc.json",
        help="Output JSON file",
    )

    args = parser.parse_args()

    if not PLAYWRIGHT_AVAILABLE:
        print("[ERROR] Playwright not installed. Install with: pip install playwright")
        return 1

    print("=" * 70)
    print("  HiCAD Help Site - TOC Extraction")
    print("=" * 70)
    print(f"\n[ANALYZING] {args.base_url}\n")

    extractor = HelpSiteTOCExtractor(base_url=args.base_url)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        # Extract TOC
        extractor.root_nodes = await extractor.extract_toc_from_page(page)

        await browser.close()

    if not extractor.root_nodes:
        print("[ERROR] Failed to extract TOC. Check logs for details.")
        return 1

    # Generate reports
    print(f"\n📊 Generating reports...\n")
    extractor.generate_markdown_report(args.output)
    extractor.save_json(args.json)

    # Print summary
    print("\n" + "=" * 70)
    print("  Summary")
    print("=" * 70)
    print(f"Total pages found: {len(extractor.all_links)}")
    print(f"Root sections: {len(extractor.root_nodes)}")
    print(f"\nTop categories:")
    for cat, nodes in sorted(extractor.categories.items(), key=lambda x: -len(x[1]))[
        :10
    ]:
        priority = max((n.priority for n in nodes), default=0)
        print(f"  - {cat}: {len(nodes)} pages (priority: {'⭐' * priority})")

    high_value = len([n for n in extractor.all_links.values() if n.priority >= 4])
    print(f"\n🎯 High-value pages to scrape first: {high_value}")

    print(f"\n📄 Full report: {args.output}")
    print(f"📄 JSON export: {args.json}")

    return 0


if __name__ == "__main__":
    import sys

    sys.exit(asyncio.run(main()))
