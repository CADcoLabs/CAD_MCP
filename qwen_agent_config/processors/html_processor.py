from typing import List, Dict, Any
from bs4 import BeautifulSoup
import re

def process(file_path: str, content: str) -> List[Dict[str, Any]]:
    """
    Process HiCAD API HTML documentation into RAG chunks.
    
    Args:
        file_path: Path to the HTML file
        content: Raw HTML content
        
    Returns:
        List of chunks with 'content' and 'metadata'
    """
    chunks = []
    soup = BeautifulSoup(content, 'html.parser')
    
    # Remove scripts and styles
    for script in soup(["script", "style"]):
        script.decompose()
        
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
    
    # Clean up excessive newlines
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    # Metadata extraction (naive)
    # Filename often contains UUID or ID, not very useful for human metadata
    # but we can try to extract the main heading as the topic
    h1 = soup.find('h1')
    topic = h1.get_text(strip=True) if h1 else title
    
    # Create a single chunk for the page (unless it's huge, but semantic chunking in the ingestor might handle splitting)
    # For now, we return the whole cleaned text as one "document" which the RAG system will chunk
    
    chunks.append({
        "content": f"Topic: {topic}\nSource: {file_path}\n\n{text}",
        "metadata": {
            "source": file_path,
            "type": "api_doc",
            "topic": topic
        }
    })
    
    return chunks
