"""
Module 5: Backend API
File: test_module5.py
Purpose: Unit and integration tests for FastAPI backend routes.
"""

import sys
import asyncio
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import importlib

try:
    mod5_app = importlib.import_module("Module-5_Backend_API.app")
    app = getattr(mod5_app, "app")
    mod5_ha = importlib.import_module("Module-5_Backend_API.health_api")
    get_health_status = getattr(mod5_ha, "get_health_status")
    mod5_ca = importlib.import_module("Module-5_Backend_API.chat_api")
    ask_question = getattr(mod5_ca, "ask_question")
    mod5_ga = importlib.import_module("Module-5_Backend_API.graph_api")
    get_knowledge_graph = getattr(mod5_ga, "get_knowledge_graph")
    mod5_ta = importlib.import_module("Module-5_Backend_API.trust_api")
    get_dashboard_statistics = getattr(mod5_ta, "get_dashboard_statistics")
    get_trust_breakdown = getattr(mod5_ta, "get_trust_breakdown")
    mod5_m = importlib.import_module("Module-5_Backend_API.models")
    AskRequest = getattr(mod5_m, "AskRequest")
except Exception:
    from app import app
    from health_api import get_health_status
    from chat_api import ask_question
    from graph_api import get_knowledge_graph
    from trust_api import get_dashboard_statistics, get_trust_breakdown
    from models import AskRequest



def test_root_endpoint():
    """Test Root endpoint route."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    root_route = [r for r in app.routes if getattr(r, "path", "") == "/"][0]
    res = loop.run_until_complete(root_route.endpoint())
    assert "title" in res
    assert "health_check" in res
    print("\n[PASSED] GET / Root test")


def test_upload_path_preserves_existing_same_name_pdf(tmp_path):
    upload_module = importlib.import_module("Module-5_Backend_API.upload_api")
    existing = tmp_path / "report.pdf"
    existing.write_bytes(b"existing upload")

    next_path = upload_module._unique_upload_path(tmp_path, existing.name)

    assert next_path != existing
    assert not next_path.exists()
    assert existing.read_bytes() == b"existing upload"
    print("[PASSED] Duplicate upload path preserves existing file")


def test_ask_response_preserves_conflict_warning():
    class GeneratorStub:
        def generate_answer(self, **_):
            return {
                "query": "What does the document say?",
                "answer": "The passages may conflict.",
                "markdown_response": "The passages may conflict.",
                "trust_score": 0.5,
                "trust_percentage": 50.0,
                "confidence_level": "Low Confidence / Needs Verification",
                "trust_breakdown": {
                    "semantic_similarity": 50.0,
                    "source_reliability": 50.0,
                    "graph_consistency": 50.0,
                    "citation_coverage": 0.0,
                },
                "citations": [],
                "sources": [],
                "conflict_resolution": {
                    "conflict_detected": True,
                    "conflicting_pairs": [{"chunks": ["a", "b"]}],
                },
                "processing_time_ms": 1.0,
            }

    payload = AskRequest(query="What does the document say?")
    response = asyncio.run(ask_question(payload, generator=GeneratorStub()))

    assert response.conflict_resolution["conflict_detected"] is True
    print("[PASSED] Ask response conflict warning test")


def test_session_memory_isolation(tmp_path):
    """Ensure SessionMemoryManager keeps conversations isolated per session_id."""
    sm_mod = importlib.import_module("Module-5_Backend_API.session_memory")
    manager = sm_mod.SessionMemoryManager(storage_path=tmp_path / "sessions.json")

    sid_a = manager.append_exchange(None, "What is cloud computing?", "Cloud computing delivers services over the internet.")
    sid_b = manager.append_exchange(None, "What is GraphRAG?", "GraphRAG combines knowledge graphs with retrieval.")

    assert sid_a != sid_b
    hist_a = manager.get_history(sid_a)
    hist_b = manager.get_history(sid_b)
    assert len(hist_a) == 2 and "cloud computing" in hist_a[0]["content"].lower()
    assert len(hist_b) == 2 and "graphrag" in hist_b[0]["content"].lower()
    assert all("graphrag" not in m["content"].lower() for m in hist_a)
    assert manager.delete_session(sid_a) is True
    assert manager.get_session(sid_a) is None
    print("[PASSED] Isolated session conversational memory test")


def test_health_endpoint():
    """Test GET /api/v1/health endpoint handler."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    res = loop.run_until_complete(get_health_status())
    assert res.status in ["healthy", "degraded"]
    assert "api" in res.components
    print("[PASSED] GET /api/v1/health test")


