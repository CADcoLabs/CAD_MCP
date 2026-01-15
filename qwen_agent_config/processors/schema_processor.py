from typing import List, Dict, Any

def process(file_path: str, content: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Process a HiCAD API JSON schema into RAG chunks. 
    
    Args:
        file_path: Path to the source JSON file
        content: Parsed JSON content
        
    Returns:
        List of chunks with 'content' and 'metadata'
    """
    chunks = []
    assembly_info = content.get("assembly", {})
    assembly_name = assembly_info.get("name", "Unknown")
    
    for class_def in content.get("classes", []):
        class_name = class_def.get("name")
        full_name = class_def.get("full_name")
        namespace = class_def.get("namespace")
        
        # Chunk 1: Class Summary
        class_doc = class_def.get("summary", "")
        class_text = f"Class: {class_name}\nFull Name: {full_name}\nNamespace: {namespace}\nAssembly: {assembly_name}\n\nDescription:\n{class_doc}"
        
        chunks.append({
            "content": class_text,
            "metadata": {
                "source": file_path,
                "type": "api_class",
                "class_name": class_name,
                "namespace": namespace,
                "assembly": assembly_name
            }
        })
        
        # Chunk 2+: Methods
        for method in class_def.get("methods", []):
            method_name = method.get("name")
            return_type = method.get("return_type")
            summary = method.get("summary", "")
            
            # Format parameters
            params = []
            for p in method.get("parameters", []):
                p_str = f"{p.get('type')} {p.get('name')}"
                if p.get('is_optional'):
                    p_str += " (opt)"
                params.append(p_str)
            
            signature = f"{return_type} {method_name}({', '.join(params)})"
            
            method_text = f"Method: {class_name}.{method_name}\nSignature: {signature}\n\nDescription:\n{summary}"
            
            chunks.append({
                "content": method_text,
                "metadata": {
                    "source": file_path,
                    "type": "api_method",
                    "class_name": class_name,
                    "method_name": method_name,
                    "namespace": namespace,
                    "assembly": assembly_name
                }
            })
            
    return chunks
