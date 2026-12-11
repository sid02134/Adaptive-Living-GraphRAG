"""
Module 2: Knowledge Representation
File: test_module2.py
Purpose: Unit and integration tests for Module 2 components.
"""

import sys
try:
    import pytest
except ImportError:
    pytest = None
from pathlib import Path

import importlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    mod2_cfg = importlib.import_module("Module-2_Knowledge_Representation.config")
    Module2Config = getattr(mod2_cfg, "Module2Config")
    mod2_eg = importlib.import_module("Module-2_Knowledge_Representation.embedding_generator")
    EmbeddingGenerator = getattr(mod2_eg, "EmbeddingGenerator")
    mod2_cm = importlib.import_module("Module-2_Knowledge_Representation.chroma_manager")
    ChromaManager = getattr(mod2_cm, "ChromaManager")
    mod2_ee = importlib.import_module("Module-2_Knowledge_Representation.entity_extractor")
    EntityExtractor = getattr(mod2_ee, "EntityExtractor")
    mod2_rb = importlib.import_module("Module-2_Knowledge_Representation.relationship_builder")
    RelationshipBuilder = getattr(mod2_rb, "RelationshipBuilder")
    mod2_nm = importlib.import_module("Module-2_Knowledge_Representation.neo4j_manager")
    Neo4jManager = getattr(mod2_nm, "Neo4jManager")
    mod2_gb = importlib.import_module("Module-2_Knowledge_Representation.graph_builder")
    GraphBuilder = getattr(mod2_gb, "GraphBuilder")
except Exception:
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
    from embedding_generator import EmbeddingGenerator
    from chroma_manager import ChromaManager
    from entity_extractor import EntityExtractor
    from relationship_builder import RelationshipBuilder
    from neo4j_manager import Neo4jManager
    from graph_builder import GraphBuilder




def test_embedding_generator():
    """Test vector embedding generation."""
    generator = EmbeddingGenerator()
    texts = ["Test sentence for GraphRAG vector embedding."]
    embeddings = generator.generate_embeddings(texts)
    assert len(embeddings) == 1
    assert len(embeddings[0]) == 384
    print("\n[PASSED] EmbeddingGenerator test")


def test_chroma_manager():
    """Test ChromaDB chunk storage and vector similarity search."""
    manager = ChromaManager(collection_name="test_collection")
    chunks = ["GraphRAG combines vector search with graph indexing."]
    embeddings = [[0.1] * 384]
    metadatas = [{"source": "test.pdf"}]

    ids = manager.add_chunks(chunks, embeddings, metadatas)
    assert len(ids) == 1

    results = manager.query_similarity(embeddings[0], n_results=1)
    assert len(results) >= 1
    print("[PASSED] ChromaManager test")


def test_entity_extractor():
    """Test spaCy entity, keyword, and topic extraction."""
    extractor = EntityExtractor()
    sample = "Neo4j and ChromaDB are used by AI researchers in San Francisco."
    entities = extractor.extract_entities(sample)
    keywords = extractor.extract_keywords(sample)
    topics = extractor.extract_topics(sample)

    assert isinstance(entities, list)
    assert isinstance(keywords, list)
    assert isinstance(topics, list)
    print("[PASSED] EntityExtractor test")


def test_relationship_builder():
    """Test relationship creation."""
    builder = RelationshipBuilder()
    rels = builder.build_chunk_relationships(
        doc_name="test.pdf",
        chunk_id="chk_0",
        chunk_text="GraphRAG uses Llama 3.",
        entities=[{"name": "Llama 3", "label": "MODEL"}],
        topics=["LLM Systems"],
        keywords=["graphrag"]
    )
    assert "CONTAINS" in rels
    assert "MENTIONS" in rels
    assert "BELONGS_TO" in rels
    print("[PASSED] RelationshipBuilder test")


def test_graph_builder_integration():
    """Test full pipeline integration from processed documents to vector and graph stores."""
    sample_docs = [
        {
            "filename": "integration_test.pdf",
            "chunks": [
                "GraphRAG is a trust-aware retrieval framework.",
                "It uses Sentence Transformers to embed document text."
            ]
        }
    ]
    builder = GraphBuilder()
    summary = builder.build_knowledge_graph(sample_docs)
    assert summary["status"] == "success"
    assert summary["total_chunks"] == 2
    print("[PASSED] GraphBuilder Integration test")