def test_ask_endpoint():
    """Test POST /api/v1/ask endpoint handler."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    payload = AskRequest(query="What is Adaptive Living GraphRAG?", top_k=3, alpha=0.6)
    res = loop.run_until_complete(ask_question(payload, generator=None))
    assert res.query == payload.query
    assert hasattr(res, "answer")
    assert hasattr(res, "trust_score")
    assert hasattr(res, "trust_breakdown")
    print("[PASSED] POST /api/v1/ask test")


def test_graph_endpoint():
    """Test GET /api/v1/graph returns dynamic schema without hardcoded demo injection."""
    res = asyncio.run(get_knowledge_graph(query_entity=""))
    assert hasattr(res, "nodes")
    assert hasattr(res, "edges")
    assert hasattr(res, "source_documents")
    assert hasattr(res, "entity_types")

    # Ensure unqueried absent entity returns real empty set instead of hardcoded demo graph
    empty_res = asyncio.run(get_knowledge_graph(query_entity="__nonexistent_entity_xyz__"))
    assert empty_res.total_nodes == 0
    assert empty_res.total_edges == 0
    print("[PASSED] GET /api/v1/graph dynamic non-hardcoded test")


def test_dashboard_endpoint():
    """Test GET /api/v1/dashboard endpoint handler."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    res = loop.run_until_complete(get_dashboard_statistics())
    assert res.total_documents >= 1
    assert res.avg_trust_score > 0
    print("[PASSED] GET /api/v1/dashboard test")


