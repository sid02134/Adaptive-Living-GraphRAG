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


    def _strip_contradictory_fallback(self, answer: str) -> str:
        """Remove contradictory trailing 'not found' disclaimers when substantive content was generated."""
        if not answer or not answer.strip():
            return answer
        lines = [line.rstrip() for line in answer.strip().splitlines()]
        fallback_prefixes = (
            "couldn't find this information in the uploaded document",
            "i couldn't find this information in the uploaded document",
            "could not find this information in the uploaded document",
            "i could not find this information in the uploaded document",
            "the uploaded documents do not contain sufficient information to answer this question",
        )
        # Drop trailing lines only when they are generic boilerplate refusals (never partial-gap explanations)
        partial_gap_cues = ("however", "regarding", "as for", "except for", "on the other hand", "missing", "while the")
        while len(lines) > 1:
            last_clean = re.sub(r"^(?:note|disclaimer)\s*:\s*", "", lines[-1].strip(), flags=re.IGNORECASE).lower()
            if not last_clean:
                lines.pop()
                continue
            has_partial_cue = any(cue in last_clean for cue in partial_gap_cues)
            is_generic_refusal = any(prefix in last_clean for prefix in fallback_prefixes) and not has_partial_cue
            if is_generic_refusal and len("\n".join(lines[:-1]).strip()) > 60:
                lines.pop()
                continue
            break
        cleaned = "\n".join(lines).strip()
        # Also remove inline trailing full-question refusal appended cleanly at sentence boundary
        pattern = re.compile(
            r"(?<=[.!?])\s+(?:Note:\s*)?(?:I couldn't find this information in the uploaded document\.|The uploaded documents do not contain sufficient information to answer this question\.)\s*$",
            re.IGNORECASE,
        )
        if len(cleaned) > 140:
            candidate = pattern.sub("", cleaned).strip()
            if len(candidate) > 60:
                cleaned = candidate
        return cleaned

    def _verify_answer_grounding(
        self,
        answer: str,
        ranked_sources: List[Dict[str, Any]],
        citations: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Verify substantive sentences have supporting token overlap and valid citations."""
        cleaned_answer = (answer or "").strip()
        not_found_msg = "the uploaded documents do not contain sufficient information"
        is_pure_abstention = (
            not cleaned_answer
            or (not_found_msg in cleaned_answer.lower() and len(cleaned_answer) <= 130)
        )
        if is_pure_abstention:
            return {"status": "abstained", "supported_ratio": 0.0, "total_claims": 0, "supported_claims": 0}

        stop_words = {
            "the", "and", "for", "are", "was", "were", "has", "have", "had", "with",
            "from", "this", "that", "into", "can", "will", "its", "their", "they",
            "not", "yes", "also", "such", "more", "than", "based", "source", "page",
            "according", "document", "documents", "uploaded", "missing"
        }
        evidence_text = " ".join(str(s.get("document", "")).lower() for s in ranked_sources)
        evidence_terms = {t for t in re.findall(r"[a-z0-9]+", evidence_text) if len(t) > 2}

        sentences = [
            s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", answer)
            if s.strip() and not s.strip().startswith("#") and not s.strip().startswith("```")
        ]
        if not sentences:
            return {"status": "supported", "supported_ratio": 1.0, "total_claims": 0, "supported_claims": 0}

        gap_markers = (
            "not mention", "not provide", "not specified", "not specify",
            "not state", "not discuss", "not include", "no information",
            "do not contain", "does not contain", "missing from", "unavailable",
        )
        supported = 0
        evaluated = 0
        gap_sentences = 0
        for sent in sentences:
            cleaned_sent = re.sub(r"\[[^\]]+\]", "", sent).strip()
            sent_low = cleaned_sent.lower()
            terms = {t for t in re.findall(r"[a-z0-9]+", sent_low) if len(t) > 2 and t not in stop_words}
            if not terms:
                continue
            overlap = len(terms & evidence_terms) / len(terms)
            if overlap < 0.25 and any(m in sent_low for m in gap_markers):
                gap_sentences += 1
                continue
            evaluated += 1
            if overlap >= 0.25:
                supported += 1

        if evaluated == 0 and gap_sentences > 0:
            ratio = 0.0
            evaluated = gap_sentences
        else:
            ratio = round(supported / evaluated, 4) if evaluated else 1.0
        has_citations = self.citation_generator.has_valid_inline_citations(answer) if citations else True
        status = "supported" if (ratio >= 0.5 and has_citations) else ("partial" if ratio > 0.2 else "unsupported")
        return {
            "status": status,
            "supported_ratio": ratio,
            "total_claims": evaluated,
            "supported_claims": supported,
            "has_valid_citations": has_citations,
        }

    def generate_answer(
        self,
        query: str,
        retrieval_result: Optional[Dict[str, Any]] = None,
        top_k: int = 5,
        alpha: float = 0.6,
        document_id: Optional[str] = None,
        filename: Optional[str] = None,
        chat_history: Optional[List[Dict[str, str]]] = None,
        document_ids: Optional[List[str]] = None,
        filenames: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Execute end-to-end question answering pipeline with trust evaluation."""
        start_time = time.time()
        has_filter = bool(document_id or filename or document_ids or filenames)
        llm_logger.info(
            "Generating answer (query_length=%s, document_filter=%s).",
            len(query),
            has_filter
        )

        # 1. Obtain Retrieval Results (Run Module 3 if not provided)
        if retrieval_result is None:
            if self.retriever_pipeline is not None:
                try:
                    retrieval_result = self.retriever_pipeline.run_retrieval_pipeline(
                        query,
                        top_k=top_k,
                        alpha=alpha,
                        document_id=document_id,
                        filename=filename,
                        chat_history=chat_history,
                        document_ids=document_ids,
                        filenames=filenames,
                    )
                except TypeError:
                    retrieval_result = self.retriever_pipeline.run_retrieval_pipeline(
                        query,
                        top_k=top_k,
                        alpha=alpha,
                        document_id=document_id,
                        filename=filename,
                        chat_history=chat_history,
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
            raw_answer = self._strip_contradictory_fallback(raw_answer)
            raw_answer = self.citation_generator.validate_inline_citations(raw_answer, ranked_sources)
            if citations and not self.citation_generator.has_valid_inline_citations(raw_answer):
                first_draft = raw_answer
                llm_logger.warning("Generated answer had no verified inline citations; requesting one grounded revision.")
                allowed_citations = ", ".join(
                    citation["formatted_citation"] for citation in citations
                )
                citation_prompt = (
                    f"{full_prompt}\n\n"
                    "CITATION REPAIR: Revise the draft below using only the retrieved document excerpts. "
                    "Preserve every supported answer detail and explicitly mention any requested information that is missing from the excerpts. "
                    "Every factual sentence must include an exact source label from this allowed list: "
                    f"{allowed_citations}. Do not invent labels or facts. ONLY if none of the question can be answered from the excerpts, "
                    "return: 'The uploaded documents do not contain sufficient information to answer this question.'"
                    f"\n\nDRAFT TO REVISE:\n{first_draft}"
                )
                raw_answer = self.ollama_client.generate(citation_prompt, system_prompt=system_prompt)
                raw_answer = self._strip_contradictory_fallback(raw_answer)
                raw_answer = self.citation_generator.validate_inline_citations(raw_answer, ranked_sources)
                if not self.citation_generator.has_valid_inline_citations(raw_answer):
                    grounding_check = self._verify_answer_grounding(raw_answer, ranked_sources, [])
                    if grounding_check["supported_claims"] >= 1 and grounding_check["supported_ratio"] >= 0.40 and len(raw_answer) >= 120:
                        top_label = citations[0]["formatted_citation"] if citations else ""
                        if top_label:
                            raw_answer = f"{raw_answer.rstrip()} {top_label}".strip()
                        llm_logger.info("Retained verified grounded answer and attached primary retrieved citation.")
                    else:
                        first_grounding = self._verify_answer_grounding(first_draft, ranked_sources, [])
                        if (
                            first_grounding.get("status") != "abstained"
                            and first_grounding["supported_claims"] >= 1
                            and first_grounding["supported_ratio"] >= 0.40
                            and len(first_draft) >= 120
                        ):
                            top_label = citations[0]["formatted_citation"] if citations else ""
                            raw_answer = f"{first_draft.rstrip()} {top_label}".strip() if top_label else first_draft
                            llm_logger.info("Restored verified partial/grounded first draft after over-aggressive citation abstention.")
                        else:
                            raw_answer = "The uploaded documents do not contain sufficient information to answer this question."
            llm_logger.info(f"LLM final answer length: {len(raw_answer)} chars.")

        verification_info = self._verify_answer_grounding(raw_answer, ranked_sources, citations)
        if isinstance(conflict_info, dict):
            conflict_info = {**conflict_info, "verification": verification_info}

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
