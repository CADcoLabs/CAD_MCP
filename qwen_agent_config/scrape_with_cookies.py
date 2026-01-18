#!/usr/bin/env python3
"""
HiCAD Help Page Scraper - Cookie-based version

This script uses browser cookies to bypass bot detection.

Setup:
1. Install browser extension: "Get cookies.txt LOCALLY"
2. Visit https://help.isdgroup.com/help/1033/2025/hicad/
3. Export cookies to cookies.txt
4. Run: python scrape_with_cookies.py --cookies cookies.txt

Or use --interactive mode to paste cookies manually.
"""

import argparse
import json
import time
from pathlib import Path
from typing import List, Dict, Optional
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent
HELP_DIR = PROJECT_ROOT / "rag_data" / "official_docs" / "help_scraped"
TOC_FILE = PROJECT_ROOT / "docs" / "hicad_help_toc.json"


def load_cookies_from_file(cookie_file: Path) -> Dict[str, str]:
    """Load cookies from Netscape cookie file format"""
    cookies = {}

    try:
        with open(cookie_file, 'r') as f:
            for line in f:
                line = line.strip()
                # Skip comments and empty lines
                if not line or line.startswith('#'):
                    continue

                try:
                    # Netscape format: domain, flag, path, secure, expiration, name, value
                    parts = line.split('\t')
                    if len(parts) == 7:
                        name = parts[5]
                        value = parts[6]
                        cookies[name] = value
                except Exception as e:
                    logger.debug(f"Skipping cookie line: {e}")

    except Exception as e:
        logger.error(f"Error loading cookies: {e}")

    return cookies


def load_cookies_interactive() -> Dict[str, str]:
    """Interactively get cookies from user"""
    print("\n=== Interactive Cookie Input ===")
    print("1. Open HiCAD help site in your browser")
    print("2. Open Developer Tools (F12)")
    print("3. Go to Console tab")
    print("4. Type: document.cookie")
    print("5. Copy the output and paste below")
    print("\nPaste cookies (or press Enter to skip):")

    cookie_str = input("> ").strip()

    if not cookie_str:
        return {}

    # Parse cookie string "name1=value1; name2=value2"
    cookies = {}
    for item in cookie_str.split(';'):
        item = item.strip()
        if '=' in item:
            name, value = item.split('=', 1)
            cookies[name] = value

    return cookies


def scrape_page(url: str, session: requests.Session, output_dir: Path) -> Optional[Path]:
    """Scrape a single page and save to disk"""
    try:
        logger.info(f"Fetching: {url}")
        response = session.get(url, timeout=30)

        if response.status_code != 200:
            logger.warning(f"Failed to fetch {url}: Status {response.status_code}")
            return None

        # Parse URL to create filename
        parsed = urlparse(url)
        path_parts = parsed.path.strip('/').split('/')

        # Create a reasonable filename
        if path_parts[-1].endswith('.html') or path_parts[-1].endswith('.htm'):
            filename = path_parts[-1]
        else:
            # Use last part of path or generate from URL
            filename = path_parts[-1].replace('/', '_') + '.html'

        # Make filename filesystem-safe
        filename = "".join(c for c in filename if c.isalnum() or c in ('_', '-', '.'))

        output_path = output_dir / filename

        # Save HTML
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(response.text)

        logger.info(f"Saved: {output_path.name}")
        return output_path

    except Exception as e:
        logger.error(f"Error scraping {url}: {e}")
        return None


