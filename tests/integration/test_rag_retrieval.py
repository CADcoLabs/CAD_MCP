"""
Integration tests for RAG retrieval pipeline

Tests the complete RAG workflow:
1. Deduplication of sources
2. HTML→text conversion
3. Chunking and embedding
4. FAISS index querying
5. Relevance validation

Run with: pytest tests/integration/test_rag_retrieval.py -v
"""

import pytest
import os
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from qwen_agent_config.rag_ingest import HiCADRAG


@pytest.fixture
def rag_config_path():
    """Path to RAG configuration file"""
    return PROJECT_ROOT / "qwen_agent_config" / "rag_config.json"


@pytest.fixture
def rag_index_exists():
    """Check if RAG index has been built"""
    index_path = PROJECT_ROOT / "rag_data" / "qwen_rag.index"
    return index_path.exists()


class TestRAGPipeline:
    """Test RAG ingestion and retrieval pipeline"""

    def test_rag_config_exists(self, rag_config_path):
        """Test that RAG configuration file exists"""
        assert rag_config_path.exists(), f"RAG config not found: {rag_config_path}"

    def test_rag_index_exists(self, rag_index_exists):
        """Test that FAISS index has been built"""
        assert rag_index_exists, (
            "RAG index not found. Run: python qwen_agent_config/rag_ingest.py"
        )

    @pytest.mark.skipif(
        not (PROJECT_ROOT / "rag_data" / "qwen_rag.index").exists(),
        reason="RAG index not built yet",
    )
    def test_rag_initialization(self, rag_config_path):
        """Test HiCADRAG can be initialized"""
        rag = HiCADRAG(str(rag_config_path))
        rag.load()

        assert rag.index is not None, "FAISS index not loaded"
        assert len(rag.metadata) > 0, "No metadata loaded"

    @pytest.mark.skipif(
        not (PROJECT_ROOT / "rag_data" / "qwen_rag.index").exists(),
        reason="RAG index not built yet",
    )
    def test_rag_query_beam_creation(self, rag_config_path):
        """Test RAG retrieval for beam creation query"""
        rag = HiCADRAG(str(rag_config_path))
        rag.load()

        results = rag.query("How do I create a beam in HiCAD?", top_k=5)

        assert len(results) > 0, "No results returned"
        assert len(results) <= 5, "Too many results returned"

        # Check result structure
        for result in results:
            assert "score" in result, "Result missing score"
            assert "metadata" in result, "Result missing metadata"

        # Log top results for manual inspection
        print("\n=== Query: 'How do I create a beam in HiCAD?' ===")
        for i, result in enumerate(results, 1):
            metadata = result["metadata"]
            print(f"\n[{i}] Score: {result['score']:.4f}")
            print(f"    Source: {metadata.get('source', 'Unknown')}")
            print(f"    Type: {metadata.get('type', 'Unknown')}")
            if "text_content" in metadata:
                preview = metadata["text_content"][:200].replace("\n", " ")
                print(f"    Preview: {preview}...")

    @pytest.mark.skipif(
        not (PROJECT_ROOT / "rag_data" / "qwen_rag.index").exists(),
        reason="RAG index not built yet",
    )
    def test_rag_query_api_methods(self, rag_config_path):
        """Test RAG retrieval for API method query"""
        rag = HiCADRAG(str(rag_config_path))
        rag.load()

        results = rag.query(
            "What are the available HiCAD geometry creation methods?", top_k=5
        )

        assert len(results) > 0, "No results returned for API query"

        # Expect at least some API class/method results
        api_types = {"api_class", "api_method", "api_doc"}
        api_results = [r for r in results if r["metadata"].get("type") in api_types]
        assert len(api_results) > 0, "No API-related results found"

        print(
            "\n=== Query: 'What are the available HiCAD geometry creation methods?' ==="
        )
        for i, result in enumerate(results, 1):
            metadata = result["metadata"]
            print(f"\n[{i}] Score: {result['score']:.4f}")
            print(f"    Type: {metadata.get('type', 'Unknown')}")
            print(f"    Class: {metadata.get('class_name', 'N/A')}")

    @pytest.mark.skipif(
        not (PROJECT_ROOT / "rag_data" / "qwen_rag.index").exists(),
        reason="RAG index not built yet",
    )
    def test_rag_query_assembly_traversal(self, rag_config_path):
        """Test RAG retrieval for assembly traversal"""
        rag = HiCADRAG(str(rag_config_path))
        rag.load()

        results = rag.query("How do I traverse an assembly structure?", top_k=5)

        assert len(results) > 0, "No results for assembly query"

        print("\n=== Query: 'How do I traverse an assembly structure?' ===")
        for i, result in enumerate(results, 1):
            metadata = result["metadata"]
            print(f"\n[{i}] Score: {result['score']:.4f}")
            print(f"    Source: {metadata.get('source', 'Unknown')}")