def test_graph_builder_preserves_page_metadata_without_deleting_source():
    builder = GraphBuilder.__new__(GraphBuilder)
    builder.embedding_generator = type(
        "EmbeddingStub", (), {"generate_embeddings": lambda _, chunks: [[0.0] * 384 for _ in chunks]}
    )()

    class ChromaStub:
        collection_name = "test"

        def add_chunks(self, chunks, embeddings, metadatas, ids):
            self.metadatas = metadatas
            return ids

    class EntityStub:
        def extract_entities(self, _):
            return []

        def extract_keywords(self, _):
            return []

        def extract_topics(self, _):
            return []

    class RelationshipStub:
        def build_chunk_relationships(self, **_):
            return {
                "CONTAINS": [],
                "MENTIONS": [],
                "RELATED_TO": [],
                "BELONGS_TO": [],
                "HAS_KEYWORD": [],
            }

    class Neo4jStub:
        def batch_insert_graph_data(self, _):
            return None

    builder.chroma_manager = ChromaStub()
    builder.entity_extractor = EntityStub()
    builder.relationship_builder = RelationshipStub()
    builder.neo4j_manager = Neo4jStub()

    summary = builder.build_knowledge_graph([{
        "filename": "page-test.pdf",
        "document_id": "page-test",
        "chunks": ["Evidence from page five."],
        "chunk_pages": [5],
    }])

    assert summary["status"] == "success"
    assert builder.chroma_manager.metadatas[0]["page_number"] == 5
    print("[PASSED] GraphBuilder page metadata and preservation test")


def test_semantic_relationship_extraction_requires_evidence():
    """Verify predicate-backed triples match SVO sentences and avoid blind chunk co-occurrence."""
    ext = EntityExtractor()
    rb = RelationshipBuilder(nlp=getattr(ext, "nlp", None))
    sample = "GraphRAG uses Neo4j. Neo4j stores connected entities. FastAPI provides graph data."
    entities = [
        {"name": "GraphRAG", "label": "CONCEPT"},
        {"name": "Neo4j", "label": "DATABASE"},
        {"name": "connected entities", "label": "CONCEPT"},
        {"name": "FastAPI", "label": "TECHNOLOGY"},
        {"name": "graph data", "label": "CONCEPT"},
    ]
    rels = rb.build_chunk_relationships(
        doc_name="kg_sample.pdf",
        chunk_id="chunk_kg_1",
        chunk_text=sample,
        entities=entities,
        topics=["Knowledge Graphs"],
        keywords=["graphrag", "neo4j"],
        page_number=2,
    )
    triples = {(r["source_id"], r["rel_type"], r["target_id"]) for r in rels["RELATED_TO"]}
    assert ("GraphRAG", "USES", "Neo4j") in triples
    assert ("Neo4j", "STORES", "connected entities") in triples
    assert ("FastAPI", "PROVIDES", "graph data") in triples
    # Unrelated co-occurring pair across sentences must NOT be falsely linked
    assert not any(t[0] == "GraphRAG" and t[2] == "FastAPI" for t in triples)
    assert all(r.get("evidence") and r.get("source_document") == "kg_sample.pdf" and r.get("page_number") == 2 for r in rels["RELATED_TO"])
    print("[PASSED] Evidence-backed semantic relationship extraction test")


def test_neo4j_manager_distinguishes_fallback_from_persistence():
    """Ensure Neo4jManager explicitly distinguishes fallback mode from persistent Neo4j writes."""
    nm = Neo4jManager(uri="bolt://127.0.0.1:17999", username="neo4j", password="invalid")
    assert nm._fallback_mode is True
    res = nm.batch_insert_graph_data({
        "RELATED_TO": [{
            "source_type": "Entity",
            "source_id": "TestA",
            "target_type": "Entity",
            "target_id": "TestB",
            "rel_type": "USES",
        }]
    })
    assert isinstance(res, dict)
    assert res["persistent"] is False
    assert res["storage_mode"] == "memory_fallback"
    print("[PASSED] Neo4jManager fallback vs persistence reporting test")


