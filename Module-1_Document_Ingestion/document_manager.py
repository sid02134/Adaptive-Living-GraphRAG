"""
Module 1 : Document Ingestion
File : document_manager.py
Purpose : Complete document processing pipeline.
"""

import uuid
from pathlib import Path

try:
    from .pdf_loader import PDFLoader
    from .text_cleaner import TextCleaner
    from .chunker import TextChunker
except (ImportError, ValueError):
    from pdf_loader import PDFLoader
    from text_cleaner import TextCleaner
    from chunker import TextChunker



class DocumentManager:

    def __init__(self):

        self.loader = PDFLoader("data/pdfs")
        self.cleaner = TextCleaner()
        self.chunker = TextChunker()

    def process_single_document(self, pdf_path, document_id=None):
        """Load, clean, and chunk a single PDF file without re-reading the entire folder."""
        document = self.loader.load_single_pdf(pdf_path)
        raw_text = document.get("text", "") or ""
        pages = document.get("pages") or [{"page_number": None, "text": raw_text}]
        cleaned_pages = [
            {
                "page_number": page.get("page_number"),
                "text": self.cleaner.clean(page.get("text", ""))
            }
            for page in pages
            if page.get("text", "").strip()
        ]
        cleaned_text = "\n".join(page["text"] for page in cleaned_pages)
        page_chunks = self.chunker.split_pages(cleaned_pages)
        chunks = [item["text"] for item in page_chunks]
        doc_id = document_id or f"doc_{uuid.uuid4().hex[:10]}"

        return {
            "document_id": doc_id,
            "filename": document["filename"],
            "page_count": document.get("page_count", 0),
            "raw_char_count": len(raw_text),
            "cleaned_char_count": len(cleaned_text),
            "chunks": chunks,
            "chunk_pages": [item["page_number"] for item in page_chunks],
        }

    def process_documents(self):

        documents = self.loader.load_pdfs()

        processed_documents = []

        for document in documents:
            pages = document.get("pages") or [{"page_number": None, "text": document["text"]}]
            cleaned_pages = [
                {
                    "page_number": page.get("page_number"),
                    "text": self.cleaner.clean(page.get("text", ""))
                }
                for page in pages
                if page.get("text", "").strip()
            ]
            page_chunks = self.chunker.split_pages(cleaned_pages)

            processed_documents.append(
                {
                    "filename": document["filename"],
                    "chunks": [item["text"] for item in page_chunks],
                    "chunk_pages": [item["page_number"] for item in page_chunks],
                }
            )

        return processed_documents


if __name__ == "__main__":

    manager = DocumentManager()

    documents = manager.process_documents()

    print("\n" + "=" * 60)
    print("DOCUMENT PROCESSING SUMMARY")
    print("=" * 60)

    for document in documents:

        print(f"\nFile : {document['filename']}")
        print(f"Chunks : {len(document['chunks'])}")