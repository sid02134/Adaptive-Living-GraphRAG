"""
Module 3: GraphRAG Retrieval
File: test_module3.py
Purpose: Unit and integration tests for Module 3 components.
"""

import sys
from pathlib import Path

import importlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    mod3_cfg = importlib.import_module("Module-3_GraphRAG_Retrieval.config")
    Module3Config = getattr(mod3_cfg, "Module3Config")
    mod3_vr = importlib.import_module("Module-3_GraphRAG_Retrieval.vector_retriever")
    VectorRetriever = getattr(mod3_vr, "VectorRetriever")
    mod3_gr = importlib.import_module("Module-3_GraphRAG_Retrieval.graph_retriever")
    GraphRetriever = getattr(mod3_gr, "GraphRetriever")
    mod3_hr = importlib.import_module("Module-3_GraphRAG_Retrieval.hybrid_retriever")
    HybridRetriever = getattr(mod3_hr, "HybridRetriever")
    mod3_cb = importlib.import_module("Module-3_GraphRAG_Retrieval.context_builder")
    ContextBuilder = getattr(mod3_cb, "ContextBuilder")
    mod3_pb = importlib.import_module("Module-3_GraphRAG_Retrieval.prompt_builder")
    PromptBuilder = getattr(mod3_pb, "PromptBuilder")
    mod3_ret = importlib.import_module("Module-3_GraphRAG_Retrieval.retriever")
    GraphRAGRetriever = getattr(mod3_ret, "GraphRAGRetriever")
except Exception:
    import importlib.util
    if "Module-3_GraphRAG_Retrieval.config" in sys.modules:
        Module3Config = sys.modules["Module-3_GraphRAG_Retrieval.config"].Module3Config
    else:
        _cfg_path = Path(__file__).resolve().parent / "config.py"
        _spec = importlib.util.spec_from_file_location("Module-3_GraphRAG_Retrieval.config", _cfg_path)
        _mod = importlib.util.module_from_spec(_spec)
        sys.modules["Module-3_GraphRAG_Retrieval.config"] = _mod
        _spec.loader.exec_module(_mod)
        Module3Config = _mod.Module3Config
    from vector_retriever import VectorRetriever
    from graph_retriever import GraphRetriever
    from hybrid_retriever import HybridRetriever
    from context_builder import ContextBuilder
    from prompt_builder import PromptBuilder
    from retriever import GraphRAGRetriever




def test_vector_retriever():
    """Test standalone vector retriever."""
    vr = VectorRetriever()
    res = vr.retrieve("test query", top_k=2)
    assert isinstance(res, list)
    print("\n[PASSED] VectorRetriever test")


def test_graph_retriever():
    """Test standalone graph retriever."""
    gr = GraphRetriever()
    res = gr.retrieve("Neo4j knowledge graph", top_k=2)
    assert "subgraph" in res
    assert "query_entities" in res
    print("[PASSED] GraphRetriever test")


def test_hybrid_retriever():
    """Test hybrid weighted retrieval formula."""
    hr = HybridRetriever(alpha=0.7)
    res = hr.retrieve("GraphRAG hybrid search", top_k=3)
    assert "chunks" in res
    assert "alpha" in res
    assert res["alpha"] == 0.7
    print("[PASSED] HybridRetriever test")


def test_context_builder():
    """Test context builder formatting."""
    cb = ContextBuilder()
    sample = {
        "chunks": [{"document": "GraphRAG is trust-aware.", "metadata": {"source_file": "doc1.pdf"}, "hybrid_score": 0.9}],
        "graph_context": {"nodes": [{"id": "GraphRAG", "label": "CONCEPT"}], "edges": []},
        "query_entities": ["GraphRAG"]
    }
    context = cb.build_context(sample)
    assert "RETRIEVED DOCUMENT CONTEXT" in context
    assert "doc1.pdf" in context
    print("[PASSED] ContextBuilder test")


def test_context_builder_includes_page_reference():
    context = ContextBuilder().build_context({
        "chunks": [{
            "document": "Page-specific evidence.",
            "metadata": {"source_file": "guide.pdf", "page_number": 4}
        }]
    })

    assert "[Source: guide.pdf, Page: 4]" in context
    print("[PASSED] ContextBuilder page citation test")


def test_followup_search_uses_bounded_conversation_context():
    retriever = VectorRetriever.__new__(VectorRetriever)
    history = [
        {"role": "user", "content": "Explain machine learning."},
        {"role": "assistant", "content": "Machine learning has supervised and unsupervised types."}
    ]

    followup = retriever._build_search_query("Explain the second type.", history)
    standalone = retriever._build_search_query("Define entropy.", history)

    assert "Machine learning" in followup
    assert "supervised and unsupervised" in followup
    assert "Explain the second type." in followup
    assert standalone == "Define entropy."
    print("[PASSED] Follow-up search context test")


