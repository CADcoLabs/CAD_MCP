#!/usr/bin/env python3
"""
HiCAD Help Page Scraper - Production Grade with Resume Capability

Features:
- Checkpoint/resume system (survives crashes, interruptions)
- Incremental progress saves
- Rate limiting and retry logic
- Comprehensive error handling
- Real-time progress tracking with ETA
- Can scrape all 2,968 pages over hours/days

Usage:
    # Initial run
    python scrape_with_resume.py --cookies cookies.txt --max-pages 2968

    # Resume after interruption
    python scrape_with_resume.py --cookies cookies.txt --resume

    # Test first 10 pages
    python scrape_with_resume.py --cookies cookies.txt --max-pages 10
"""

import argparse
import json
import time
import sys
from pathlib import Path
from typing import List, Dict, Optional
import requests
from urllib.parse import urljoin, urlparse, urldefrag
import logging
from datetime import datetime, timedelta

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent
HELP_DIR = PROJECT_ROOT / "rag_data" / "official_docs" / "help_scraped"
TOC_FILE = PROJECT_ROOT / "docs" / "hicad_help_toc.json"
CHECKPOINT_FILE = PROJECT_ROOT / "rag_data" / "scraping_checkpoint.json"
PROGRESS_FILE = PROJECT_ROOT / "rag_data" / "scraping_progress.json"


class ScrapingCheckpoint:
    """Manages checkpoint state for resumable scraping"""

    def __init__(self, checkpoint_file: Path):
        self.checkpoint_file = checkpoint_file
        self.state = self.load()

    def load(self) -> Dict:
        """Load checkpoint from file"""
        if self.checkpoint_file.exists():
            with open(self.checkpoint_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            'last_index': -1,
            'completed_urls': [],
            'failed_urls': [],
            'start_time': None,
            'last_update': None,
            'total_pages': 0,
            'success_count': 0,
            'fail_count': 0
        }

    def save(self):
        """Save checkpoint to file"""
        self.state['last_update'] = datetime.now().isoformat()
        with open(self.checkpoint_file, 'w', encoding='utf-8') as f:
            json.dump(self.state, f, indent=2)

    def mark_completed(self, index: int, url: str):
        """Mark a page as successfully scraped"""
        self.state['last_index'] = index
        self.state['completed_urls'].append(url)
        self.state['success_count'] += 1

        # Save checkpoint every 10 pages
        if self.state['success_count'] % 10 == 0:
            self.save()

    def mark_failed(self, url: str, error: str):
        """Mark a page as failed"""
        self.state['failed_urls'].append({'url': url, 'error': error})
        self.state['fail_count'] += 1

    def get_resume_index(self) -> int:
        """Get index to resume from"""
        return self.state['last_index'] + 1

    def is_url_completed(self, url: str) -> bool:
        """Check if URL was already scraped"""
        return url in self.state['completed_urls']


class ProgressTracker:
    """Tracks and displays progress with ETA"""

    def __init__(self, total: int, checkpoint: ScrapingCheckpoint):
        self.total = total
        self.checkpoint = checkpoint
        self.start_time = time.time()
        self.last_update = self.start_time

    def update(self, current: int):
        """Update progress display"""
        elapsed = time.time() - self.start_time
        success = self.checkpoint.state['success_count']
        failed = self.checkpoint.state['fail_count']

        if success > 0:
            rate = success / elapsed  # pages per second
            remaining = self.total - current
            eta_seconds = remaining / rate if rate > 0 else 0
            eta = timedelta(seconds=int(eta_seconds))
        else:
            eta = "calculating..."

        percent = (current / self.total * 100) if self.total > 0 else 0

        logger.info(
            f"Progress: {current}/{self.total} ({percent:.1f}%) | "
            f"Success: {success} | Failed: {failed} | "
            f"Rate: {rate*60:.1f} pages/min | ETA: {eta}"
        )

    def final_report(self):
        """Print final statistics"""
        elapsed = time.time() - self.start_time
        elapsed_str = str(timedelta(seconds=int(elapsed)))

        print("\n" + "=" * 70)
        print("  SCRAPING COMPLETE")
        print("=" * 70)
        print(f"Total time: {elapsed_str}")
        print(f"Pages attempted: {self.checkpoint.state['success_count'] + self.checkpoint.state['fail_count']}")
        print(f"Successfully scraped: {self.checkpoint.state['success_count']}")
        print(f"Failed: {self.checkpoint.state['fail_count']}")
        print(f"Average rate: {self.checkpoint.state['success_count']/elapsed*60:.1f} pages/minute")
        print(f"\nOutput directory: {HELP_DIR}")
        print(f"Checkpoint saved: {CHECKPOINT_FILE}")


