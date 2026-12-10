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

    def retrieve(
        self,
        query: str,
        top_k: int = Module3Config.TOP_K,
        alpha: Optional[float] = None,
        document_id: Optional[str] = None,
        filename: Optional[str] = None,
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """Perform hybrid retrieval combining vector similarity and graph subgraphs.

        Args:
            query (str): User query string.
            top_k (int): Number of top results to return.
            alpha (Optional[float]): Optional runtime override for hybrid alpha weight.
            document_id (Optional[str]): Optional document_id metadata filter.
            filename (Optional[str]): Optional source filename metadata filter.
            chat_history (Optional[List[Dict[str, str]]]): Recent conversation turns.

        Returns:
            Dict[str, Any]: Structured hybrid retrieval output containing ranked items and graph subgraphs.
        """
        effective_alpha = self.alpha if alpha is None else max(0.0, min(1.0, alpha))
        has_doc_filter = bool(document_id or filename)
        effective_top_k = max(top_k, 10) if has_doc_filter else top_k
        logger.info(
            "Executing hybrid retrieval (query_length=%s, top_k=%s, alpha=%s, document_filter=%s)",
            len(query),
            effective_top_k,
            effective_alpha,
            has_doc_filter
        )

        # 1. Execute Vector & Graph Retrievals
        vector_results = self.vector_retriever.retrieve(
            query,
            top_k=effective_top_k if has_doc_filter else effective_top_k * 2,
            document_id=document_id,
            filename=filename,
            chat_history=chat_history
        )
        graph_results = self.graph_retriever.retrieve(query, top_k=effective_top_k * 2)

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

        graph_chunk_scores = graph_results.get("chunk_scores", {})
        for cid, g_score in graph_chunk_scores.items():
            if cid in chunk_map:
                chunk_map[cid]["graph_score"] = float(g_score)

        # 3. Calculate Hybrid Score for each chunk
        combined_chunks = list(chunk_map.values())
        bm25_scores = self._bm25_scores(query, combined_chunks)
        for item in combined_chunks:
            v_s = item["vector_score"]
            g_s = item["graph_score"]
            graph_vector_score = (effective_alpha * v_s) + ((1.0 - effective_alpha) * g_s)
            lexical_score = bm25_scores.get(item["id"], 0.0)
            h_s = (0.85 * graph_vector_score) + (0.15 * lexical_score)
            item["hybrid_score"] = round(float(h_s), 4)
            item["bm25_score"] = round(float(lexical_score), 4)

        # 4. Re-rank, deduplicate, and order document chunks cleanly
        combined_chunks.sort(key=lambda x: x["hybrid_score"], reverse=True)
        deduped = self._deduplicate_chunks(combined_chunks)
        top_chunks = deduped[:effective_top_k]

        # When filtering to a single document, ordering selected excerpts by chunk_index makes narrative flow clearer
        if has_doc_filter:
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
