"""
Module 3: GraphRAG Retrieval
File: retriever.py
Purpose: Main GraphRAGRetriever pipeline orchestrating vector search, graph search, context fusion, and prompt building.
"""

import sys
from typing import Dict, Any, Optional, List
from pathlib import Path
try:
    from .config import Module3Config
    from .hybrid_retriever import HybridRetriever
    from .context_builder import ContextBuilder
    from .prompt_builder import PromptBuilder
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
    from hybrid_retriever import HybridRetriever
    from context_builder import ContextBuilder
    from prompt_builder import PromptBuilder
    try:
        from utils import logger
    except (ImportError, AttributeError):
        import importlib.util
        _ut_path = Path(__file__).resolve().parent / "utils.py"
        _spec = importlib.util.spec_from_file_location("module3_utils", _ut_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        logger = getattr(_mod, "logger")



class GraphRAGRetriever:
    """Master pipeline orchestrating vector, graph, hybrid retrieval, context building, and prompt generation.

    Attributes:
        hybrid_retriever (HybridRetriever): Hybrid search engine.
        context_builder (ContextBuilder): Context fusion engine.
        prompt_builder (PromptBuilder): Llama 3 prompt construction engine.
    """

    def __init__(
        self,
        hybrid_retriever: Optional[HybridRetriever] = None,
        context_builder: Optional[ContextBuilder] = None,
        prompt_builder: Optional[PromptBuilder] = None
    ) -> None:
        """Initialize GraphRAGRetriever pipeline."""
        self.hybrid_retriever = hybrid_retriever or HybridRetriever()
        self.context_builder = context_builder or ContextBuilder()
        self.prompt_builder = prompt_builder or PromptBuilder()
        logger.info("GraphRAGRetriever pipeline ready.")

    def run_retrieval_pipeline(
        self,
        query: str,
        top_k: int = Module3Config.TOP_K,
        alpha: float = Module3Config.HYBRID_ALPHA,
        document_id: Optional[str] = None,
        filename: Optional[str] = None,
        chat_history: Optional[List[Dict[str, str]]] = None,
        document_ids: Optional[List[str]] = None,
        filenames: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Run complete retrieval pipeline for input query."""
        has_filter = bool(document_id or filename or document_ids or filenames)
        logger.info(
            "Running GraphRAG retrieval pipeline (query_length=%s, document_filter=%s).",
            len(query),
            has_filter
        )

        # 1. Execute Hybrid Search
        try:
            hybrid_output = self.hybrid_retriever.retrieve(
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
            hybrid_output = self.hybrid_retriever.retrieve(
                query,
                top_k=top_k,
                alpha=alpha,
                document_id=document_id,
                filename=filename,
                chat_history=chat_history,
            )

        # 2. Build Context String
        context_string = self.context_builder.build_context(hybrid_output)

        # 3. Assemble Prompt
        prompt_output = self.prompt_builder.build_prompt(query, context_string, chat_history=chat_history)

        result = {
            "query": query,
            "top_k": top_k,
            "alpha": alpha,
            "document_id": document_id,
            "filename": filename,
            "retrieved_chunks": hybrid_output.get("chunks", []),
            "graph_context": hybrid_output.get("graph_context", {}),
            "query_entities": hybrid_output.get("query_entities", []),
            "context_string": context_string,
            "prompt": prompt_output
        }

        logger.info(
            f"GraphRAG retrieval pipeline finished: chunks={len(result['retrieved_chunks'])}, "
            f"context_len={len(context_string)} chars."
        )
        return result


if __name__ == "__main__":
    retriever = GraphRAGRetriever()
    res = retriever.run_retrieval_pipeline("How does GraphRAG use ChromaDB and Neo4j?")
    print("\nRetrieval Pipeline Result Summary:\n")
    print("Chunks Retrieved:", len(res["retrieved_chunks"]))
    print("Entities Found:", res["query_entities"])
    print("Context Length:", len(res["context_string"]))
