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
    """Test GET /api/v1/graph endpoint handler."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    res = loop.run_until_complete(get_knowledge_graph(query_entity="GraphRAG"))
    assert hasattr(res, "nodes")
    assert hasattr(res, "edges")
    assert len(res.nodes) >= 1
    print("[PASSED] GET /api/v1/graph test")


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
