"""
Module 4: LLM + Trust Engine
File: citation_generator.py
Purpose: Generate verifiable source citations and reference lists for LLM responses.
"""

import re
from typing import List, Dict, Any
from pathlib import Path
try:
    from utils import trust_logger
except (ImportError, AttributeError):
    import importlib.util
    _ut_path = Path(__file__).resolve().parent / "utils.py"
    _spec = importlib.util.spec_from_file_location("mod4_utils", _ut_path)
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    trust_logger = getattr(_mod, "trust_logger")


class CitationGenerator:
    """Generates structured inline citations and source references."""

    _inline_citation_pattern = re.compile(r"\[Source:\s*([^\]]+)\]")

    def generate_citations(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate structured citation records for retrieved chunks.

        Args:
            chunks (List[Dict[str, Any]]): Retrieved context chunks.

        Returns:
            List[Dict[str, Any]]: List of citation dicts containing citation_id, source_file, chunk_id, score, formatted_citation.
        """
        if not chunks:
            return []

        citations = []
        seen_sources = set()

        for idx, chunk in enumerate(chunks, start=1):
            metadata = chunk.get("metadata", {}) or {}
            doc_name = metadata.get("filename") or metadata.get("source_file", "unknown_document.pdf")
            page_number = metadata.get("page_number")
            cid = chunk.get("id", f"chunk_{idx}")
            score = chunk.get("hybrid_score", chunk.get("vector_score", 0.5))

            cit_key = (doc_name, cid)
            if cit_key not in seen_sources:
                seen_sources.add(cit_key)
                page_label = f", Page: {page_number}" if isinstance(page_number, int) else ""
                citations.append({
                    "citation_id": f"[{idx}]",
                    "source_file": doc_name,
                    "chunk_id": cid,
                    "page_number": page_number if isinstance(page_number, int) else None,
                    "relevance_score": round(float(score), 4),
                    "formatted_citation": f"[Source: {doc_name}{page_label}]"
                })

        trust_logger.info(f"Generated {len(citations)} citation record(s).")
        return citations

    def validate_inline_citations(self, answer: str, chunks: List[Dict[str, Any]]) -> str:
        """Remove inline source labels that do not exactly match retrieved evidence."""
        valid_labels = set()
        for chunk in chunks:
            metadata = chunk.get("metadata", {}) or {}
            source_file = metadata.get("filename") or metadata.get("source_file")
            if not source_file:
                continue
            page_number = metadata.get("page_number")
            if isinstance(page_number, int):
                valid_labels.add(f"{source_file}, Page: {page_number}")
            else:
                valid_labels.add(str(source_file))

        return self._inline_citation_pattern.sub(
            lambda match: match.group(0) if match.group(1).strip() in valid_labels else "",
            answer
        )

    def has_valid_inline_citations(self, answer: str) -> bool:
        """Return whether an answer contains at least one source-label citation."""
        return bool(self._inline_citation_pattern.search(answer))


if __name__ == "__main__":
    cg = CitationGenerator()
    cits = cg.generate_citations([
        {"id": "chk_01", "hybrid_score": 0.88, "metadata": {"source_file": "GraphRAG_Paper.pdf"}}
    ])
    print("Citations:\n", cits)
