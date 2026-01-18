import json
import logging
import os
import glob
import pickle
import numpy as np
import faiss
from pathlib import Path
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

# Import processors
# Note: We need to make sure python can find these. 
# Since we are running from root, qwen_agent_config.processors is reachable if __init__ exists or namespace package.
import sys
sys.path.append(os.getcwd())

from qwen_agent_config.processors import schema_processor, html_processor, example_processor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("rag_ingestion.log"),
        logging.StreamHandler()
    ]
)

class HiCADRAG:
    def __init__(self, config_path: str):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
            
        self.embedding_model_name = "all-MiniLM-L6-v2" # Default to a small, fast, good model
        if self.config.get("vector_database", {}).get("embedding_model") != "qwen-embedding":
             # Use config if it's not the placeholder
             pass 
        
        logging.info(f"Loading embedding model: {self.embedding_model_name}")
        self.model = SentenceTransformer(self.embedding_model_name)
        
        self.dimension = self.model.get_sentence_embedding_dimension()
        self.index = faiss.IndexFlatL2(self.dimension)
        self.metadata = [] # List to store metadata corresponding to vectors
        
        self.db_path = Path("rag_data/qwen_rag.db")
        self.index_path = self.db_path.with_suffix(".index")
        self.meta_path = self.db_path.with_suffix(".meta")

    def ingest(self):
        chunks: List[Dict[str, Any]] = []
        
        sources = self.config.get("content_sources", [])
        for source in sources:
            source_type = source.get("type")
            path_pattern = source.get("path")
            processor_name = source.get("processor")
            
            logging.info(f"Processing source: {source_type} ({path_pattern})")
            
            files = glob.glob(path_pattern, recursive=True)
            logging.info(f"Found {len(files)} files.")
            
            for file_path in tqdm(files, desc=f"Ingesting {source_type}"):
                try:
                    if processor_name == "schema_processor":
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = json.load(f)
                        file_chunks = schema_processor.process(file_path, content)
                        
                    elif processor_name == "html_processor":
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f: # HTML might have encoding issues
                            content = f.read()
                        file_chunks = html_processor.process(file_path, content)
                        
                    elif processor_name == "example_processor":
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        file_chunks = example_processor.process(file_path, content)
                    else:
                        logging.warning(f"Unknown processor: {processor_name}")
                        continue
                        
                    chunks.extend(file_chunks)
                    
                except Exception as e:
                    logging.error(f"Error processing file {file_path}: {e}")

        logging.info(f"Total chunks generated: {len(chunks)}")
        
        if not chunks:
            logging.warning("No chunks to index.")
            return

        # Create embeddings
        texts = [chunk["content"] for chunk in chunks]
        logging.info("Generating embeddings...")
        embeddings = self.model.encode(texts, show_progress_bar=True)
        
        # Add to FAISS
        logging.info("Adding to FAISS index...")
        self.index.add(np.array(embeddings).astype('float32'))
        
        # Store metadata and content
        self.metadata = []
        for chunk in chunks:
            meta = chunk["metadata"]
            meta["text_content"] = chunk["content"] # Store the actual text
            self.metadata.append(meta)
        
        # Save
        self.save()
        logging.info("Ingestion complete.")

    def save(self):
        faiss.write_index(self.index, str(self.index_path))
        with open(self.meta_path, 'wb') as f:
            pickle.dump(self.metadata, f)
        logging.info(f"Saved index to {self.index_path} and metadata to {self.meta_path}")
        
    def load(self):
        if self.index_path.exists() and self.meta_path.exists():
            self.index = faiss.read_index(str(self.index_path))
            with open(self.meta_path, 'rb') as f:
                self.metadata = pickle.load(f)
            logging.info("Loaded existing database.")
        else:
            logging.warning("No existing database found.")

    def query(self, query_text: str, top_k: int = 5,
              include_types: List[str] = None,
              exclude_types: List[str] = None) -> List[Dict[str, Any]]:
        """
        Query the RAG database with optional type filtering.

        Args:
            query_text: The search query
            top_k: Number of results to return (before filtering)
            include_types: Only include these types (e.g., ["api_doc", "api_class"])
            exclude_types: Exclude these types (e.g., ["code_example", "code_snippet"])

        Returns:
            List of results with score and metadata

        Notes:
            - By default, excludes code examples to prevent pollution
            - Pass exclude_types=[] to include all types
            - include_types takes precedence over exclude_types
        """
        # Smart default: exclude code unless explicitly requested
        if exclude_types is None and include_types is None:
            exclude_types = ["code_example", "code_snippet"]

        embedding = self.model.encode([query_text]).astype('float32')

        # Retrieve more candidates for filtering (3x top_k)
        search_k = min(top_k * 3, len(self.metadata))
        distances, indices = self.index.search(embedding, search_k)

        results = []
        for i, idx in enumerate(indices[0]):
            if idx != -1 and idx < len(self.metadata):
                meta = self.metadata[idx]
                doc_type = meta.get('type', 'unknown')

                # Apply filtering
                if include_types is not None:
                    if doc_type not in include_types:
                        continue
                elif exclude_types is not None:
                    if doc_type in exclude_types:
                        continue

                results.append({
                    "score": float(distances[0][i]),
                    "metadata": meta
                })

                # Stop once we have enough filtered results
                if len(results) >= top_k:
                    break

        return results

if __name__ == "__main__":
    rag = HiCADRAG("qwen_agent_config/rag_config.json")
    rag.ingest()

    # Test Query - Default (excludes code)
    print("\n=== Test 1: Default Query (docs only) ===")
    print("Query: 'Create a beam'")
    results = rag.query("Create a beam")
    for r in results:
        print(f"[{r['score']:.4f}] {r['metadata'].get('class_name', 'Unknown')} - {r['metadata'].get('type')}")

    # Test Query - Include All Types
    print("\n=== Test 2: Include All Types (with code) ===")
    print("Query: 'Create a beam'")
    results = rag.query("Create a beam", exclude_types=[])
    for r in results:
        source = r['metadata'].get('source', 'Unknown')
        doc_type = r['metadata'].get('type')
        print(f"[{r['score']:.4f}] {doc_type} - {source}")

    # Test Query - Code Examples Only
    print("\n=== Test 3: Code Examples Only ===")
    print("Query: 'HiCAD connection'")
    results = rag.query("HiCAD connection", include_types=["code_example", "code_snippet"])
    for r in results:
        source = r['metadata'].get('source', 'Unknown')
        doc_type = r['metadata'].get('type')
        name = r['metadata'].get('name', 'N/A')
        print(f"[{r['score']:.4f}] {doc_type} - {name} ({os.path.basename(source)})")
