"""
Module 5: Backend API
File: upload_api.py
Purpose: APIRouter for PDF document upload, indexed document listing, and automated pipeline triggering.
"""

import os
import shutil
import importlib
import uuid
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
import logging

try:
    from .models import UploadResponse
except (ImportError, ValueError):
    from models import UploadResponse


router = APIRouter(tags=["Document Ingestion"])
logger = logging.getLogger("backend_logger")


def _unique_upload_path(pdf_dir: Path, filename: str) -> Path:
    target_path = pdf_dir / filename
    while target_path.exists():
        target_path = pdf_dir / f"{Path(filename).stem}_{uuid.uuid4().hex}{Path(filename).suffix}"
    return target_path


@router.get("/documents")
async def list_indexed_documents():
    """Return indexed PDFs with entity counts from their associated Neo4j chunks."""
    try:
        mod2 = importlib.import_module("Module-2_Knowledge_Representation.chroma_manager")
        ChromaManager = getattr(mod2, "ChromaManager")
        cm = ChromaManager()
        docs = cm.list_documents()

        entity_counts = None
        try:
            graph_api = importlib.import_module("Module-5_Backend_API.graph_api")
            neo4j_manager = graph_api._get_neo4j_manager()
            entity_counts = neo4j_manager.get_document_entity_counts(docs)
        except Exception as e:
            logger.warning(
                "Document entity counts are unavailable (error type: %s).",
                type(e).__name__,
            )

        for doc in docs:
            document_id = str(doc.get("document_id") or doc.get("filename") or "")
            entity_count = entity_counts.get(document_id) if entity_counts is not None else None
            doc["entities_extracted"] = entity_count
            doc["entity_count_available"] = entity_count is not None

        return {
            "status": "success",
            "collection_name": cm.collection_name,
            "total_documents": len(docs),
            "entity_counts_available": entity_counts is not None
            and all(count is not None for count in entity_counts.values()),
            "documents": docs,
        }
    except Exception as e:
        logger.error(f"Failed to list indexed documents: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list documents: {str(e)}")


@router.post("/upload", response_model=UploadResponse)
async def upload_pdf_document(file: UploadFile = File(...)) -> UploadResponse:
    """Upload a PDF document, verify text extraction, chunk, embed, and store in ChromaDB & Neo4j.

    Args:
        file (UploadFile): PDF file uploaded in multipart form data.

    Returns:
        UploadResponse: Summary stats on document ID, extracted text, stored chunks, and entities.

    Raises:
        HTTPException: If file is invalid, scanned/empty, or indexing fails.
    """
    raw_name = file.filename or ""
    safe_filename = Path(raw_name).name
    if not safe_filename or not safe_filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    try:
        base_dir = Path(__file__).resolve().parent.parent
        pdf_dir = base_dir / "data" / "pdfs"
        os.makedirs(pdf_dir, exist_ok=True)

        target_file_path = _unique_upload_path(pdf_dir, safe_filename)
        safe_filename = target_file_path.name

        with open(target_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # 1. Run Module 1 Processing on ONLY the uploaded PDF
        mod1 = importlib.import_module("Module-1_Document_Ingestion.document_manager")
        DocumentManager = getattr(mod1, "DocumentManager")

        doc_mgr = DocumentManager()
        processed_doc = doc_mgr.process_single_document(target_file_path)

        doc_id = processed_doc.get("document_id")
        extracted_chars = processed_doc.get("cleaned_char_count", 0)
        chunks = processed_doc.get("chunks", [])

        logger.info(
            "Upload extraction summary (document_id=%s, extracted_text_length=%s, chunks_created=%s).",
            doc_id,
            extracted_chars,
            len(chunks)
        )

        if extracted_chars == 0 or not chunks:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"No selectable text could be extracted from '{safe_filename}'. "
                    f"Empty or scanned image-only PDFs cannot be indexed without OCR."
                ),
            )

        # 2. Run Module 2 Graph & Vector Store Builder
        mod2 = importlib.import_module("Module-2_Knowledge_Representation.graph_builder")
        GraphBuilder = getattr(mod2, "GraphBuilder")

        builder = GraphBuilder()
        graph_summary = builder.build_knowledge_graph([processed_doc])

        chunks_stored = graph_summary.get("chunks_stored", 0)
        embeddings_generated = graph_summary.get("embeddings_generated", 0)
        collection_name = graph_summary.get("collection_name", "graphrag_chunks")

        logger.info(
            "Upload indexing summary (document_id=%s, collection=%s, embeddings_generated=%s, chunks_stored=%s).",
            doc_id,
            collection_name,
            embeddings_generated,
            chunks_stored
        )

        if graph_summary.get("status") != "success" or chunks_stored <= 0:
            raise HTTPException(
                status_code=500,
                detail=f"Document '{safe_filename}' was parsed but failed to store chunks in vector database.",
            )

        return UploadResponse(
            status="success",
            document_id=doc_id,
            filename=safe_filename,
            extracted_characters=extracted_chars,
            chunks_processed=chunks_stored,
            entities_extracted=graph_summary.get("total_entities_extracted", 0),
            neo4j_persisted=bool(graph_summary.get("neo4j_persisted", False)),
            graph_storage_mode=graph_summary.get("graph_storage_mode", "memory_fallback"),
            warning=graph_summary.get("warning"),
            graph_building_summary=graph_summary.get("relationships_created", {}),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to process uploaded PDF (error type: %s).", type(e).__name__)
        raise HTTPException(status_code=500, detail="Document processing failed.")
