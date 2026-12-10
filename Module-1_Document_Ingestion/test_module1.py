"""
Module 1: Document Ingestion
File: test_module1.py
Purpose: Unit and integration tests for Module 1 components.
"""

import os
import sys
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import importlib

try:
    mod1_pl = importlib.import_module("Module-1_Document_Ingestion.pdf_loader")
    PDFLoader = getattr(mod1_pl, "PDFLoader")
    mod1_tc = importlib.import_module("Module-1_Document_Ingestion.text_cleaner")
    TextCleaner = getattr(mod1_tc, "TextCleaner")
    mod1_ck = importlib.import_module("Module-1_Document_Ingestion.chunker")
    TextChunker = getattr(mod1_ck, "TextChunker")
    mod1_dm = importlib.import_module("Module-1_Document_Ingestion.document_manager")
    DocumentManager = getattr(mod1_dm, "DocumentManager")
except Exception:
    from pdf_loader import PDFLoader
    from text_cleaner import TextCleaner
    from chunker import TextChunker
    from document_manager import DocumentManager




def test_text_cleaner():
    """Test TextCleaner formatting and whitespace normalization."""
    cleaner = TextCleaner()
    raw = "   GraphRAG\t\t\tis   an    advanced   framework.\n\n\n\nRetrieval   Augmented.   "
    cleaned = cleaner.clean(raw)
    assert "\t" not in cleaned
    assert "  " not in cleaned
    assert "GraphRAG is an advanced framework." in cleaned
    print("\n[PASSED] TextCleaner unit test")


def test_text_chunker():
    """Test TextChunker chunk splitting and overlaps."""
    chunker = TextChunker(chunk_size=100, chunk_overlap=20)
    sample_text = "Adaptive Living GraphRAG integrates knowledge graph representations with dense vector embeddings to evaluate trust scores across complex documents."
    chunks = chunker.split_text(sample_text)
    assert isinstance(chunks, list)
    assert len(chunks) >= 1
    assert all(isinstance(c, str) for c in chunks)
    print("[PASSED] TextChunker unit test")


def test_text_chunker_preserves_page_metadata():
    chunker = TextChunker(chunk_size=30, chunk_overlap=0)
    pages = [
        {"page_number": 2, "text": "Page two has a short piece of content."},
        {"page_number": 3, "text": "Page three has another separate piece."},
    ]

    chunks = chunker.split_pages(pages)

    assert chunks
    assert all(chunk["page_number"] in (2, 3) for chunk in chunks)
    assert {chunk["page_number"] for chunk in chunks} == {2, 3}
    print("[PASSED] TextChunker page metadata test")


def test_pdf_loader_preserves_page_numbers(tmp_path, monkeypatch):
    class FakePage:
        def __init__(self, text):
            self.text = text

        def extract_text(self):
            return self.text

    class FakePdf:
        pages = [FakePage("First page."), FakePage(None), FakePage("Third page.")]

    pdf_path = tmp_path / "paged.pdf"
    pdf_path.write_bytes(b"test")
    pdf_loader_module = importlib.import_module("Module-1_Document_Ingestion.pdf_loader")
    monkeypatch.setattr(pdf_loader_module, "PdfReader", lambda _: FakePdf())

    document = PDFLoader(tmp_path).load_single_pdf(pdf_path)

    assert [page["page_number"] for page in document["pages"]] == [1, 2, 3]
    assert document["pages"][1]["text"] == ""
    assert document["text"] == "First page.\nThird page.\n"
    print("[PASSED] PDFLoader page metadata test")


def test_document_manager_keeps_chunk_page_mapping():
    manager = DocumentManager()

    class FakeLoader:
        def load_single_pdf(self, _):
            return {
                "filename": "paged.pdf",
                "text": "First page text.\nSecond page text.",
                "page_count": 2,
                "pages": [
                    {"page_number": 1, "text": "First page text."},
                    {"page_number": 2, "text": "Second page text."},
                ],
            }

    manager.loader = FakeLoader()
    processed = manager.process_single_document("unused.pdf")

    assert len(processed["chunks"]) == len(processed["chunk_pages"])
    assert processed["chunk_pages"] == [1, 2]
    print("[PASSED] DocumentManager chunk page mapping test")


def test_pdf_loader_empty():
    """Test PDFLoader on empty folder."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        loader = PDFLoader(tmp_dir)
        docs = loader.load_pdfs()
        assert docs == []
    print("[PASSED] PDFLoader empty folder test")


def test_document_manager_pipeline():
    """Test DocumentManager processing pipeline."""
    manager = DocumentManager()
    processed = manager.process_documents()
    assert isinstance(processed, list)
    print("[PASSED] DocumentManager pipeline integration test")


if __name__ == "__main__":
    print("\nRunning Module 1 Unit & Integration Tests...\n" + "=" * 50)
    test_text_cleaner()
    test_text_chunker()
    test_text_chunker_preserves_page_metadata()
    test_pdf_loader_preserves_page_numbers()
    test_document_manager_keeps_chunk_page_mapping()
    test_pdf_loader_empty()
    test_document_manager_pipeline()
    print("=" * 50 + "\nAll Module 1 Tests Passed Successfully!\n")
