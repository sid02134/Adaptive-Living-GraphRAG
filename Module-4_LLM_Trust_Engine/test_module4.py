"""
Module 4: LLM + Trust Engine
File: test_module4.py
Purpose: Unit and integration tests for Module 4 components.
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import importlib

try:
    mod4_cfg = importlib.import_module("Module-4_LLM_Trust_Engine.config")
    Module4Config = getattr(mod4_cfg, "Module4Config")
    mod4_oc = importlib.import_module("Module-4_LLM_Trust_Engine.ollama_client")
    OllamaClient = getattr(mod4_oc, "OllamaClient")
    mod4_te = importlib.import_module("Module-4_LLM_Trust_Engine.trust_score")
    TrustEvaluator = getattr(mod4_te, "TrustEvaluator")
    mod4_sr = importlib.import_module("Module-4_LLM_Trust_Engine.source_ranker")
    SourceRanker = getattr(mod4_sr, "SourceRanker")
    mod4_cr = importlib.import_module("Module-4_LLM_Trust_Engine.conflict_resolution")
    ConflictResolver = getattr(mod4_cr, "ConflictResolver")
    mod4_cg = importlib.import_module("Module-4_LLM_Trust_Engine.citation_generator")
    CitationGenerator = getattr(mod4_cg, "CitationGenerator")
    mod4_rf = importlib.import_module("Module-4_LLM_Trust_Engine.response_formatter")
    ResponseFormatter = getattr(mod4_rf, "ResponseFormatter")
    mod4_ag = importlib.import_module("Module-4_LLM_Trust_Engine.answer_generator")
    AnswerGenerator = getattr(mod4_ag, "AnswerGenerator")
except Exception:
    import importlib.util
    if "Module-4_LLM_Trust_Engine.config" in sys.modules:
        Module4Config = sys.modules["Module-4_LLM_Trust_Engine.config"].Module4Config
    else:
        _cfg_path = Path(__file__).resolve().parent / "config.py"
        _spec = importlib.util.spec_from_file_location("Module-4_LLM_Trust_Engine.config", _cfg_path)
        _mod = importlib.util.module_from_spec(_spec)
        sys.modules["Module-4_LLM_Trust_Engine.config"] = _mod
        _spec.loader.exec_module(_mod)
        Module4Config = _mod.Module4Config
    from ollama_client import OllamaClient
    from trust_score import TrustEvaluator
    from source_ranker import SourceRanker
    from conflict_resolution import ConflictResolver
    from citation_generator import CitationGenerator
    from response_formatter import ResponseFormatter
    from answer_generator import AnswerGenerator



def test_ollama_client():
    """Test Ollama client fallback generation."""
    client = OllamaClient()
    response = client.generate("Test prompt query")
    assert isinstance(response, str)
    assert len(response) > 0
    print("\n[PASSED] OllamaClient test")


def test_trust_evaluator_formula():
    """Test exact 4-tier trust score formula calculation."""
    evaluator = TrustEvaluator()
    chunks = [{"hybrid_score": 0.8, "metadata": {"source_file": "doc1.pdf"}}]
    graph_ctx = {"nodes": [{"id": "N1"}], "edges": [{"source": "N1", "target": "N2"}]}
    answer = "GraphRAG is a framework [Source: doc1.pdf]."
    citations = [{"source_file": "doc1.pdf", "formatted_citation": "[Source: doc1.pdf]"}]

    eval_result = evaluator.evaluate_trust(chunks, graph_ctx, answer, citations)
    assert "trust_score" in eval_result
    assert "trust_percentage" in eval_result
    assert "metric_breakdown" in eval_result

    bd = eval_result["metric_breakdown"]
    assert "semantic_similarity" in bd
    assert "source_reliability" in bd
    assert "graph_consistency" in bd
    assert "citation_coverage" in bd
    assert bd["citation_coverage"] == 100.0

    unverified = evaluator.evaluate_trust(
        chunks,
        graph_ctx,
        "GraphRAG is a framework [Source: fabricated.pdf].",
        citations
    )
    assert unverified["metric_breakdown"]["citation_coverage"] == 0.0
    partial = evaluator.evaluate_trust(
        chunks,
        graph_ctx,
        "One supported claim [Source: doc1.pdf]. Another unreferenced statement.",
        citations
    )
    assert partial["metric_breakdown"]["citation_coverage"] == 50.0

    print("[PASSED] TrustEvaluator formula test")


def test_source_ranker():
    """Test source ranking logic."""
    ranker = SourceRanker()
    chunks = [
        {"id": "c1", "hybrid_score": 0.5, "metadata": {"source_file": "a.txt"}},
        {"id": "c2", "hybrid_score": 0.9, "metadata": {"source_file": "b.pdf"}}
    ]
    ranked = ranker.rank_sources(chunks)
    assert len(ranked) == 2
    assert ranked[0]["id"] == "c2"
    print("[PASSED] SourceRanker test")


def test_conflict_resolver():
    """Test conflict detection and resolution."""
    resolver = ConflictResolver()
    chunks = [
        {"id": "c1", "document": "The service is available for document processing."},
        {"id": "c2", "document": "The service is not available for document processing."}
    ]
    res = resolver.resolve_conflicts(chunks)
    assert res["conflict_detected"] is True
    assert res["conflicting_pairs"]

    unrelated = resolver.resolve_conflicts([
        {"id": "c1", "document": "The payment system is available."},
        {"id": "c2", "document": "The export service is not supported."}
    ])
    assert unrelated["conflict_detected"] is False
    print("[PASSED] ConflictResolver test")


def test_citation_generator():
    """Test citation string formatting."""
    cg = CitationGenerator()
    chunks = [{"id": "chk_01", "hybrid_score": 0.85, "metadata": {"source_file": "sample.pdf"}}]
    cits = cg.generate_citations(chunks)
    assert len(cits) == 1
    assert "sample.pdf" in cits[0]["formatted_citation"]
    print("[PASSED] CitationGenerator test")


def test_citation_generator_page_and_inline_validation():
    generator = CitationGenerator()
    chunks = [{
        "id": "chunk-1",
        "metadata": {"filename": "guide.pdf", "page_number": 7}
    }]
    citations = generator.generate_citations(chunks)
    answer = (
        "Supported claim [Source: guide.pdf, Page: 7]. "
        "Unsupported claim [Source: invented.pdf, Page: 99]."
    )

    validated = generator.validate_inline_citations(answer, chunks)

    assert citations[0]["page_number"] == 7
    assert citations[0]["formatted_citation"] == "[Source: guide.pdf, Page: 7]"
    assert "[Source: guide.pdf, Page: 7]" in validated
    assert "invented.pdf" not in validated
    print("[PASSED] Citation page and validation test")


def test_response_formatter():
    """Test frontend response object formatting."""
    formatter = ResponseFormatter()
    res = formatter.format_frontend_response(
        query="What is GraphRAG?",
        answer="GraphRAG integrates Knowledge Graphs with Vector Search.",
        trust_evaluation={"trust_score": 0.9, "trust_percentage": 90.0, "confidence_level": "High Confidence", "metric_breakdown": {}},
        citations=[],
        ranked_sources=[],
        conflict_info={"conflict_detected": False, "resolution_notes": "None"}
    )
    assert res["query"] == "What is GraphRAG?"
    assert res["trust_percentage"] == 90.0
    print("[PASSED] ResponseFormatter test")


def test_answer_generator_pipeline():
    """Test complete AnswerGenerator integration."""
    ag = AnswerGenerator()
    res = ag.generate_answer("How does GraphRAG process documents?")
    assert "answer" in res
    assert "trust_score" in res
    assert "markdown_response" in res
    print("[PASSED] AnswerGenerator Integration test")


def test_answer_generator_repairs_or_abstains_without_verified_citations():
    class OllamaStub:
        def __init__(self, outputs):
            self.outputs = outputs
            self.calls = 0

        def generate(self, *_args, **_kwargs):
            output = self.outputs[self.calls]
            self.calls += 1
            return output

    retrieval = {
        "retrieved_chunks": [{
            "id": "chunk-1",
            "document": "A verified fact.",
            "metadata": {"source_file": "guide.pdf", "page_number": 1},
            "vector_score": 0.9,
            "hybrid_score": 0.9,
        }],
        "graph_context": {"nodes": [], "edges": []},
        "context_string": "[Source: guide.pdf, Page: 1]\nA verified fact.",
        "prompt": {"full_prompt": "Question with evidence.", "system_prompt": ""},
    }

    ollama = OllamaStub(["A fact without citation.", "A fact. [Source: guide.pdf, Page: 1]"])
    generator = AnswerGenerator(ollama_client=ollama, retriever_pipeline=object())
    repaired = generator.generate_answer("Question?", retrieval_result=retrieval)
    assert ollama.calls == 2
    assert "[Source: guide.pdf, Page: 1]" in repaired["answer"]

    ollama = OllamaStub(["Draft without citation.", "Still no citation."])
    generator = AnswerGenerator(ollama_client=ollama, retriever_pipeline=object())
    abstained = generator.generate_answer("Question?", retrieval_result=retrieval)
    assert abstained["answer"] == (
        "The uploaded documents do not contain sufficient information to answer this question."
    )
    print("[PASSED] Citation repair and abstention test")


def test_supported_partial_unsupported_and_contradiction_cleanup():
    """Regression test for supported, partial, unsupported, invalid-citation, and trailing-fallback cleanup."""
    class OllamaStub:
        def __init__(self, outputs):
            self.outputs = outputs
            self.calls = 0

        def generate(self, *_args, **_kwargs):
            out = self.outputs[self.calls]
            self.calls += 1
            return out

    retrieval = {
        "retrieved_chunks": [{
            "id": "chunk-1",
            "document": "GraphRAG uses Neo4j for entity relationships and ChromaDB for dense vectors.",
            "metadata": {"source_file": "arch.pdf", "page_number": 5},
            "vector_score": 0.85,
            "hybrid_score": 0.85,
        }],
        "graph_context": {"nodes": [], "edges": []},
        "context_string": "[Source: arch.pdf, Page: 5]\nGraphRAG uses Neo4j...",
        "prompt": {"full_prompt": "How does GraphRAG store data?", "system_prompt": ""},
    }

    # 1. Supported answer with contradictory trailing refusal stripped cleanly
    ollama = OllamaStub([
        "GraphRAG stores entities in Neo4j and embeddings in ChromaDB [arch.pdf, Page 5].\n"
        "I couldn't find this information in the uploaded document."
    ])
    generator = AnswerGenerator(ollama_client=ollama, retriever_pipeline=object())
    supported = generator.generate_answer("How does GraphRAG store data?", retrieval_result=retrieval)
    assert "[Source: arch.pdf, Page: 5]" in supported["answer"]
    assert "couldn't find this information" not in supported["answer"].lower()
    assert supported["conflict_resolution"]["verification"]["status"] == "supported"

    # 2. Partially supported answer keeps established facts and gap statement
    ollama = OllamaStub([
        "GraphRAG uses Neo4j for entity storage [Source: arch.pdf, Page: 5]. "
        "The exact benchmark latency numbers are not specified in this excerpt."
    ])
    generator = AnswerGenerator(ollama_client=ollama, retriever_pipeline=object())
    partial = generator.generate_answer("How does GraphRAG store data and what is the latency?", retrieval_result=retrieval)
    assert "Neo4j" in partial["answer"]
    assert "not specified" in partial["answer"]

    # 3. Unsupported query with low vector similarity returns abstention directly
    low_retrieval = {
        "retrieved_chunks": [{
            "id": "chunk-1",
            "document": "GraphRAG uses Neo4j.",
            "metadata": {"source_file": "arch.pdf", "page_number": 5},
            "vector_score": 0.08,
            "hybrid_score": 0.08,
        }],
        "graph_context": {"nodes": [], "edges": []},
        "context_string": "",
        "prompt": {"full_prompt": "", "system_prompt": ""},
    }
    unsupported = generator.generate_answer("What was the 2024 stock price?", retrieval_result=low_retrieval)
    assert "do not contain sufficient information" in unsupported["answer"].lower()
    print("[PASSED] Supported, partial, unsupported, and contradiction cleanup test")


if __name__ == "__main__":
    print("\nRunning Module 4 Unit & Integration Tests...\n" + "=" * 50)
    test_ollama_client()
    test_trust_evaluator_formula()
    test_source_ranker()
    test_conflict_resolver()
    test_citation_generator()
    test_citation_generator_page_and_inline_validation()
    test_response_formatter()
    test_answer_generator_pipeline()
    test_answer_generator_repairs_or_abstains_without_verified_citations()
    print("=" * 50 + "\nAll Module 4 Tests Passed Successfully!\n")