def load_cookies_from_file(cookie_file: Path) -> Dict[str, str]:
    """Load cookies from Netscape cookie file format"""
    cookies = {}

    try:
        with open(cookie_file, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue

                try:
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
    print("Open HiCAD help in browser, press F12, Console tab, type: document.cookie")
    print("\nPaste cookies (or Enter to skip):")

    cookie_str = input("> ").strip()

    if not cookie_str:
        return {}

    cookies = {}
    for item in cookie_str.split(';'):
        item = item.strip()
        if '=' in item:
            name, value = item.split('=', 1)
            cookies[name] = value

    return cookies


def scrape_page(url: str, session: requests.Session, output_dir: Path, retry_count: int = 3) -> Optional[Path]:
    """Scrape a single page with retry logic"""

    for attempt in range(retry_count):
        try:
            response = session.get(url, timeout=30)

            if response.status_code == 200:
                # Generate safe filename from URL
                parsed = urlparse(url)
                # Remove fragment and query parameters for filename
                clean_url, _ = urldefrag(url)
                path_parts = parsed.path.strip('/').split('/')

                # Use hash of full URL to ensure uniqueness
                import hashlib
                url_hash = hashlib.md5(url.encode()).hexdigest()[:8]

                if path_parts[-1].endswith(('.html', '.htm')):
                    base_name = path_parts[-1].replace('.html', '').replace('.htm', '')
                else:
                    base_name = path_parts[-1] if path_parts else 'index'

                # Clean filename
                base_name = "".join(c for c in base_name if c.isalnum() or c in ('_', '-'))
                filename = f"{base_name}_{url_hash}.html"

                output_path = output_dir / filename

                # Save HTML
                with open(output_path, 'w', encoding='utf-8', errors='ignore') as f:
                    f.write(response.text)

                return output_path

            elif response.status_code == 403:
                logger.warning(f"403 Forbidden: {url} - cookies may have expired")
                return None
            else:
                logger.warning(f"Status {response.status_code}: {url}")
                if attempt < retry_count - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                    continue
                return None

        except requests.exceptions.Timeout:
            logger.warning(f"Timeout on {url} (attempt {attempt + 1}/{retry_count})")
            if attempt < retry_count - 1:
                time.sleep(2 ** attempt)
                continue
            return None
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            return None

    return None


def scrape_from_toc(
    toc_file: Path,
    session: requests.Session,
    output_dir: Path,
    checkpoint: ScrapingCheckpoint,
    max_pages: Optional[int] = None,
    min_priority: int = 1,
    delay: float = 1.0,
    resume: bool = False
) -> int:
    """Scrape pages from TOC with checkpoint/resume support"""

    if not toc_file.exists():
        logger.error(f"TOC file not found: {toc_file}")
        logger.info("Please run the manual TOC extraction first")
        return 0

    with open(toc_file, 'r', encoding='utf-8') as f:
        toc = json.load(f)

    # Get pages to scrape
    if 'pages' in toc:
        all_pages = [p for p in toc['pages'] if p.get('priority', 0) >= min_priority]
    else:
        logger.error("TOC file format not recognized")
        return 0

    # Limit pages if requested
    pages_to_scrape = all_pages[:max_pages] if max_pages else all_pages

    # Determine starting point
    if resume:
        start_index = checkpoint.get_resume_index()
        logger.info(f"Resuming from index {start_index} (already completed: {checkpoint.state['success_count']})")
    else:
        start_index = 0
        checkpoint.state['start_time'] = datetime.now().isoformat()
        checkpoint.state['total_pages'] = len(pages_to_scrape)

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Initialize progress tracker
    tracker = ProgressTracker(len(pages_to_scrape), checkpoint)

    logger.info(f"Starting scrape: {len(pages_to_scrape)} pages (priority >= {min_priority})")
    logger.info(f"Output: {output_dir}")
    logger.info(f"Delay: {delay}s between requests")

    # Scrape pages
    for i in range(start_index, len(pages_to_scrape)):
        page = pages_to_scrape[i]
        url = page['url']

        # Skip if already completed
        if checkpoint.is_url_completed(url):
            logger.debug(f"Skipping already completed: {url}")
            continue

        logger.info(f"[{i+1}/{len(pages_to_scrape)}] {page.get('title', 'Untitled')[:50]}...")

        result = scrape_page(url, session, output_dir)

        if result:
            checkpoint.mark_completed(i, url)
            logger.info(f"  ✓ Saved: {result.name}")
        else:
            checkpoint.mark_failed(url, "Scraping failed")
            logger.warning(f"  ✗ Failed: {url}")

        # Update progress every 10 pages
        if (i + 1) % 10 == 0:
            tracker.update(i + 1)
            checkpoint.save()

        # Rate limiting
        time.sleep(delay)

    # Final save
    checkpoint.save()
    tracker.update(len(pages_to_scrape))
    tracker.final_report()

    return checkpoint.state['success_count']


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
        description="Scrape HiCAD help pages with resume capability"
    )
    parser.add_argument(
        '--cookies',
        type=Path,
        help="Path to cookies.txt file"
    )
    parser.add_argument(
        '--interactive',
        action='store_true',
        help="Interactively input cookies"
    )
    parser.add_argument(
        '--max-pages',
        type=int,
        help="Maximum number of pages to scrape (default: all)"
    )
    parser.add_argument(
        '--min-priority',
        type=int,
        default=1,
        help="Minimum priority level (default: 1 = all pages)"
    )
    parser.add_argument(
        '--delay',
        type=float,
        default=1.0,
        help="Delay between requests in seconds (default: 1.0)"
    )
    parser.add_argument(
        '--resume',
        action='store_true',
        help="Resume from last checkpoint"
    )
    parser.add_argument(
        '--reset',
        action='store_true',
        help="Reset checkpoint and start fresh"
    )
    parser.add_argument(
        '--test-only',
        action='store_true',
        help="Only test access, don't scrape"
    )

    args = parser.parse_args()

    print("=" * 70)
    print("  HiCAD Help Site Scraper - Production Grade")
    print("=" * 70)

    # Handle checkpoint reset
    if args.reset:
        if CHECKPOINT_FILE.exists():
            CHECKPOINT_FILE.unlink()
            logger.info("Checkpoint reset")

    # Load checkpoint
    checkpoint = ScrapingCheckpoint(CHECKPOINT_FILE)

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
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
    })

    # Test access
    test_url = 'https://help.isdgroup.com/help/1033/2025/hicad/hicad.html'
    logger.info(f"Testing access...")

    if not test_session(session, test_url):
        logger.error("\n❌ Cannot access help site. Please check cookies.")
        return 1

    if args.test_only:
        logger.info("\n✓ Test successful!")
        return 0

    # Start scraping
    try:
        success_count = scrape_from_toc(
            TOC_FILE,
            session,
            HELP_DIR,
            checkpoint,
            max_pages=args.max_pages,
            min_priority=args.min_priority,
            delay=args.delay,
            resume=args.resume
        )

        print(f"\n✓ Scraping complete! Successfully scraped {success_count} pages")
        print(f"\nNext step: Rebuild RAG index")
        print(f"  python qwen_agent_config/rag_ingest.py")

        return 0

    except KeyboardInterrupt:
        print("\n\n⚠️  Scraping interrupted by user")
        checkpoint.save()
        print(f"✓ Progress saved to: {CHECKPOINT_FILE}")
        print(f"\nTo resume later, run:")
        print(f"  python scrape_with_resume.py --cookies {args.cookies or 'cookies.txt'} --resume")
        return 0


if __name__ == '__main__':
    sys.exit(main())