def test_neo4j_manager_reconnects_after_offline_init(monkeypatch):
    """Verify Neo4jManager recovers persistent storage via ensure_connected() after an initial offline state."""
    nm = Neo4jManager(
        uri="bolt://127.0.0.1:17999",
        username="neo4j",
        password="invalid",
        max_retries=1,
        retry_delay=0.0,
        connection_timeout=0.5,
    )
    assert nm._fallback_mode is True

    class DummySession:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def run(self, *_args, **_kwargs):
            return []

    class DummyDriver:
        def verify_connectivity(self):
            return None

        def session(self, **_kwargs):
            return DummySession()

        def close(self):
            return None

    import neo4j
    monkeypatch.setattr(neo4j.GraphDatabase, "driver", lambda *_args, **_kwargs: DummyDriver())
    assert nm.ensure_connected(force=True) is True
    assert nm._fallback_mode is False
    print("[PASSED] Neo4jManager auto-reconnect recovery test")


def test_document_entity_counts_are_distinct_and_batched():
    """Count distinct entities per document with one Neo4j query; return None offline."""
    manager = Neo4jManager.__new__(Neo4jManager)
    manager._fallback_mode = False
    manager.database = "neo4j"
    manager.ensure_connected = lambda: True

    class DummySession:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def run(self, query, **params):
            assert "count(DISTINCT entity)" in query
            assert len(params["documents"]) == 2
            return [
                {"document_id": "doc-a", "graph_chunk_count": 2, "entity_count": 2},
                {"document_id": "doc-b", "graph_chunk_count": 2, "entity_count": 0},
            ]

    class DummyDriver:
        def session(self, **_kwargs):
            return DummySession()

    manager.driver = DummyDriver()
    documents = [
        {"document_id": "doc-a", "filename": "a.pdf", "chunk_count": 2},
        {"document_id": "doc-b", "filename": "b.pdf", "chunk_count": 2},
    ]
    assert manager.get_document_entity_counts(documents) == {"doc-a": 2, "doc-b": 0}

    documents[1]["chunk_count"] = 3
    assert manager.get_document_entity_counts(documents) == {"doc-a": 2, "doc-b": None}

    manager._fallback_mode = True
    assert manager.get_document_entity_counts(documents) is None


def test_graph_builder_counts_unique_entities_per_document():
    """Entity summary counts unique persisted graph nodes rather than chunk mentions."""
    builder = GraphBuilder.__new__(GraphBuilder)
    builder.embedding_generator = type(
        "EmbeddingStub", (), {"generate_embeddings": lambda _, chunks: [[0.0] * 384 for _ in chunks]}
    )()

    class ChromaStub:
        collection_name = "test"

        def add_chunks(self, chunks, embeddings, metadatas, ids):
            return ids

    class EntityStub:
        def extract_entities(self, _):
            return [{"name": "Neo4j", "label": "DATABASE"}]

        def extract_keywords(self, _):
            return []

        def extract_topics(self, _):
            return []

    class RelationshipStub:
        def build_chunk_relationships(self, **kwargs):
            assert kwargs["chunk_id"].startswith("doc-a_chunk_")
            return {
                "CONTAINS": [],
                "MENTIONS": [{
                    "source_id": kwargs["chunk_id"],
                    "target_id": "Neo4j",
                    "rel_type": "MENTIONS",
                    "source_document": kwargs["doc_name"],
                }],
                "RELATED_TO": [],
                "BELONGS_TO": [],
                "HAS_KEYWORD": [],
            }

    class Neo4jStub:
        def batch_insert_graph_data(self, relationships):
            self.relationships = relationships
            return {"persistent": True, "storage_mode": "neo4j"}

    neo4j_stub = Neo4jStub()
    builder.chroma_manager = ChromaStub()
    builder.entity_extractor = EntityStub()
    builder.relationship_builder = RelationshipStub()
    builder.neo4j_manager = neo4j_stub

    summary = builder.build_knowledge_graph([{
        "filename": "a.pdf",
        "document_id": "doc-a",
        "chunks": ["Neo4j appears here.", "Neo4j appears again."],
    }])

    assert summary["total_entities_extracted"] == 1
    assert len(neo4j_stub.relationships["MENTIONS"]) == 2


if __name__ == "__main__":
    print("\nRunning Module 2 Unit & Integration Tests...\n" + "=" * 50)
    test_embedding_generator()
    test_chroma_manager()
    test_entity_extractor()
    test_relationship_builder()
    test_graph_builder_integration()
    test_graph_builder_preserves_page_metadata_without_deleting_source()
    print("=" * 50 + "\nAll Module 2 Tests Passed Successfully!\n")
