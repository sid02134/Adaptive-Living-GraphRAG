"""
Module 2: Knowledge Representation
File: relationship_builder.py
Purpose: Construct meaningful, evidence-backed directed relationships between entities, chunks, documents, and topics.
"""

import re
from typing import List, Dict, Any, Optional
from pathlib import Path
try:
    from .utils import logger
except (ImportError, ValueError):
    try:
        from utils import logger
    except (ImportError, AttributeError):
        import importlib.util
        _ut_path = Path(__file__).resolve().parent / "utils.py"
        _spec = importlib.util.spec_from_file_location("module2_utils", _ut_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        logger = getattr(_mod, "logger")


class RelationshipBuilder:
    """Builds typed graph relationships backed by sentence-level predicate evidence."""

    _RELATION_MAP = {
        "use": "USES",
        "utilize": "USES",
        "employ": "USES",
        "leverage": "USES",
        "apply": "APPLIES",
        "store": "STORES",
        "save": "STORES",
        "index": "INDEXES",
        "provide": "PROVIDES",
        "supply": "PROVIDES",
        "serve": "PROVIDES",
        "offer": "PROVIDES",
        "retrieve": "RETRIEVES",
        "fetch": "RETRIEVES",
        "extract": "EXTRACTS",
        "parse": "PARSES",
        "split": "SPLITS",
        "generate": "GENERATES",
        "produce": "GENERATES",
        "create": "CREATES",
        "build": "BUILDS",
        "implement": "IMPLEMENTS",
        "evaluate": "EVALUATES",
        "score": "EVALUATES",
        "measure": "MEASURES",
        "combine": "COMBINES",
        "integrate": "INTEGRATES",
        "connect": "CONNECTS_TO",
        "contain": "CONTAINS",
        "include": "INCLUDES",
        "support": "SUPPORTS",
        "detect": "DETECTS",
        "resolve": "RESOLVES",
        "outperform": "OUTPERFORMS",
        "improve": "IMPROVES",
        "optimize": "OPTIMIZES",
        "train": "TRAINS",
        "depend": "DEPENDS_ON",
        "rely": "RELIES_ON",
        "require": "REQUIRES",
        "represent": "REPRESENTS",
        "display": "DISPLAYS",
        "visualize": "VISUALIZES",
        "run": "RUNS_ON",
    }

    _AUX_VERBS = {"be", "is", "are", "was", "were", "have", "has", "had", "do", "does", "did", "can", "may", "will", "should", "must"}

    def __init__(self, nlp: Optional[Any] = None) -> None:
        self.nlp = nlp

    def _normalize_relation_label(self, verb_lemma: str) -> str:
        clean_lemma = re.sub(r"[^a-zA-Z0-9_]", "", str(verb_lemma or "").lower())
        if not clean_lemma or clean_lemma in self._AUX_VERBS:
            return ""
        if clean_lemma in self._RELATION_MAP:
            return self._RELATION_MAP[clean_lemma]
        return clean_lemma.upper()

    def _extract_sentence_relations(
        self,
        doc_name: str,
        chunk_id: str,
        chunk_text: str,
        entities: List[Dict[str, Any]],
        page_number: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Extract predicate-grounded Entity -> Relation -> Entity triples from individual sentences."""
        if not chunk_text or not chunk_text.strip() or not entities:
            return []

        entity_by_lower = {e["name"].lower(): e for e in entities if e.get("name")}
        sorted_names = sorted(entity_by_lower.keys(), key=len, reverse=True)
        triples: List[Dict[str, Any]] = []
        seen_triples = set()

        def _match_entity(span_text: str) -> Optional[Dict[str, Any]]:
            low = span_text.strip(".,;:()[]{}\"' ").lower()
            if low in entity_by_lower:
                return entity_by_lower[low]
            for cand in sorted_names:
                if cand in low or (len(low) >= 4 and low in cand):
                    return entity_by_lower[cand]
            return None

        def _add_triple(src_ent: Dict[str, Any], rel_label: str, tgt_ent: Dict[str, Any], evidence: str) -> None:
            if not rel_label or src_ent["name"].lower() == tgt_ent["name"].lower():
                return
            key = (src_ent["name"].lower(), rel_label, tgt_ent["name"].lower())
            if key in seen_triples:
                return
            seen_triples.add(key)
            triples.append({
                "source_type": "Entity",
                "source_id": src_ent["name"],
                "source_label": src_ent.get("label", "CONCEPT"),
                "target_type": "Entity",
                "target_id": tgt_ent["name"],
                "target_label": tgt_ent.get("label", "CONCEPT"),
                "rel_type": rel_label,
                "weight": 1.0,
                "source_document": doc_name,
                "page_number": page_number if isinstance(page_number, int) else None,
                "context_chunk": chunk_id,
                "evidence": evidence.strip()[:300],
            })

        # 1. Dependency-parse SVO extraction when spaCy pipeline is available
        if self.nlp is not None:
            try:
                doc = self.nlp(chunk_text)
                for sent in doc.sents:
                    sent_text = sent.text.strip()
                    if not sent_text:
                        continue
                    for token in sent:
                        if token.pos_ != "VERB":
                            continue
                        rel_label = self._normalize_relation_label(token.lemma_)
                        if not rel_label:
                            continue
                        subjects = [
                            child for child in token.children
                            if child.dep_ in ("nsubj", "nsubjpass")
                        ]
                        objects = [
                            child for child in token.children
                            if child.dep_ in ("dobj", "obj", "attr", "oprd")
                        ]
                        for prep in token.children:
                            if prep.dep_ == "prep":
                                objects.extend(p for p in prep.children if p.dep_ == "pobj")
                        if not subjects or not objects:
                            continue
                        for subj in subjects:
                            subj_span = sent.doc[subj.left_edge.i : subj.right_edge.i + 1].text
                            src_ent = _match_entity(subj_span) or _match_entity(subj.text)
                            if not src_ent:
                                continue
                            for obj in objects:
                                obj_span = sent.doc[obj.left_edge.i : obj.right_edge.i + 1].text
                                tgt_ent = _match_entity(obj_span) or _match_entity(obj.text)
                                if tgt_ent:
                                    _add_triple(src_ent, rel_label, tgt_ent, sent_text)
            except Exception as e:
                logger.warning("Dependency relation parsing skipped for chunk %s (%s).", chunk_id, type(e).__name__)

        # 2. Explicit verb-phrase fallback for lightweight pattern sentences when needed
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", chunk_text) if s.strip()]
        verb_pattern = re.compile(
            r"\b(" + "|".join(sorted(self._RELATION_MAP.keys(), key=len, reverse=True)) + r")(?:s|es|ed|ing)?\b",
            re.IGNORECASE
        )
        for sent_text in sentences:
            sent_lower = sent_text.lower()
            present_ents = []
            for ent in entities:
                pos = sent_lower.find(ent["name"].lower())
                if pos != -1:
                    present_ents.append((pos, ent))
            if len(present_ents) < 2:
                continue
            present_ents.sort(key=lambda item: item[0])
            for idx in range(len(present_ents) - 1):
                left_pos, left_ent = present_ents[idx]
                right_pos, right_ent = present_ents[idx + 1]
                between_text = sent_text[left_pos + len(left_ent["name"]) : right_pos]
                verb_match = verb_pattern.search(between_text)
                if verb_match:
                    rel_label = self._normalize_relation_label(verb_match.group(1))
                    if rel_label:
                        _add_triple(left_ent, rel_label, right_ent, sent_text)

        return triples

    def build_chunk_relationships(
        self,
        doc_name: str,
        chunk_id: str,
        chunk_text: str,
        entities: List[Dict[str, Any]],
        topics: List[str],
        keywords: List[str],
        page_number: Optional[int] = None,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Build node-edge structures backed by sentence evidence rather than blind co-occurrence."""
        relationships: Dict[str, List[Dict[str, Any]]] = {
            "CONTAINS": [],      # Document -> Chunk
            "MENTIONS": [],      # Chunk -> Entity
            "RELATED_TO": [],    # Predicate-verified Entity -> Entity semantic links
            "BELONGS_TO": [],    # Chunk -> Topic
            "HAS_KEYWORD": []    # Chunk -> Keyword
        }

        # 1. Document CONTAINS Chunk
        relationships["CONTAINS"].append({
            "source_type": "Document",
            "source_id": doc_name,
            "target_type": "Chunk",
            "target_id": chunk_id,
            "rel_type": "CONTAINS",
            "source_document": doc_name,
            "page_number": page_number if isinstance(page_number, int) else None,
        })

        # 2. Chunk MENTIONS Entity
        for ent in entities:
            relationships["MENTIONS"].append({
                "source_type": "Chunk",
                "source_id": chunk_id,
                "target_type": "Entity",
                "target_id": ent["name"],
                "entity_label": ent.get("label", "CONCEPT"),
                "rel_type": "MENTIONS",
                "source_document": doc_name,
                "page_number": page_number if isinstance(page_number, int) else None,
            })

        # 3. Evidence-grounded Entity -[PREDICATE]-> Entity triples
        relationships["RELATED_TO"].extend(
            self._extract_sentence_relations(
                doc_name=doc_name,
                chunk_id=chunk_id,
                chunk_text=chunk_text,
                entities=entities,
                page_number=page_number,
            )
        )

        # 4. Chunk BELONGS_TO Topic
        for topic in topics:
            relationships["BELONGS_TO"].append({
                "source_type": "Chunk",
                "source_id": chunk_id,
                "target_type": "Topic",
                "target_id": topic,
                "rel_type": "BELONGS_TO",
                "source_document": doc_name,
            })

        # 5. Chunk HAS_KEYWORD Keyword
        for kw in keywords:
            relationships["HAS_KEYWORD"].append({
                "source_type": "Chunk",
                "source_id": chunk_id,
                "target_type": "Keyword",
                "target_id": kw,
                "rel_type": "HAS_KEYWORD",
                "source_document": doc_name,
            })

        return relationships
