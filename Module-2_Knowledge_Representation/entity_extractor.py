"""
Module 2: Knowledge Representation
File: entity_extractor.py
Purpose: Extract named entities, topics, and keywords using spaCy NLP.
"""

import re
from typing import List, Dict, Any, Set
from pathlib import Path
try:
    from .config import Module2Config
    from .exceptions import EntityExtractionError
    from .utils import logger, clean_entity_text
except (ImportError, ValueError):
    try:
        import importlib
        _mod = importlib.import_module("Module-2_Knowledge_Representation.config")
        Module2Config = _mod.Module2Config
    except (ImportError, AttributeError):
        import importlib.util
        if "Module-2_Knowledge_Representation.config" in sys.modules:
            Module2Config = sys.modules["Module-2_Knowledge_Representation.config"].Module2Config
        else:
            _cfg_path = Path(__file__).resolve().parent / "config.py"
            _spec = importlib.util.spec_from_file_location("Module-2_Knowledge_Representation.config", _cfg_path)
            _mod = importlib.util.module_from_spec(_spec)
            sys.modules["Module-2_Knowledge_Representation.config"] = _mod
            _spec.loader.exec_module(_mod)
            Module2Config = _mod.Module2Config
    try:
        from exceptions import EntityExtractionError
    except (ImportError, AttributeError):
        import importlib.util
        _ex_path = Path(__file__).resolve().parent / "exceptions.py"
        _spec = importlib.util.spec_from_file_location("module2_exceptions", _ex_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        EntityExtractionError = getattr(_mod, "EntityExtractionError")
    try:
        from utils import logger, clean_entity_text
    except (ImportError, AttributeError):
        import importlib.util
        _ut_path = Path(__file__).resolve().parent / "utils.py"
        _spec = importlib.util.spec_from_file_location("module2_utils", _ut_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        logger = getattr(_mod, "logger")
        clean_entity_text = getattr(_mod, "clean_entity_text")



class EntityExtractor:
    """Extracts named entities, topics, and keywords from input text using spaCy.

    Attributes:
        spacy_model (str): Name of the spaCy language model.
        nlp (Any): spaCy Language instance.
    """

    def __init__(self, spacy_model: str = Module2Config.SPACY_MODEL) -> None:
        """Initialize EntityExtractor with specified spaCy model.

        Args:
            spacy_model (str): spaCy pipeline model name (e.g., en_core_web_sm).
        """
        self.spacy_model = spacy_model
        self.nlp = None
        self._load_nlp()

    def _load_nlp(self) -> None:
        """Load spaCy model pipeline with graceful error handling."""
        try:
            import spacy
            logger.info(f"Loading spaCy model: {self.spacy_model}")
            self.nlp = spacy.load(self.spacy_model)
            logger.info("spaCy NLP model loaded successfully.")
        except Exception as e:
            logger.warning(f"Could not load spaCy model '{self.spacy_model}' ({e}). Using regex entity extraction fallback.")
            self.nlp = None

    def extract_entities(self, text: str) -> List[Dict[str, Any]]:
        """Extract named entities and salient technical concepts from input text chunk."""
        if not text or not text.strip():
            return []

        noise_words = {
            "the", "this", "that", "these", "those", "a", "an", "it", "they",
            "figure", "table", "section", "page", "et", "al", "eq", "fig"
        }
        ignored_labels = {"CARDINAL", "ORDINAL", "QUANTITY", "PERCENT", "MONEY", "TIME", "DATE"}
        label_map = {
            "ORG": "ORGANIZATION",
            "PERSON": "PERSON",
            "GPE": "LOCATION",
            "LOC": "LOCATION",
            "PRODUCT": "TECHNOLOGY",
            "WORK_OF_ART": "CONCEPT",
            "LAW": "CONCEPT",
            "EVENT": "EVENT",
            "NORP": "GROUP",
            "FAC": "SYSTEM",
        }
        tech_hints = {
            "neo4j": "DATABASE",
            "chromadb": "DATABASE",
            "chroma": "DATABASE",
            "fastapi": "TECHNOLOGY",
            "react": "TECHNOLOGY",
            "vite": "TECHNOLOGY",
            "langchain": "TECHNOLOGY",
            "spacy": "TECHNOLOGY",
            "pypdf": "TECHNOLOGY",
            "ollama": "MODEL",
            "llama": "MODEL",
            "llama 3": "MODEL",
            "gpt": "MODEL",
            "bm25": "CONCEPT",
            "graphrag": "CONCEPT",
            "rag": "CONCEPT",
            "dpr": "MODEL",
            "gymnasium": "TECHNOLOGY",
        }

        try:
            entities: List[Dict[str, Any]] = []
            seen_lower: set = set()

            def _add_entity(raw_name: str, label: str, start_char: int, end_char: int) -> None:
                fixed = (
                    str(raw_name or "")
                    .replace("\ufb01", "fi")
                    .replace("\ufb02", "fl")
                    .replace("\n", " ")
                )
                cleaned_name = clean_entity_text(fixed).strip(".,;:()[]{}\"' ")
                lower = cleaned_name.lower()
                if (
                    len(cleaned_name) < 2
                    or len(cleaned_name) > 54
                    or lower in noise_words
                    or cleaned_name.isdigit()
                    or re.search(r"[()\[\]†‡*•=]", cleaned_name)
                    or re.search(r"\b(?:et al|arxiv|cs\.cl)\b", lower)
                    or lower in seen_lower
                ):
                    return
                mapped_label = tech_hints.get(lower, label_map.get(label, label))
                seen_lower.add(lower)
                entities.append({
                    "name": cleaned_name,
                    "label": mapped_label,
                    "start_char": start_char,
                    "end_char": end_char,
                })

            if self.nlp is not None:
                doc = self.nlp(text)
                for ent in doc.ents:
                    if ent.label_ in ignored_labels:
                        continue
                    _add_entity(ent.text, ent.label_, ent.start_char, ent.end_char)

                # Capture technical acronyms, CamelCase terms, and key noun-phrase concepts missed by default NER
                for match in re.finditer(r"\b(?:[A-Z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)+|[A-Z]{2,}[A-Za-z0-9]*|[A-Z][a-z]+[A-Z][A-Za-z0-9]*)\b", text):
                    _add_entity(match.group(0), "TECHNOLOGY", match.start(), match.end())

                for chunk in doc.noun_chunks:
                    chunk_clean = clean_entity_text(chunk.text).strip(".,;:()[]{}\"'")
                    tokens = [t for t in chunk if not t.is_stop and not t.is_punct]
                    if not tokens:
                        continue
                    # Trim leading articles/determiners from noun chunks cleanly
                    while tokens and tokens[0].pos_ == "DET":
                        tokens = tokens[1:]
                    if not tokens or len(tokens) > 4:
                        continue
                    phrase = clean_entity_text(" ".join(t.text for t in tokens)).strip(".,;:()[]{}\"'")
                    has_proper = any(t.pos_ == "PROPN" for t in tokens)
                    lower_phrase = phrase.lower()
                    if has_proper or lower_phrase in tech_hints or (1 <= len(tokens) <= 2 and any(t.text[0].isupper() for t in tokens)):
                        _add_entity(phrase, "CONCEPT", chunk.start_char, chunk.end_char)

                return entities[:16]
            return self._fallback_extract_entities(text)
        except Exception as e:
            logger.error(f"Entity extraction failed: {e}")
            raise EntityExtractionError(f"Entity extraction error: {e}") from e

    def extract_keywords(self, text: str, max_keywords: int = 8) -> List[str]:
        """Extract key technical terms and nouns from text.

        Args:
            text (str): Input text.
            max_keywords (int): Maximum number of keywords to return.

        Returns:
            List[str]: List of unique keyword strings.
        """
        if not text:
            return []

        stop_words = {"the", "a", "an", "is", "are", "was", "were", "and", "or", "in", "on", "at", "to", "for", "with", "by", "of", "from"}

        if self.nlp is not None:
            doc = self.nlp(text)
            keywords = set()
            for token in doc:
                if token.pos_ in ("NOUN", "PROPN") and not token.is_stop and len(token.text) > 3:
                    keywords.add(clean_entity_text(token.text))
            return list(keywords)[:max_keywords]

        words = re.findall(r"\b[A-Za-z]{4,}\b", text)
        filtered = [clean_entity_text(w) for w in words if w.lower() not in stop_words]
        return list(dict.fromkeys(filtered))[:max_keywords]

    def extract_topics(self, text: str) -> List[str]:
        """Categorize text chunk into domain topics.

        Args:
            text (str): Input text.

        Returns:
            List[str]: List of detected topic names.
        """
        text_lower = text.lower()
        topics = []

        domain_keywords = {
            "Knowledge Graphs": ["graph", "neo4j", "node", "edge", "entity", "relationship", "triplet"],
            "Vector Search": ["vector", "embedding", "chromadb", "similarity", "cosine", "dense"],
            "LLM Systems": ["llm", "llama", "ollama", "prompt", "chat", "generation", "retrieval"],
            "Trust Evaluation": ["trust", "confidence", "provenance", "consistency", "reliability", "citation"],
            "Document Processing": ["pdf", "ingestion", "chunk", "text", "cleaner", "loader"]
        }

        for topic, kws in domain_keywords.items():
            if any(kw in text_lower for kw in kws):
                topics.append(topic)

        return topics if topics else ["General Knowledge"]

    def _fallback_extract_entities(self, text: str) -> List[Dict[str, Any]]:
        """Perform fallback capitalization-based entity extraction.

        Args:
            text (str): Input text string.

        Returns:
            List[Dict[str, Any]]: Extracted fallback entities.
        """
        # Find capitalized words (proper nouns)
        matches = re.finditer(r"\b[A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,})*\b", text)
        entities = []
        seen = set()

        for m in matches:
            ent_str = clean_entity_text(m.group(0))
            if ent_str not in seen and len(ent_str) > 2:
                seen.add(ent_str)
                entities.append({
                    "name": ent_str,
                    "label": "CONCEPT",
                    "start_char": m.start(),
                    "end_char": m.end()
                })
        return entities[:10]


if __name__ == "__main__":
    extractor = EntityExtractor()
    sample = "GraphRAG was developed by DeepMind engineers in London to optimize Neo4j and Llama 3."
    ents = extractor.extract_entities(sample)
    kws = extractor.extract_keywords(sample)
    topics = extractor.extract_topics(sample)
    print("Entities:", ents)
    print("Keywords:", kws)
    print("Topics:", topics)
