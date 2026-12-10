"""
Module 4: LLM + Trust Engine
File: conflict_resolution.py
Purpose: Identify and resolve conflicting statements across source chunks.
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


class ConflictResolver:
    """Detects contradicting claims across chunks using entity overlap and statement heuristics."""

    _negation_pattern = re.compile(r"\b(?:not|no|never|cannot|can't|isn't|aren't|doesn't|don't|without)\b")
    _stop_words = {
        "the", "and", "for", "are", "was", "were", "has", "have", "had", "with",
        "from", "this", "that", "into", "can", "will", "its", "their", "they",
        "not", "no", "never", "cannot", "without", "does", "doesn't", "don't",
        "is", "isn't", "a", "an", "of", "to", "in", "on", "by", "as", "or"
    }

    def _content_terms(self, text: str) -> set:
        return {
            term for term in re.findall(r"[a-z0-9]+", text.lower())
            if len(term) > 2 and term not in self._stop_words
        }

    def resolve_conflicts(self, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Detect and log potential conflicts among context chunks.

        Args:
            chunks (List[Dict[str, Any]]): Retrieved context chunks.

        Returns:
            Dict[str, Any]: Conflict resolution analysis containing conflict_detected flag and resolution_notes.
        """
        if not chunks or len(chunks) < 2:
            return {
                "conflict_detected": False,
                "conflicting_chunks": [],
                "resolution_notes": "Single or no chunk context. No cross-document conflicts detected."
            }

        negated_chunks = [
            c.get("id") for c in chunks
            if self._negation_pattern.search(c.get("document", ""))
        ]
        affirmative_chunks = [
            c.get("id") for c in chunks
            if not self._negation_pattern.search(c.get("document", ""))
        ]
        conflicting_pairs = []

        for index, left in enumerate(chunks):
            left_text = left.get("document", "")
            left_negated = bool(self._negation_pattern.search(left_text))
            left_terms = self._content_terms(left_text)
            for right in chunks[index + 1:]:
                right_text = right.get("document", "")
                if left_negated == bool(self._negation_pattern.search(right_text)):
                    continue
                shared_terms = left_terms & self._content_terms(right_text)
                if len(shared_terms) >= 2:
                    conflicting_pairs.append({
                        "chunks": [left.get("id"), right.get("id")],
                        "shared_terms": sorted(shared_terms)
                    })

        has_conflict = bool(conflicting_pairs)

        notes = (
            "Potential contradiction found between lexically overlapping passages with opposite polarity; "
            "both sources are preserved for review." if has_conflict else
            "No polarity conflict was found by the lexical overlap check."
        )

        trust_logger.info(f"Conflict resolution analysis: conflict={has_conflict}")
        return {
            "conflict_detected": has_conflict,
            "conflicting_pairs": conflicting_pairs,
            "negated_chunks": negated_chunks,
            "affirmative_chunks": affirmative_chunks,
            "resolution_notes": notes
        }


if __name__ == "__main__":
    cr = ConflictResolver()
    res = cr.resolve_conflicts([
        {"id": "c1", "document": "GraphRAG is supported on Windows."},
        {"id": "c2", "document": "GraphRAG is not supported on Linux."}
    ])
    print("Conflict Resolver Result:\n", res)
