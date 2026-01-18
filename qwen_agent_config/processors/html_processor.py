from typing import List, Dict, Any
from bs4 import BeautifulSoup
import re
import json
from pathlib import Path

def process(file_path: str, content: str) -> List[Dict[str, Any]]:
    """
    Process HiCAD API HTML documentation into RAG chunks.
    Enhanced to handle NotebookLM exports with better noise filtering.

    Args:
        file_path: Path to the HTML file
        content: Raw HTML content

    Returns:
        List of chunks with 'content' and 'metadata'
    """
    chunks = []
    soup = BeautifulSoup(content, 'html.parser')

    # Remove scripts, styles, navigation, and common noise
    for tag in soup(["script", "style", "nav", "header", "footer", "aside"]):
        tag.decompose()

    # Extract Title
    title = soup.title.string if soup.title else "Untitled"

    # Try to find the main content container to avoid navigation noise
    # Based on typical help file structures (often have a content div or similar)
    # If not found, use body
    main_content = soup.find('div', id='content') or soup.body

    if not main_content:
        return []

    # Extract text, preserving some structure
    text = main_content.get_text(separator='\n', strip=True)

    # Clean NotebookLM-specific noise patterns
    noise_patterns = [
        r'Skip To Main Content',
        r'AccountSettingsLogout',
        r'Submit Search\s+Home',
        r'All Files',
        r'Create Profile\s+Email Notifications',
        r'Your search for\s+returned\s+result\(s\)',
        r'Contents\s+Index\s+Glossary\s+Browse\s+Community',
        r'Search Filters',
        r'PreviousNext',
        r'Filter:'
    ]

    for pattern in noise_patterns:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)

    # Clean up excessive whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r' {2,}', ' ', text)
    text = text.strip()

    # Skip if content is too short (likely navigation/template page)
    if len(text) < 200:
        return []

    # Try to load associated JSON metadata for NotebookLM sources
    file_path_obj = Path(file_path)
    json_path = file_path_obj.with_suffix(".json")

    # Also check for "filename metadata.json" pattern
    if not json_path.exists():
        json_path = file_path_obj.parent / f"{file_path_obj.stem} metadata.json"

    doc_type = "api_doc"  # Default
    source_metadata = {}

    if json_path.exists():
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                json_data = json.load(f)
                source_type = json_data.get("metadata", {}).get("originalSourceContentType", "")

                # Determine doc type from NotebookLM metadata
                if "YOUTUBE" in source_type:
                    doc_type = "youtube_transcript"
                elif "PDF" in source_type:
                    doc_type = "training_pdf"
                elif "URL" in source_type:
                    doc_type = "web_page"

                source_metadata = {
                    "title": json_data.get("title", ""),
                    "source_type": source_type,
                    "added_date": json_data.get("metadata", {}).get("sourceAddedTimestamp", "")
                }
        except Exception:
            pass  # If JSON loading fails, just use defaults

    # Extract main heading as topic
    h1 = soup.find('h1')
    if not h1:
        h1 = soup.find('h2')
    topic = h1.get_text(strip=True) if h1 else title

    # Create chunk
    chunks.append({
        "content": f"Topic: {topic}\nSource: {file_path}\n\n{text}",
        "metadata": {
            "source": file_path,
            "type": doc_type,
            "topic": topic,
            **source_metadata
        }
    })

    return chunks
