# RAG Database Setup Guide

## Overview
This guide documents the setup, configuration, and maintenance of the RAG (Retrieval-Augmented Generation) database for the HiCAD AI Assistant. The system uses `qwen-agent` concepts, `faiss` for vector storage, and `sentence-transformers` for embeddings.

## Prerequisites
- Python 3.10+
- Dependencies: `sentence-transformers`, `faiss-cpu`, `qwen-agent`
- HiCAD API Documentation (JSON schemas, HTML docs)

## Installation
The RAG system is part of the project repository. Ensure dependencies are installed:
```bash
pip install -r requirements.txt
pip install faiss-cpu sentence-transformers
```

## Configuration
The RAG system is configured via `qwen_agent_config/rag_config.json`.

### Key Settings
- **vector_database**:
  - `type`: "faiss"
  - `embedding_model`: "all-MiniLM-L6-v2" (Local, fast)
  - `dimension`: 384 (for MiniLM)
- **chunking**:
  - `chunk_size`: 512 tokens
- **content_sources**:
  - Defines where to look for content (JSON, HTML, Code).
  - Maps sources to specific `processors`.

## Ingestion
To populate or update the database, run the ingestion script:

```bash
python qwen_agent_config/rag_ingest.py
```

### Ingestion Process
1. **Load Config**: Reads `rag_config.json`.
2. **Initialize Model**: Loads `sentence-transformers` model.
3. **Process Content**:
   - **Schemas**: Parsed by `schema_processor.py` (Classes, Methods).
   - **HTML Docs**: Parsed by `html_processor.py` (Cleaned text).
   - **Code Examples**: Parsed by `example_processor.py` (C#/Python snippets).
4. **Embed**: Generates vectors for all chunks.
5. **Index**: Adds vectors to FAISS index.
6. **Save**: Persists index (`.index`) and metadata (`.meta`) to `rag_data/`.

## Maintenance
- **Adding New Docs**: Place files in the appropriate folder and re-run ingestion.
- **Updating Schemas**: If API changes, update JSONs in `rag_data/api_schemas/` and re-ingest.
- **Performance**: Monitor `rag_ingestion.log` for errors.

## Troubleshooting
- **Memory Issues**: If ingestion crashes, reduce batch size or process fewer files.
- **Encoding Errors**: HTML files might use Windows-1252. The processor handles some, but check logs.
