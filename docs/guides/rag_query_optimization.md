# RAG Query Optimization Guide

## Overview
Optimizing retrieval accuracy is critical for providing relevant context to the AI model. This guide explains how the HiCAD RAG system handles queries and how to improve results.

## Search Mechanism
The system uses **Semantic Search** via Vector Embeddings.
1. **Query Embedding**: The user's question (e.g., "How to create a beam") is converted to a vector using `all-MiniLM-L6-v2`.
2. **Similarity Search**: FAISS calculates the Euclidean distance (L2) or Cosine Similarity between the query vector and all stored document vectors.
3. **Retrieval**: The top-k (default: 5) closest chunks are returned.

## Optimization Strategies

### 1. Chunking Strategy
- **Current Approach**:
  - **Classes**: Whole class summary.
  - **Methods**: Signature + documentation.
  - **HTML**: Page-level (could be improved with splitting).
  - **Code**: Whole file + Function/Class snippets.
- **Optimization**: If retrieval is too broad, reduce chunk size or split large HTML files into section-based chunks.

### 2. Metadata Filtering
- The system stores metadata (`type`, `class_name`, `language`).
- **Future Improvement**: Implement pre-filtering (e.g., only search `type="api_method"` if the user asks for a function).

### 3. Re-Ranking (Planned)
- Initial retrieval (Top-50) -> Cross-Encoder Re-Ranking -> Top-5.
- This improves precision significantly but adds latency.

### 4. Query Expansion
- If the user asks "Make a girder", the LLM should expand this to "Create a beam structure" before querying the RAG, as "girder" might not appear in the API docs but "Beam" does.

## Example Queries & Results

| Query | Top Result | Relevance |
|-------|------------|-----------|
| "Create a beam" | `ISD.CAD.Creators.BeamCreator` | ⭐⭐⭐⭐⭐ (Exact Match) |
| "Export STEP" | `ISD.CAD.IO.StepExport` | ⭐⭐⭐⭐⭐ (Exact Match) |
| "Get attributes" | `ISD.CAD.Data.AttributeSet` | ⭐⭐⭐⭐ (High) |

## Tuning Parameters
In `rag_config.json`:
- `top_k`: Increase to 10-20 to get more candidates.
- `similarity_threshold`: Set a cutoff to avoid irrelevant noise.
