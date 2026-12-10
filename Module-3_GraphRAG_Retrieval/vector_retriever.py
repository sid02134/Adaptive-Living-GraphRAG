"""
Module 3: GraphRAG Retrieval
File: vector_retriever.py
Purpose: Retrieve top-k semantic text chunks from ChromaDB.
"""

import sys
from pathlib import Path
from typing import List, Dict, Any, Optional

try:
    from .config import Module3Config
    from .exceptions import VectorSearchError
    from .utils import logger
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
    try:
        from exceptions import VectorSearchError
    except (ImportError, AttributeError):
        import importlib.util
        _ex_path = Path(__file__).resolve().parent / "exceptions.py"
        _spec = importlib.util.spec_from_file_location("module3_exceptions", _ex_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        VectorSearchError = getattr(_mod, "VectorSearchError")
    try:
        from utils import logger
    except (ImportError, AttributeError):
        import importlib.util
        _ut_path = Path(__file__).resolve().parent / "utils.py"
        _spec = importlib.util.spec_from_file_location("module3_utils", _ut_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        logger = getattr(_mod, "logger")


class VectorRetriever:
    """Retrieves top-k relevant text chunks based on dense vector cosine similarity in ChromaDB.

    Attributes:
        embedding_generator (Any): Embedding generator instance.
        chroma_manager (Any): ChromaDB database manager instance.
    """

    def __init__(
        self,
        embedding_generator: Optional[Any] = None,
        chroma_manager: Optional[Any] = None
    ) -> None:
        """Initialize VectorRetriever.

        Args:
            embedding_generator (Optional[Any]): Generator instance for query embedding.
            chroma_manager (Optional[Any]): ChromaManager instance for database queries.
        """
        if embedding_generator is None:
            try:
                import importlib
                mod2 = importlib.import_module("Module-2_Knowledge_Representation.embedding_generator")
                EmbeddingGenerator = getattr(mod2, "EmbeddingGenerator")
                self.embedding_generator = EmbeddingGenerator()
            except Exception as e:
                logger.warning(f"Using default embedding generator import: {e}")
                self.embedding_generator = None
        else:
            self.embedding_generator = embedding_generator

        if chroma_manager is None:
            try:
                import importlib
                mod2 = importlib.import_module("Module-2_Knowledge_Representation.chroma_manager")
                ChromaManager = getattr(mod2, "ChromaManager")
                self.chroma_manager = ChromaManager()
            except Exception as e:
                logger.warning(f"Using default ChromaManager import: {e}")
                self.chroma_manager = None
        else:
            self.chroma_manager = chroma_manager

    def _build_search_query(
        self,
        query: str,
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """Add bounded conversation context to referential follow-up retrieval queries."""
        if not chat_history:
            return query

        q_lower = query.lower().strip()
        follow_up_markers = (
            "it", "this", "that", "they", "them", "those", "these",
            "its", "their", "former", "latter", "first", "second",
            "more", "simpler", "simple", "explain again", "elaborate",
            "what about", "how about", "why", "example", "step",
            "and the", "also explain"
        )
        has_marker = any(
            f" {marker}" in f" {q_lower} " or q_lower.startswith(marker)
            for marker in follow_up_markers
        )

        if has_marker:
            recent_turns = []
            for turn in chat_history[-4:]:
                role = "Assistant" if turn.get("role") == "assistant" else "User"
                content = str(turn.get("content", "")).strip()
                if content:
                    recent_turns.append(f"{role}: {content[:600]}")
            if recent_turns:
                return (
                    "Conversation context:\n"
                    + "\n".join(recent_turns)
                    + f"\nCurrent question: {query}"
                )
        return query

    def _is_reference_noise(self, text: str) -> bool:
        """Detect bibliography/reference-list chunks so summaries skip pure citation lists."""
        if not text:
            return True
        lower = text.lower()
        bracket_refs = sum(1 for i in range(1, 20) if f"[{i}]" in text)
        doi_hits = lower.count("doi") + lower.count("arxiv") + lower.count("ieee")
        return bracket_refs >= 3 or (doi_hits >= 3 and "references" in lower)

    def retrieve(
        self,
        query: str,
        top_k: int = Module3Config.TOP_K,
        document_id: Optional[str] = None,
        filename: Optional[str] = None,
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve top-k semantically relevant chunks for a user query string.

        Args:
            query (str): User query string.
            top_k (int): Number of top results to return.
            document_id (Optional[str]): Optional document_id metadata filter.
            filename (Optional[str]): Optional source filename metadata filter.
            chat_history (Optional[List[Dict[str, str]]]): Recent conversation turns for follow-up retrieval.

        Returns:
            List[Dict[str, Any]]: List of matching records containing id, document, metadata, distance, vector_score.

        Raises:
            VectorSearchError: If vector query execution fails.
        """
        if not query or not query.strip():
            return []

        try:
            collection_name = getattr(self.chroma_manager, "collection_name", "unknown")
            search_query = self._build_search_query(query, chat_history)
            logger.info(
                "Executing vector search (query_length=%s, search_query_length=%s, top_k=%s, "
                "collection=%s, document_filter=%s)",
                len(query),
                len(search_query),
                top_k,
                collection_name,
                bool(document_id or filename)
            )
            if self.embedding_generator is not None:
                query_vector = self.embedding_generator.generate_single_embedding(search_query)
            else:
                # Fallback dummy embedding vector if missing generator
                query_vector = [0.1] * 384

            if self.chroma_manager is not None:
                where: Optional[Dict[str, Any]] = None
                if document_id:
                    where = {"document_id": document_id}
                elif filename:
                    where = {"source_file": filename}

                effective_k = max(top_k, 10) if where else top_k
                results = self.chroma_manager.query_similarity(query_vector, n_results=effective_k, where=where)

                # Fallback to source_file filter when document_id is absent on older indexed chunks
                if not results and document_id and filename:
                    where = {"source_file": filename}
                    results = self.chroma_manager.query_similarity(query_vector, n_results=effective_k, where=where)

                # For document-filtered broad queries (summary/objective/methodology/limitations/findings/conclusion),
                # include representative beginning, middle, and ending chunks from the selected document.
                broad_terms = (
                    "summary", "summarize", "overview", "objective", "purpose",
                    "method", "methodology", "limitation", "finding", "conclusion",
                    "result", "simple", "explain", "this pdf", "this document", "uploaded"
                )
                if where and any(term in search_query.lower() for term in broad_terms):
                    if hasattr(self.chroma_manager, "get_document_chunks"):
                        all_doc_chunks = self.chroma_manager.get_document_chunks(where=where)
                        non_ref = [c for c in all_doc_chunks if not self._is_reference_noise(c.get("document", ""))]
                        pool = non_ref if non_ref else all_doc_chunks
                        if pool:
                            sample_indices = sorted({
                                0,
                                min(1, len(pool) - 1),
                                min(2, len(pool) - 1),
                                len(pool) // 3,
                                (2 * len(pool)) // 3,
                                max(0, len(pool) - 2),
                                len(pool) - 1,
                            })
                            sampled = [pool[idx] for idx in sample_indices]
                            seen_ids = {r.get("id") for r in results}
                            for sc in sampled:
                                if sc.get("id") not in seen_ids:
                                    # Keep conservative base score so true high-similarity hits remain prioritized
                                    sc["similarity_score"] = float(sc.get("similarity_score", 0.35))
                                    results.append(sc)
                                    seen_ids.add(sc.get("id"))

                # Filter out pure reference-list noise unless user explicitly asked about references
                if "reference" not in query.lower() and "bibliography" not in query.lower():
                    filtered = [r for r in results if not self._is_reference_noise(r.get("document", ""))]
                    if filtered:
                        results = filtered

                for r in results:
                    r["vector_score"] = r.get("similarity_score", 0.5)

                logger.info(
                    "Vector search retrieved %s chunk(s) from '%s'.",
                    len(results),
                    collection_name
                )
                return results
            else:
                logger.warning("ChromaManager not initialized. Returning empty vector results.")
                return []
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            raise VectorSearchError(f"Vector retrieval error: {e}") from e


if __name__ == "__main__":
    retriever = VectorRetriever()
    res = retriever.retrieve("What is GraphRAG?")
    print("Vector Retriever Output:", len(res), "item(s).")