def test_hybrid_retriever_bm25_reranks_exact_keyword_match():
    class VectorStub:
        def retrieve(self, *_args, **_kwargs):
            return [
                {
                    "id": "semantic",
                    "document": "A general discussion of the topic.",
                    "metadata": {"source_file": "guide.pdf"},
                    "similarity_score": 0.9,
                },
                {
                    "id": "lexical",
                    "document": "Neural networks have multiple processing layers.",
                    "metadata": {"source_file": "guide.pdf"},
                    "similarity_score": 0.8,
                },
            ]

    class GraphStub:
        def retrieve(self, *_args, **_kwargs):
            return {"chunk_scores": {}, "subgraph": {"nodes": [], "edges": []}}

    retriever = HybridRetriever(vector_retriever=VectorStub(), graph_retriever=GraphStub())
    result = retriever.retrieve("neural networks", top_k=2, alpha=1.0)

    assert result["chunks"][0]["id"] == "lexical"
    assert result["chunks"][0]["bm25_score"] == 1.0
    print("[PASSED] BM25 candidate reranking test")


def test_multi_document_balanced_retrieval_and_corpus_bm25():
    """Ensure multi-document queries return balanced chunks across selected filenames and corpus BM25 hits."""
    class ChromaStub:
        collection_name = "test_multi"

        def get_corpus_chunks(self, where=None, limit=800):
            return [
                {
                    "id": "a_bm25",
                    "document": "RAG-Sequence marginalizes over latent documents across the entire sequence.",
                    "metadata": {"source_file": "docA.pdf", "chunk_index": 2, "page_number": 3},
                },
                {
                    "id": "b_bm25",
                    "document": "GraphRAG builds hierarchical Leiden communities for global sensemaking.",
                    "metadata": {"source_file": "docB.pdf", "chunk_index": 4, "page_number": 5},
                },
            ]

    class VectorStub:
        chroma_manager = ChromaStub()

        def _normalize_query(self, q):
            return q

        def _build_search_query(self, q, chat_history=None):
            return q

        def _build_where_filter(self, document_id=None, filename=None, document_ids=None, filenames=None):
            files = filenames or ([filename] if filename else [])
            return ({"source_file": {"$in": files}} if len(files) > 1 else None), [], files

        def _is_reference_noise(self, _text):
            return False

        def retrieve(self, *_args, **_kwargs):
            return [
                {
                    "id": "a_vec_1",
                    "document": "RAG uses dense passage retrieval.",
                    "metadata": {"source_file": "docA.pdf", "chunk_index": 0, "page_number": 1},
                    "similarity_score": 0.92,
                },
                {
                    "id": "a_vec_2",
                    "document": "DPR initializes the retriever.",
                    "metadata": {"source_file": "docA.pdf", "chunk_index": 1, "page_number": 2},
                    "similarity_score": 0.89,
                },
            ]

    class GraphStub:
        def retrieve(self, *_args, **_kwargs):
            return {"chunk_scores": {}, "subgraph": {"nodes": [], "edges": []}}

    retriever = HybridRetriever(vector_retriever=VectorStub(), graph_retriever=GraphStub())
    result = retriever.retrieve(
        "Compare RAG-Sequence and Leiden communities",
        top_k=4,
        alpha=0.6,
        filenames=["docA.pdf", "docB.pdf"]
    )
    returned_files = {(c.get("metadata") or {}).get("source_file") for c in result["chunks"]}
    assert "docA.pdf" in returned_files
    assert "docB.pdf" in returned_files
    print("[PASSED] Multi-document balanced retrieval + corpus BM25 test")


def test_query_normalization_fixes_typos():
    vr = VectorRetriever.__new__(VectorRetriever)
    norm = vr._normalize_query("how does Pasage Retreival work in this papr?")
    assert "passage retrieval" in norm.lower()
    assert "paper" in norm.lower()
    print("[PASSED] Contextual query typo normalization test")


def test_prompt_builder():
    """Test Llama 3 prompt assembly."""
    pb = PromptBuilder()
    prompt = pb.build_prompt("What is GraphRAG?", "Context: GraphRAG is a framework.")
    assert "user_prompt" in prompt
    assert "full_prompt" in prompt
    assert "What is GraphRAG?" in prompt["user_prompt"]
    print("[PASSED] PromptBuilder test")


def test_graphrag_retriever_pipeline():
    """Test master retriever pipeline integration."""
    grr = GraphRAGRetriever()
    pipeline_res = grr.run_retrieval_pipeline("Explain GraphRAG retrieval", top_k=3, alpha=0.6)
    assert pipeline_res["query"] == "Explain GraphRAG retrieval"
    assert "context_string" in pipeline_res
    assert "prompt" in pipeline_res
    print("[PASSED] GraphRAGRetriever Pipeline Integration test")


if __name__ == "__main__":
    print("\nRunning Module 3 Unit & Integration Tests...\n" + "=" * 50)
    test_vector_retriever()
    test_graph_retriever()
    test_hybrid_retriever()
    test_context_builder()
    test_context_builder_includes_page_reference()
    test_followup_search_uses_bounded_conversation_context()
    test_hybrid_retriever_bm25_reranks_exact_keyword_match()
    test_prompt_builder()
    test_graphrag_retriever_pipeline()
    print("=" * 50 + "\nAll Module 3 Tests Passed Successfully!\n")