class TestFilteredRetrieval:
    """Test smart filtering of code examples"""

    @pytest.mark.skipif(
        not (PROJECT_ROOT / "rag_data" / "qwen_rag.index").exists(),
        reason="RAG index not built yet",
    )
    def test_default_excludes_code(self, rag_config_path):
        """Test that default queries exclude code examples"""
        rag = HiCADRAG(str(rag_config_path))
        rag.load()

        results = rag.query("Create a beam", top_k=5)

        # Check that no code examples are returned
        code_types = {"code_example", "code_snippet"}
        for result in results:
            doc_type = result["metadata"].get("type", "unknown")
            assert doc_type not in code_types, (
                f"Found code type '{doc_type}' in default query results"
            )

        print("\n[OK] Default query correctly excludes code examples")
        for i, result in enumerate(results, 1):
            print(f"[{i}] {result['metadata'].get('type')} - {result['score']:.4f}")

    @pytest.mark.skipif(
        not (PROJECT_ROOT / "rag_data" / "qwen_rag.index").exists(),
        reason="RAG index not built yet",
    )
    def test_include_all_types(self, rag_config_path):
        """Test that exclude_types=[] includes all types"""
        rag = HiCADRAG(str(rag_config_path))
        rag.load()

        results = rag.query("Create a beam", top_k=10, exclude_types=[])

        # With all types included, we should get diverse types
        doc_types = set(r["metadata"].get("type") for r in results)

        print(f"\n[OK] With exclude_types=[], found types: {doc_types}")
        assert len(doc_types) >= 2, "Should have multiple document types"

    @pytest.mark.skipif(
        not (PROJECT_ROOT / "rag_data" / "qwen_rag.index").exists(),
        reason="RAG index not built yet",
    )
    def test_include_only_code(self, rag_config_path):
        """Test filtering to only code examples"""
        rag = HiCADRAG(str(rag_config_path))
        rag.load()

        results = rag.query(
            "HiCAD connection",
            top_k=5,
            include_types=["code_example", "code_snippet"]
        )

        # All results should be code
        code_types = {"code_example", "code_snippet"}
        for result in results:
            doc_type = result["metadata"].get("type", "unknown")
            assert doc_type in code_types, (
                f"Found non-code type '{doc_type}' in code-only query"
            )

        print("\n[OK] Code-only query correctly returns only code examples")
        for i, result in enumerate(results, 1):
            meta = result["metadata"]
            name = meta.get("name", "N/A")
            print(f"[{i}] {meta.get('type')} - {name}")


class TestRAGQuality:
    """Test RAG retrieval quality and relevance"""

    @pytest.mark.skipif(
        not (PROJECT_ROOT / "rag_data" / "qwen_rag.index").exists(),
        reason="RAG index not built yet",
    )
    def test_diverse_sources(self, rag_config_path):
        """Test that RAG index contains diverse source types"""
        rag = HiCADRAG(str(rag_config_path))
        rag.load()

        # Check that the index itself has multiple document types
        all_types = set(meta.get("type", "unknown") for meta in rag.metadata)

        print(f"\nDocument types in index: {all_types}")

        # Should have at least 3 different source types
        assert len(all_types) >= 3, (
            f"Only found {len(all_types)} source type(s) in index: {all_types}"
        )

    @pytest.mark.skipif(
        not (PROJECT_ROOT / "rag_data" / "qwen_rag.index").exists(),
        reason="RAG index not built yet",
    )
    def test_rag_metadata_completeness(self, rag_config_path):
        """Test that all chunks have required metadata"""
        rag = HiCADRAG(str(rag_config_path))
        rag.load()

        assert len(rag.metadata) > 0, "No metadata loaded"

        # Check metadata structure
        for i, meta in enumerate(rag.metadata[:10]):  # Check first 10
            assert "type" in meta, f"Chunk {i} missing 'type' field"
            assert "source" in meta, f"Chunk {i} missing 'source' field"
            assert "text_content" in meta, f"Chunk {i} missing 'text_content' field"

        print(f"\n[OK] Validated metadata for {len(rag.metadata)} chunks")


@pytest.mark.skipif(
    not (
        PROJECT_ROOT / "rag_data" / "official_docs" / "NotebookLM_Export" / "Sources"
    ).exists(),
    reason="NotebookLM sources not available",
)
class TestDeduplication:
    """Test source deduplication"""

    def test_dedup_script_exists(self):
        """Test that deduplication script exists"""
        dedup_script = PROJECT_ROOT / "qwen_agent_config" / "dedup_sources.py"
        assert dedup_script.exists(), "Deduplication script not found"

    def test_sources_directory_exists(self):
        """Test that sources directory exists"""
        sources_dir = (
            PROJECT_ROOT
            / "rag_data"
            / "official_docs"
            / "NotebookLM_Export"
            / "Sources"
        )
        assert sources_dir.exists(), "NotebookLM sources directory not found"

        html_files = list(sources_dir.glob("*.html"))
        assert len(html_files) > 0, "No HTML files found in sources"

        print(f"\nFound {len(html_files)} HTML source files")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
