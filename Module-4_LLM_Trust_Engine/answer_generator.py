"""
Module 4: LLM + Trust Engine
File: answer_generator.py
Purpose: Master orchestrator uniting LLM generation, Trust calculation, conflict resolution, and citation formatting.
"""

import re
import time
import sys
from pathlib import Path
from typing import Dict, Any, Optional, List

try:
    from .config import Module4Config
    from .ollama_client import OllamaClient
    from .trust_score import TrustEvaluator
    from .source_ranker import SourceRanker
    from .conflict_resolution import ConflictResolver
    from .citation_generator import CitationGenerator
    from .response_formatter import ResponseFormatter
    from .utils import llm_logger
except (ImportError, ValueError):
    try:
        import importlib
        _mod = importlib.import_module("Module-4_LLM_Trust_Engine.config")
        Module4Config = _mod.Module4Config
    except (ImportError, AttributeError):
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
    try:
        from utils import llm_logger
    except (ImportError, AttributeError):
        import importlib.util
        _ut_path = Path(__file__).resolve().parent / "utils.py"
        _spec = importlib.util.spec_from_file_location("mod4_utils", _ut_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        llm_logger = getattr(_mod, "llm_logger")


class AnswerGenerator:
    """Master class executing the end-to-end GraphRAG LLM + Trust Engine pipeline.

    Attributes:
        ollama_client (OllamaClient): Ollama client instance.
        trust_evaluator (TrustEvaluator): 4-tier trust score evaluator.
        source_ranker (SourceRanker): Source ranker instance.
        conflict_resolver (ConflictResolver): Cross-document conflict resolver.
        citation_generator (CitationGenerator): Citation generator instance.
        response_formatter (ResponseFormatter): Frontend response formatter instance.
        retriever_pipeline (Optional[Any]): GraphRAGRetriever instance from Module 3.
    """

    def __init__(
        self,
        ollama_client: Optional[OllamaClient] = None,
        retriever_pipeline: Optional[Any] = None
    ) -> None:
        """Initialize AnswerGenerator pipeline components."""
        self.ollama_client = ollama_client or OllamaClient()
        self.trust_evaluator = TrustEvaluator()
        self.source_ranker = SourceRanker()
        self.conflict_resolver = ConflictResolver()
        self.citation_generator = CitationGenerator()
        self.response_formatter = ResponseFormatter()

        if retriever_pipeline is None:
            try:
                import importlib
                ret_mod = importlib.import_module("Module-3_GraphRAG_Retrieval.retriever")
                GraphRAGRetriever = getattr(ret_mod, "GraphRAGRetriever")
                self.retriever_pipeline = GraphRAGRetriever()
            except Exception as e:
                llm_logger.warning(f"Could not initialize GraphRAGRetriever from Module 3: {e}")
                self.retriever_pipeline = None
        else:
            self.retriever_pipeline = retriever_pipeline


    def generate_answer(
        self,
        query: str,
        retrieval_result: Optional[Dict[str, Any]] = None,
        top_k: int = 5,
        alpha: float = 0.6,
        document_id: Optional[str] = None,
        filename: Optional[str] = None,
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """Execute end-to-end question answering pipeline with trust evaluation.

        Args:
            query (str): User question text.
            retrieval_result (Optional[Dict[str, Any]]): Optional pre-computed retrieval dict from Module 3.
            top_k (int): Top-k retrieval cutoff.
            alpha (float): Hybrid vector/graph weight.
            document_id (Optional[str]): Optional document ID filter.
            filename (Optional[str]): Optional source filename filter.
            chat_history (Optional[List[Dict[str, str]]]): Recent conversation turns.

        Returns:
            Dict[str, Any]: Complete formatted answer dictionary.
        """
        start_time = time.time()
        llm_logger.info(
            "Generating answer (query_length=%s, document_filter=%s).",
            len(query),
            bool(document_id or filename)
        )

        # 1. Obtain Retrieval Results (Run Module 3 if not provided)
        if retrieval_result is None:
            if self.retriever_pipeline is not None:
                retrieval_result = self.retriever_pipeline.run_retrieval_pipeline(
                    query,
                    top_k=top_k,
                    alpha=alpha,
                    document_id=document_id,
                    filename=filename,
                    chat_history=chat_history
                )
            else:
                retrieval_result = {
                    "query": query,
                    "retrieved_chunks": [],
                    "graph_context": {"nodes": [], "edges": []},
                    "context_string": "No context available.",
                    "prompt": {"full_prompt": query, "system_prompt": ""}
                }

        chunks = retrieval_result.get("retrieved_chunks", [])
        graph_context = retrieval_result.get("graph_context", {})
        prompt_data = retrieval_result.get("prompt", {})
        context_string = retrieval_result.get("context_string", "")

        full_prompt = prompt_data.get("full_prompt", query)
        system_prompt = prompt_data.get("system_prompt", "")

        llm_logger.info(
            "Retrieved %s chunks for prompt (context_length=%s, prompt_length=%s).",
            len(chunks),
            len(context_string),
            len(full_prompt)
        )

        # 2. Rank Sources & Resolve Conflicts
        ranked_sources = self.source_ranker.rank_sources(chunks)
        conflict_info = self.conflict_resolver.resolve_conflicts(ranked_sources)
        citations = self.citation_generator.generate_citations(ranked_sources)

        # 3. Invoke LLM Answer Generation (or return explicit not-found message if no relevant evidence)
        has_explicit_vector_scores = any("vector_score" in c for c in ranked_sources)
        max_vector_score = (
            max(float(c.get("vector_score", 0.0)) for c in ranked_sources)
            if ranked_sources and has_explicit_vector_scores
            else 1.0
        )
        q_lower = query.lower()
        q_words = set(re.findall(r"[a-z]+", q_lower))
        broad_phrases = (
            "summary", "summarize", "overview", "objective", "purpose",
            "methodology", "method", "finding", "result", "limitation",
            "conclusion", "simple language", "explain the topic", "what is this document"
        )
        followup_words = {"it", "this", "that", "those", "these"}
        is_broad_or_followup = (
            any(phrase in q_lower for phrase in broad_phrases)
            or (bool(chat_history) and bool(q_words & followup_words))
        )

        if not ranked_sources:
            raw_answer = "The uploaded documents do not contain sufficient information to answer this question."
            llm_logger.warning("No chunks retrieved for query (document_filter=%s).", bool(filename or document_id))
        elif has_explicit_vector_scores and max_vector_score < 0.145 and not is_broad_or_followup:
            raw_answer = "The uploaded documents do not contain sufficient information to answer this question."
            llm_logger.info(
                "Retrieved chunks below semantic relevance threshold (max_vector_score=%.4f).",
                max_vector_score
            )
        else:
            raw_answer = self.ollama_client.generate(full_prompt, system_prompt=system_prompt)
            raw_answer = self.citation_generator.validate_inline_citations(raw_answer, ranked_sources)
            if citations and not self.citation_generator.has_valid_inline_citations(raw_answer):
                llm_logger.warning("Generated answer had no verified inline citations; requesting one grounded revision.")
                allowed_citations = ", ".join(
                    citation["formatted_citation"] for citation in citations
                )
                citation_prompt = (
                    f"{full_prompt}\n\n"
                    "CITATION REPAIR: Revise the draft below using only the retrieved document excerpts. "
                    "Every factual sentence must include an exact source label from this allowed list: "
                    f"{allowed_citations}. Do not invent labels or facts. If the excerpts do not support the answer, "
                    "return only: 'The uploaded documents do not contain sufficient information to answer this question.'"
                    f"\n\nDRAFT TO REVISE:\n{raw_answer}"
                )
                raw_answer = self.ollama_client.generate(citation_prompt, system_prompt=system_prompt)
                raw_answer = self.citation_generator.validate_inline_citations(raw_answer, ranked_sources)
                if not self.citation_generator.has_valid_inline_citations(raw_answer):
                    raw_answer = "The uploaded documents do not contain sufficient information to answer this question."
            llm_logger.info(f"LLM final answer length: {len(raw_answer)} chars.")

        # 4. Evaluate Trust Score (40% SemSim, 30% SourceRel, 20% GraphCons, 10% CitCov)
        trust_evaluation = self.trust_evaluator.evaluate_trust(
            retrieved_chunks=ranked_sources,
            graph_context=graph_context,
            generated_answer=raw_answer,
            citations=citations
        )

        processing_time_ms = (time.time() - start_time) * 1000.0

        # 5. Format Output Object
        final_output = self.response_formatter.format_frontend_response(
            query=query,
            answer=raw_answer,
            trust_evaluation=trust_evaluation,
            citations=citations,
            ranked_sources=ranked_sources,
            conflict_info=conflict_info,
            processing_time_ms=processing_time_ms
        )

        llm_logger.info(f"Answer generation completed in {processing_time_ms:.2f} ms with Trust Score {trust_evaluation['trust_percentage']}%.")
        return final_output


if __name__ == "__main__":
    generator = AnswerGenerator()
    result = generator.generate_answer("How does Adaptive Living GraphRAG evaluate trust score?")
    print("\nAnswerGenerator Final Output Preview:\n" + "=" * 50)
    print("Answer:", result["answer"][:200])
    print("Trust Score:", result["trust_percentage"], "%")