def scrape_from_toc(
    toc_file: Path,
    session: requests.Session,
    output_dir: Path,
    max_pages: int = 60,
    min_priority: int = 4
) -> int:
    """Scrape pages from TOC file"""

    if not toc_file.exists():
        logger.error(f"TOC file not found: {toc_file}")
        logger.info("Please run the manual TOC extraction first (see MANUAL_SCRAPING_GUIDE.md)")
        return 0

    with open(toc_file, 'r', encoding='utf-8') as f:
        toc = json.load(f)

    # Get high-priority URLs
    priority_urls = []

    # Try new format first
    if 'pages' in toc:
        for page in toc['pages']:
            if page.get('priority', 0) >= min_priority:
                priority_urls.append(page['url'])
    # Fall back to old format
    else:
        priority_urls.extend(toc.get('priority_5_urls', []))
        priority_urls.extend(toc.get('priority_4_urls', []))

    # Deduplicate
    priority_urls = list(dict.fromkeys(priority_urls))

    logger.info(f"Found {len(priority_urls)} high-priority pages (>= priority {min_priority})")

    # Limit to max_pages
    urls_to_scrape = priority_urls[:max_pages]
    logger.info(f"Scraping {len(urls_to_scrape)} pages...")

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Scrape pages
    success_count = 0
    for i, url in enumerate(urls_to_scrape, 1):
        logger.info(f"[{i}/{len(urls_to_scrape)}] Scraping: {url}")

        result = scrape_page(url, session, output_dir)
        if result:
            success_count += 1

        # Rate limiting
        time.sleep(1)

    return success_count


def test_session(session: requests.Session, test_url: str) -> bool:
    """Test if session can access the site"""
    try:
        response = session.get(test_url, timeout=10)
        if response.status_code == 200:
            logger.info("✓ Session test successful!")
            return True
        else:
            logger.warning(f"✗ Session test failed: Status {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"✗ Session test error: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Scrape HiCAD help pages using browser cookies"
    )
    parser.add_argument(
        '--cookies',
        type=Path,
        help="Path to cookies.txt file (Netscape format)"
    )
    parser.add_argument(
        '--interactive',
        action='store_true',
        help="Interactively input cookies"
    )
    parser.add_argument(
        '--max-pages',
        type=int,
        default=60,
        help="Maximum number of pages to scrape (default: 60)"
    )
    parser.add_argument(
        '--min-priority',
        type=int,
        default=4,
        help="Minimum priority level to scrape (default: 4)"
    )
    parser.add_argument(
        '--test-only',
        action='store_true',
        help="Only test access, don't scrape"
    )

    args = parser.parse_args()

    print("=" * 70)
    print("  HiCAD Help Site Scraper (Cookie-based)")
    print("=" * 70)

    # Load cookies
    cookies = {}
    if args.cookies:
        logger.info(f"Loading cookies from: {args.cookies}")
        cookies = load_cookies_from_file(args.cookies)
    elif args.interactive:
        cookies = load_cookies_interactive()
    else:
        logger.info("No cookies provided - attempting without authentication")

    if cookies:
        logger.info(f"Loaded {len(cookies)} cookies")

    # Create session
    session = requests.Session()
    session.cookies.update(cookies)
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
    })

    # Test access
    test_url = 'https://help.isdgroup.com/help/1033/2025/hicad/'
    logger.info(f"Testing access to: {test_url}")

    if not test_session(session, test_url):
        logger.error("\n❌ Cannot access help site. Please check:")
        logger.error("  1. Is the site accessible in your browser?")
        logger.error("  2. Are the cookies valid and recent?")
        logger.error("  3. Try using --interactive mode")
        return 1

    if args.test_only:
        logger.info("\n✓ Test successful! You can now scrape pages.")
        return 0

    # Scrape pages
    logger.info("\nStarting scraping process...")
    success_count = scrape_from_toc(
        TOC_FILE,
        session,
        HELP_DIR,
        max_pages=args.max_pages,
        min_priority=args.min_priority
    )

    print("\n" + "=" * 70)
    print(f"  Scraping Complete")
    print("=" * 70)
    print(f"Pages scraped successfully: {success_count}")
    print(f"Output directory: {HELP_DIR}")
    print("\nNext steps:")
    print("  1. Review scraped pages")
    print("  2. Run: python qwen_agent_config/rag_ingest.py")
    print("  3. Test RAG queries")

    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main())