def test_trust_endpoint():
    """Test GET /api/v1/trust endpoint handler."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    res = loop.run_until_complete(get_trust_breakdown())
    assert res.semantic_similarity > 0
    assert res.citation_coverage > 0
    print("[PASSED] GET /api/v1/trust test")


def test_documents_endpoint():
    """Test GET /api/v1/documents lists indexed documents."""
    from fastapi.testclient import TestClient
    client = TestClient(app)
    res = client.get("/api/v1/documents")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "success"
    assert isinstance(body["documents"], list)
    print("[PASSED] GET /api/v1/documents test")


def test_documents_endpoint_includes_per_document_entity_counts(monkeypatch):
    """Return Neo4j counts, including zero, alongside the existing Chroma document metadata."""
    upload_mod = importlib.import_module("Module-5_Backend_API.upload_api")
    chroma_mod = importlib.import_module("Module-2_Knowledge_Representation.chroma_manager")
    graph_api_mod = importlib.import_module("Module-5_Backend_API.graph_api")

    class FakeChroma:
        collection_name = "graphrag_chunks"

        def list_documents(self):
            return [
                {"document_id": "doc-a", "filename": "a.pdf", "chunk_count": 177},
                {"document_id": "doc-b", "filename": "b.pdf", "chunk_count": 678},
            ]

    class FakeNeo4j:
        def get_document_entity_counts(self, documents):
            assert len(documents) == 2
            return {"doc-a": 35, "doc-b": 0}

    monkeypatch.setattr(chroma_mod, "ChromaManager", FakeChroma)
    monkeypatch.setattr(graph_api_mod, "_get_neo4j_manager", lambda: FakeNeo4j())

    response = asyncio.run(upload_mod.list_indexed_documents())
    assert response["entity_counts_available"] is True
    assert [doc["entities_extracted"] for doc in response["documents"]] == [35, 0]
    assert all(doc["entity_count_available"] for doc in response["documents"])
    assert response["documents"][0]["chunk_count"] == 177


def test_documents_endpoint_marks_neo4j_entity_counts_unavailable(monkeypatch):
    """Do not misrepresent missing graph counts as zero when Neo4j is unavailable."""
    upload_mod = importlib.import_module("Module-5_Backend_API.upload_api")
    chroma_mod = importlib.import_module("Module-2_Knowledge_Representation.chroma_manager")
    graph_api_mod = importlib.import_module("Module-5_Backend_API.graph_api")

    class FakeChroma:
        collection_name = "graphrag_chunks"

        def list_documents(self):
            return [{"document_id": "doc-a", "filename": "a.pdf", "chunk_count": 177}]

    class FakeNeo4j:
        def get_document_entity_counts(self, _documents):
            return None

    monkeypatch.setattr(chroma_mod, "ChromaManager", FakeChroma)
    monkeypatch.setattr(graph_api_mod, "_get_neo4j_manager", lambda: FakeNeo4j())

    response = asyncio.run(upload_mod.list_indexed_documents())
    assert response["entity_counts_available"] is False
    assert response["documents"][0]["entities_extracted"] is None
    assert response["documents"][0]["entity_count_available"] is False


def test_empty_pdf_upload_rejected():
    """Test empty/scanned PDF upload returns HTTP 422 rather than false success."""
    import io
    from fastapi.testclient import TestClient
    client = TestClient(app)
    empty_pdf = (
        b"%PDF-1.4\n1 0 obj<<>>endobj\n2 0 obj<< /Type /Catalog /Pages 3 0 R >>endobj\n"
        b"3 0 obj<< /Type /Pages /Kids [4 0 R] /Count 1 >>endobj\n"
        b"4 0 obj<< /Type /Page /Parent 3 0 R /MediaBox [0 0 200 200] >>endobj\n"
        b"xref\n0 5\n0000000000 65535 f \n0000000009 00000 n \n0000000028 00000 n \n"
        b"0000000077 00000 n \n0000000134 00000 n \n"
        b"trailer<< /Size 5 /Root 2 0 R >>\nstartxref\n207\n%%EOF"
    )
    tmp_name = "_tmp_empty_scan_check.pdf"
    try:
        res = client.post(
            "/api/v1/upload",
            files={"file": (tmp_name, io.BytesIO(empty_pdf), "application/pdf")}
        )
        assert res.status_code == 422
    finally:
        (ROOT_DIR / "data" / "pdfs" / tmp_name).unlink(missing_ok=True)
    print("[PASSED] Empty/scanned PDF upload rejection test")


def test_document_filtered_ask_endpoint():
    """Test POST /api/v1/ask restricts citations when filename filter is provided."""
    from fastapi.testclient import TestClient
    client = TestClient(app)
    target_file = "IEEE_Paper_Template_NCCI2026_NEW (1).pdf"
    res = client.post(
        "/api/v1/ask",
        json={
            "query": "What is the main objective of this document?",
            "top_k": 3,
            "alpha": 0.6,
            "filename": target_file
        }
    )
    assert res.status_code == 200
    data = res.json()
    assert len(data["citations"]) > 0
    assert all(c["source_file"] == target_file for c in data["citations"])
    print("[PASSED] Document-filtered POST /api/v1/ask test")


def test_graph_sync_distinguishes_fallback_mode(monkeypatch):
    """Ensure /graph/sync-documents never reports persisted=True when Neo4j fallback is active."""
    graph_api_mod = importlib.import_module("Module-5_Backend_API.graph_api")
    cm_mod = importlib.import_module("Module-2_Knowledge_Representation.chroma_manager")

    class FakeNeo4jFallback:
        _fallback_mode = True
        database = "neo4j"

        def batch_insert_graph_data(self, _rels):
            return {"persistent": False, "storage_mode": "memory_fallback"}

    class FakeChroma:
        def list_documents(self):
            return [{"filename": "sample.pdf"}]

        def get_document_chunks(self, **_kwargs):
            return [{"id": "c1", "document": "GraphRAG uses Neo4j.", "metadata": {"page_number": 1}}]

    monkeypatch.setattr(graph_api_mod, "_get_neo4j_manager", lambda: FakeNeo4jFallback())
    monkeypatch.setattr(cm_mod, "ChromaManager", FakeChroma)

    res = asyncio.run(graph_api_mod.sync_graph_from_indexed_documents(filename="sample.pdf"))
    assert res["status"] == "fallback_only"
    assert res["persisted"] is False
    assert res["storage_mode"] == "memory_fallback"
    print("[PASSED] Graph sync fallback-reporting test")


def test_evolution_offline_never_reports_persisted():
    """Ensure IncrementalGraphUpdater explicitly reports non-persistence when Neo4j is offline."""
    nm_mod = importlib.import_module("Module-2_Knowledge_Representation.neo4j_manager")
    iu_mod = importlib.import_module("Module-6_Dynamic_Knowledge_Evolution.incremental_graph_updater")
    models_mod = importlib.import_module("Module-6_Dynamic_Knowledge_Evolution.models")

    offline_nm = nm_mod.Neo4jManager(
        uri="bolt://127.0.0.1:17999",
        username="neo4j",
        password="invalid",
        max_retries=1,
        retry_delay=0.0,
        connection_timeout=0.5,
    )
    updater = iu_mod.IncrementalGraphUpdater(neo4j_manager=offline_nm)
    claim = models_mod.KnowledgeClaim(
        id="offline_test_01",
        subject="TestSub",
        predicate="uses",
        object="TestObj",
        source="unit_test",
    )
    res = updater.apply_claim_update(claim, models_mod.EvolutionDecisionType.ADD)
    assert res["neo4j_persisted"] is False
    assert res["neo4j_status"] == "offline_not_persisted"
    assert res["storage_mode"] == "memory_fallback"
    assert "warning" in res
    print("[PASSED] Evolution offline non-persistence reporting test")


if __name__ == "__main__":
    print("\nRunning Module 5 API Integration Tests...\n" + "=" * 50)
    test_root_endpoint()
    test_health_endpoint()
    test_ask_endpoint()
    test_graph_endpoint()
    test_dashboard_endpoint()
    test_trust_endpoint()
    test_documents_endpoint()
    test_empty_pdf_upload_rejected()
    test_document_filtered_ask_endpoint()
    print("=" * 50 + "\nAll Module 5 API Tests Passed Successfully!\n")
