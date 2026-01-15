import os
import ast
import re
from typing import List, Dict, Any

def process(file_path: str, content: str) -> List[Dict[str, Any]]:
    """
    Process code examples (C# or Python) into RAG chunks. 
    
    Args:
        file_path: Path to the code file
        content: Raw file content
        
    Returns:
        List of chunks
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == '.py':
        return process_python(file_path, content)
    elif ext == '.cs':
        return process_csharp(file_path, content)
    else:
        return []

def process_python(file_path: str, content: str) -> List[Dict[str, Any]]:
    chunks = []
    try:
        tree = ast.parse(content)
        
        # Chunk the whole file as a context
        chunks.append({
            "content": f"Python Example File: {os.path.basename(file_path)}\n\n{content}",
            "metadata": {
                "source": file_path,
                "type": "code_example",
                "language": "python"
            }
        })
        
        # Extract functions and classes for more granular search
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                docstring = ast.get_docstring(node) or "No documentation."
                code_segment = ast.get_source_segment(content, node)
                
                chunks.append({
                    "content": f"Python {type(node).__name__}: {node.name}\nDocstring: {docstring}\n\nCode:\n{code_segment}",
                    "metadata": {
                        "source": file_path,
                        "type": "code_snippet",
                        "language": "python",
                        "name": node.name
                    }
                })
    except Exception as e:
        # Fallback to whole file if parsing fails
        chunks.append({
            "content": f"Python Example File: {os.path.basename(file_path)}\n\n{content}",
            "metadata": {
                "source": file_path,
                "type": "code_example",
                "language": "python",
                "error": str(e)
            }
        })
        
    return chunks

def process_csharp(file_path: str, content: str) -> List[Dict[str, Any]]:
    chunks = []
    
    # Whole file chunk
    chunks.append({
        "content": f"C# Example File: {os.path.basename(file_path)}\n\n{content}",
        "metadata": {
            "source": file_path,
            "type": "code_example",
            "language": "csharp"
        }
    })
    
    # Simple Regex for C# methods: "public void MethodName(...)"
    # This is brittle but better than nothing for RAG
    method_pattern = r'((?:public|private|protected|internal|static|virtual|override|async)\s+[\w<>\[\]]+\s+(\w+)\s*\([^)]*\)\s*\{)'
    
    matches = re.finditer(method_pattern, content)
    for match in matches:
        signature = match.group(1)
        method_name = match.group(2)
        
        # Try to extract context (next 20 lines)
        start_idx = match.start()
        # Find matching brace... difficult with regex. 
        # Instead, just take the signature and a snippet
        snippet = content[start_idx:start_idx+500] + "..."
        
        chunks.append({
            "content": f"C# Method: {method_name}\nSignature: {signature}\n\nSnippet:\n{snippet}",
            "metadata": {
                "source": file_path,
                "type": "code_snippet",
                "language": "csharp",
                "name": method_name
            }
        })
        
    return chunks
