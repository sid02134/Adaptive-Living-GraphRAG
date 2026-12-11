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

    def _valid_label_sets(self, chunks: List[Dict[str, Any]]) -> tuple[set, dict]:
        """Build allowed citation label forms mapped to canonical `[Source: file(, Page: N)]`."""
        canonical_by_key = {}
        for chunk in chunks:
            metadata = chunk.get("metadata", {}) or {}
            source_file = metadata.get("filename") or metadata.get("source_file")
            if not source_file:
                continue
            src = str(source_file)
            page_number = metadata.get("page_number")
            if isinstance(page_number, int):
                canonical = f"[Source: {src}, Page: {page_number}]"
                for alias in (
                    f"{src}, Page: {page_number}",
                    f"{src}, Page {page_number}",
                    f"{src}, p. {page_number}",
                    f"{src}, p.{page_number}",
                ):
                    canonical_by_key[alias] = canonical
            else:
                canonical = f"[Source: {src}]"
                canonical_by_key[src] = canonical
        return set(canonical_by_key.keys()), canonical_by_key

    def validate_inline_citations(self, answer: str, chunks: List[Dict[str, Any]]) -> str:
        """Normalize verified inline citations and remove citations pointing to unretrieved sources/pages."""
        valid_labels, canonical_by_key = self._valid_label_sets(chunks)

        # Normalize [Source: ...] first
        normalized = self._inline_citation_pattern.sub(
            lambda match: canonical_by_key.get(match.group(1).strip(), ""),
            answer
        )
        # Also validate shorthand [Document.pdf, Page 5] or [Document.pdf] forms
        shorthand_pattern = re.compile(r"\[([^\]\[]+?\.pdf(?:\s*,\s*(?:Page:?|p\.?)\s*\d+)?)\]", re.IGNORECASE)
        normalized = shorthand_pattern.sub(
            lambda match: canonical_by_key.get(match.group(1).strip(), "")
            if not match.group(0).startswith("[Source:")
            else match.group(0),
            normalized
        )
        # Clean up any leftover empty double spaces from stripped invalid citations
        normalized = re.sub(r"[ \t]{2,}", " ", normalized)
        return normalized.strip()

    def has_valid_inline_citations(self, answer: str) -> bool:
        """Return whether an answer contains at least one source-label citation."""
        return bool(self._inline_citation_pattern.search(answer))


if __name__ == "__main__":
    cg = CitationGenerator()
    cits = cg.generate_citations([
        {"id": "chk_01", "hybrid_score": 0.88, "metadata": {"source_file": "GraphRAG_Paper.pdf"}}
    ])
    print("Citations:\n", cits)
