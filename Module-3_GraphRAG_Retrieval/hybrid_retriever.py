"""
Module 3: GraphRAG Retrieval
File: hybrid_retriever.py
Purpose: Perform weighted hybrid score fusion combining vector search and graph search.
"""

import math
import re
import sys
from typing import List, Dict, Any, Optional
from pathlib import Path
try:
    from .config import Module3Config
    from .vector_retriever import VectorRetriever
    from .graph_retriever import GraphRetriever
    from .utils import logger, normalize_scores
except (ImportError, ValueError):
    try:
        import importlib
        _mod = importlib.import_module("Module-3_GraphRAG_Retrieval.config")
        Module3Config = _mod.Module3Config
    except (ImportError, AttributeError):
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
    try:
        from utils import logger, normalize_scores
    except (ImportError, AttributeError):
        import importlib.util
        _ut_path = Path(__file__).resolve().parent / "utils.py"
        _spec = importlib.util.spec_from_file_location("module3_utils", _ut_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        logger = getattr(_mod, "logger")
        normalize_scores = getattr(_mod, "normalize_scores")



class HybridRetriever:
    """Combines vector similarity scores and graph relevance scores into a weighted hybrid score.

    Formula:
        S_hybrid = alpha * S_vector + (1 - alpha) * S_graph

    Attributes:
        vector_retriever (VectorRetriever): Vector search retriever.
        graph_retriever (GraphRetriever): Knowledge graph search retriever.
        alpha (float): Weighting coefficient in [0.0, 1.0].
    """

    def __init__(
        self,
        vector_retriever: Optional[VectorRetriever] = None,
        graph_retriever: Optional[GraphRetriever] = None,
        alpha: float = Module3Config.HYBRID_ALPHA
    ) -> None:
        """Initialize HybridRetriever.

        Args:
            vector_retriever (Optional[VectorRetriever]): Vector search instance.
            graph_retriever (Optional[GraphRetriever]): Graph search instance.
            alpha (float): Weight alpha for vector similarity score. Defaults to 0.6.
        """
        self.vector_retriever = vector_retriever or VectorRetriever()
        self.graph_retriever = graph_retriever or GraphRetriever()
        self.alpha = max(0.0, min(1.0, alpha))

    def _deduplicate_chunks(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove exact and near-duplicate text chunks while preserving highest-scoring entry."""
        unique: List[Dict[str, Any]] = []
        seen_signatures = set()
        for item in chunks:
            text = " ".join(str(item.get("document", "")).lower().split())
            if not text:
                continue
            sig = text[:180]
            if sig in seen_signatures:
                continue
            seen_signatures.add(sig)
            unique.append(item)
        return unique

    def _bm25_scores(self, query: str, chunks: List[Dict[str, Any]]) -> Dict[str, float]:
        """Score the retrieved candidate set lexically using BM25."""
        query_terms = set(re.findall(r"\w+", query.lower()))
        tokenized = [
            re.findall(r"\w+", str(chunk.get("document", "")).lower())
            for chunk in chunks
        ]
        if not query_terms or not tokenized:
            return {}

        doc_frequency = {
            term: sum(1 for tokens in tokenized if term in set(tokens))
            for term in query_terms
        }
        average_length = sum(map(len, tokenized)) / len(tokenized) or 1.0
        scores = {}
        for chunk, tokens in zip(chunks, tokenized):
            term_frequencies = {term: tokens.count(term) for term in query_terms}
            score = 0.0
            for term, frequency in term_frequencies.items():
                if frequency == 0:
                    continue
                frequency_in_docs = doc_frequency[term]
                inverse_frequency = math.log(
                    1 + (len(tokenized) - frequency_in_docs + 0.5) / (frequency_in_docs + 0.5)
                )
                denominator = frequency + 1.5 * (1 - 0.75 + 0.75 * len(tokens) / average_length)
                score += inverse_frequency * frequency * 2.5 / denominator
            scores[chunk["id"]] = score

        maximum = max(scores.values(), default=0.0)
        if maximum > 0:
            scores = {chunk_id: score / maximum for chunk_id, score in scores.items()}
        return scores

    def _keyword_coverage_score(self, query: str, text: str) -> float:
        """Compute lightweight query-term and bigram coverage for cross-chunk reranking."""
        stop_words = {
            "what", "which", "where", "when", "who", "how", "why", "the", "and", "for",
            "are", "was", "were", "with", "from", "this", "that", "into", "explain",
            "tell", "describe", "compare", "between", "does", "about", "your", "have"
        }
        tokens = [t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) > 2 and t not in stop_words]
        if not tokens:
            return 0.0
        doc_lower = text.lower()
        doc_tokens = set(re.findall(r"[a-z0-9]+", doc_lower))
        unigram_hits = sum(1 for t in tokens if t in doc_tokens) / len(tokens)
        if len(tokens) < 2:
            return unigram_hits
        bigrams = [f"{tokens[i]} {tokens[i + 1]}" for i in range(len(tokens) - 1)]
        bigram_hits = sum(1 for bg in bigrams if bg in doc_lower) / len(bigrams)
        return round((0.7 * unigram_hits) + (0.3 * bigram_hits), 4)

    def retrieve(
        self,
        query: str,
        top_k: int = Module3Config.TOP_K,
        alpha: Optional[float] = None,
        document_id: Optional[str] = None,
        filename: Optional[str] = None,
        chat_history: Optional[List[Dict[str, str]]] = None,
        document_ids: Optional[List[str]] = None,
        filenames: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Perform hybrid retrieval combining vector similarity, BM25 lexical matching, and graph subgraphs."""
        effective_alpha = self.alpha if alpha is None else max(0.0, min(1.0, alpha))
        merged_doc_ids = list(dict.fromkeys([d for d in (document_ids or []) if d] + ([document_id] if document_id else [])))
        merged_filenames = list(dict.fromkeys([f for f in (filenames or []) if f] + ([filename] if filename else [])))
        target_doc_count = max(len(merged_doc_ids), len(merged_filenames))
        has_doc_filter = target_doc_count > 0
        effective_top_k = max(top_k, 10) if has_doc_filter else max(top_k, 6)

        normalized_query = (
            self.vector_retriever._normalize_query(query)
            if hasattr(self.vector_retriever, "_normalize_query")
            else query
        )
        search_query = (
            self.vector_retriever._build_search_query(query, chat_history)
            if hasattr(self.vector_retriever, "_build_search_query")
            else normalized_query
        )

        logger.info(
            "Executing hybrid retrieval (query_length=%s, top_k=%s, alpha=%s, document_filter=%s, multi_doc=%s)",
            len(query),
            effective_top_k,
            effective_alpha,
            has_doc_filter,
            target_doc_count > 1
        )

        # 1. Execute Vector & Graph Retrievals
        try:
            vector_results = self.vector_retriever.retrieve(
                query,
                top_k=effective_top_k if has_doc_filter else effective_top_k * 2,
                document_id=document_id,
                filename=filename,
                chat_history=chat_history,
                document_ids=document_ids,
                filenames=filenames,
            )
        except TypeError:
            vector_results = self.vector_retriever.retrieve(
                query,
                top_k=effective_top_k if has_doc_filter else effective_top_k * 2,
                document_id=document_id,
                filename=filename,
                chat_history=chat_history,
            )
        graph_results = self.graph_retriever.retrieve(normalized_query, top_k=effective_top_k * 2)

        # 2. Combine & Score Chunks (preserve only real retrieved document chunks)
        chunk_map = {}  # chunk_id -> dict item

        for item in vector_results:
            cid = item["id"]
            v_score = float(item.get("similarity_score", 0.5))
            chunk_map[cid] = {
                "id": cid,
                "document": item.get("document", ""),
                "metadata": item.get("metadata", {}),
                "vector_score": v_score,
                "graph_score": 0.0,
                "hybrid_score": 0.0
            }

        # 2b. Corpus-level BM25 retrieval over filtered/available chunks so exact keyword matches aren't missed
        chroma_mgr = getattr(self.vector_retriever, "chroma_manager", None)
        if chroma_mgr is not None and hasattr(chroma_mgr, "get_corpus_chunks"):
            where = None
            if hasattr(self.vector_retriever, "_build_where_filter"):
                where, _, _ = self.vector_retriever._build_where_filter(
                    document_id=document_id,
                    filename=filename,
                    document_ids=document_ids,
                    filenames=filenames,
                )
            corpus_chunks = chroma_mgr.get_corpus_chunks(where=where, limit=800)
            if not corpus_chunks and merged_filenames:
                fallback_w = (
                    {"source_file": merged_filenames[0]}
                    if len(merged_filenames) == 1
                    else {"source_file": {"$in": merged_filenames}}
                )
                corpus_chunks = chroma_mgr.get_corpus_chunks(where=fallback_w, limit=800)
            if corpus_chunks:
                corpus_bm25 = self._bm25_scores(search_query, corpus_chunks)
                ranked_bm25 = sorted(
                    corpus_chunks,
                    key=lambda c: corpus_bm25.get(c["id"], 0.0),
                    reverse=True
                )
                for item in ranked_bm25[:max(effective_top_k, 8)]:
                    bm_val = corpus_bm25.get(item["id"], 0.0)
                    if bm_val <= 0.15:
                        continue
                    is_ref = (
                        hasattr(self.vector_retriever, "_is_reference_noise")
                        and "reference" not in query.lower()
                        and self.vector_retriever._is_reference_noise(item.get("document", ""))
                    )
                    if is_ref:
                        continue
                    cid = item["id"]
                    if cid not in chunk_map:
                        chunk_map[cid] = {
                            "id": cid,
                            "document": item.get("document", ""),
                            "metadata": item.get("metadata", {}),
                            "vector_score": round(0.30 * bm_val, 4),
                            "graph_score": 0.0,
                            "hybrid_score": 0.0
                        }

        graph_chunk_scores = graph_results.get("chunk_scores", {})
        for cid, g_score in graph_chunk_scores.items():
            if cid in chunk_map:
                chunk_map[cid]["graph_score"] = float(g_score)

        # 3. Calculate Hybrid Score + Lightweight Reranking across candidates
        combined_chunks = list(chunk_map.values())
        bm25_scores = self._bm25_scores(search_query, combined_chunks)
        for item in combined_chunks:
            v_s = item["vector_score"]
            g_s = item["graph_score"]
            graph_vector_score = (effective_alpha * v_s) + ((1.0 - effective_alpha) * g_s)
            lexical_score = bm25_scores.get(item["id"], 0.0)
            coverage_score = self._keyword_coverage_score(normalized_query, item.get("document", ""))
            h_s = (0.78 * graph_vector_score) + (0.15 * lexical_score) + (0.07 * coverage_score)
            item["hybrid_score"] = round(float(h_s), 4)
            item["bm25_score"] = round(float(lexical_score), 4)
            item["rerank_score"] = round(float(h_s), 4)

        # 4. Re-rank, deduplicate, and preserve balanced multi-document coverage cleanly
        combined_chunks.sort(key=lambda x: x["hybrid_score"], reverse=True)
        deduped = self._deduplicate_chunks(combined_chunks)

        if target_doc_count > 1:
            selected: List[Dict[str, Any]] = []
            selected_ids = set()
            by_doc: Dict[str, List[Dict[str, Any]]] = {}
            for chunk in deduped:
                meta = chunk.get("metadata", {}) or {}
                doc_key = str(meta.get("filename") or meta.get("source_file") or meta.get("document_id") or "unknown")
                by_doc.setdefault(doc_key, []).append(chunk)
            quota = max(2, effective_top_k // max(1, len(by_doc)))
            for doc_chunks in by_doc.values():
                for ch in doc_chunks[:quota]:
                    if ch["id"] not in selected_ids:
                        selected.append(ch)
                        selected_ids.add(ch["id"])
            for ch in deduped:
                if len(selected) >= effective_top_k:
                    break
                if ch["id"] not in selected_ids:
                    selected.append(ch)
                    selected_ids.add(ch["id"])
            top_chunks = selected[:effective_top_k]
        else:
            top_chunks = deduped[:effective_top_k]

        # When filtering to a single document, ordering selected excerpts by chunk_index makes narrative flow clearer
        if target_doc_count == 1:
            top_chunks.sort(key=lambda x: int((x.get("metadata") or {}).get("chunk_index", 0)))

        logger.info(
            "Hybrid retrieval completed. Selected %s chunk(s).",
            len(top_chunks)
        )
        return {
            "query": query,
            "top_k": effective_top_k,
            "alpha": effective_alpha,
            "chunks": top_chunks,
            "graph_context": graph_results.get("subgraph", {"nodes": [], "edges": []}),
            "query_entities": graph_results.get("query_entities", [])
        }


if __name__ == "__main__":
    retriever = HybridRetriever()
    out = retriever.retrieve("Explain how GraphRAG fuses vector search and knowledge graphs.")
    print("Hybrid Retriever Top Items:", len(out["chunks"]))
