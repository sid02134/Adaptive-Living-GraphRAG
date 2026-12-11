"""
Module 5: Backend API
File: chat_api.py
Purpose: APIRouter for GraphRAG question answering and chat endpoint.
"""

from fastapi import APIRouter, HTTPException, Depends
import importlib
import logging

try:
    from .models import AskRequest, AskResponse
    from .session_memory import SessionMemoryManager
except (ImportError, ValueError):
    from models import AskRequest, AskResponse
    from session_memory import SessionMemoryManager

router = APIRouter(tags=["GraphRAG Chat"])
logger = logging.getLogger("backend_logger")

_session_memory = SessionMemoryManager()


_answer_generator = None


def get_answer_generator():
    """Dependency injection helper for AnswerGenerator pipeline.

    Reuses a cached singleton instance to avoid duplicate model initialization.
    """
    global _answer_generator
    if _answer_generator is None:
        try:
            import importlib
            mod4 = importlib.import_module("Module-4_LLM_Trust_Engine.answer_generator")
            AnswerGenerator = getattr(mod4, "AnswerGenerator")
            _answer_generator = AnswerGenerator()
            logger.info("Initialized shared AnswerGenerator singleton instance.")
        except Exception as e:
            logger.error(f"Failed to load AnswerGenerator: {e}")
            return None
    return _answer_generator


@router.post("/ask", response_model=AskResponse)
async def ask_question(
    payload: AskRequest,
    generator=Depends(get_answer_generator)
) -> AskResponse:
    """Execute GraphRAG retrieval, LLM synthesis, and trust evaluation for user query.

    Args:
        payload (AskRequest): JSON request payload containing query, top_k, and alpha.
        generator: Injected AnswerGenerator pipeline instance.

    Returns:
        AskResponse: Structured JSON response containing answer, trust breakdown, and citations.

    Raises:
        HTTPException: If query processing fails or service is unavailable.
    """
    if not payload.query or not payload.query.strip():
        raise HTTPException(status_code=400, detail="Query string cannot be empty.")

    gen = generator if generator is not None else get_answer_generator()
    if gen is None:
        raise HTTPException(
            status_code=503,
            detail="Answer generation service is currently unavailable. Please verify LLM and retrieval service configuration."
        )

    try:
        has_doc_filter = bool(
            payload.document_id or payload.filename or payload.document_ids or payload.filenames
        )
        logger.info(
            "Processing API query (query_length=%s, top_k=%s, alpha=%s, document_filter=%s, session=%s)",
            len(payload.query),
            payload.top_k,
            payload.alpha,
            has_doc_filter,
            bool(payload.session_id)
        )
        top_k = payload.top_k if payload.top_k is not None else 5
        alpha = payload.alpha if payload.alpha is not None else 0.6

        effective_history = payload.chat_history
        if payload.session_id and not effective_history:
            effective_history = _session_memory.get_history(payload.session_id, limit=8)

        gen_kwargs = {
            "query": payload.query.strip(),
            "top_k": top_k,
            "alpha": alpha,
            "document_id": payload.document_id,
            "filename": payload.filename,
            "chat_history": effective_history,
            "document_ids": payload.document_ids,
            "filenames": payload.filenames,
        }
        try:
            result = gen.generate_answer(**gen_kwargs)
        except TypeError:
            gen_kwargs.pop("document_ids", None)
            gen_kwargs.pop("filenames", None)
            result = gen.generate_answer(**gen_kwargs)

        if not result or "answer" not in result:
            raise HTTPException(
                status_code=500,
                detail="Answer generation pipeline failed to return a valid response."
            )

        active_session_id = payload.session_id
        if payload.session_id is not None or (has_doc_filter and payload.chat_history is not None):
            doc_scope = list(dict.fromkeys(
                [f for f in (payload.filenames or []) if f]
                + ([payload.filename] if payload.filename else [])
            ))
            active_session_id = _session_memory.append_exchange(
                session_id=payload.session_id,
                user_query=payload.query.strip(),
                assistant_answer=result["answer"],
                document_scope=doc_scope,
                citations=result.get("citations", []),
            )

        return AskResponse(
            query=result["query"],
            session_id=active_session_id,
            answer=result["answer"],
            markdown_response=result["markdown_response"],
            trust_score=result["trust_score"],
            trust_percentage=result["trust_percentage"],
            confidence_level=result["confidence_level"],
            trust_breakdown=result["trust_breakdown"],
            citations=result["citations"],
            sources=result["sources"],
            conflict_resolution=result.get("conflict_resolution", {}),
            processing_time_ms=result["processing_time_ms"]
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("API chat query failed (error type: %s).", type(e).__name__)
        raise HTTPException(status_code=500, detail="Query execution failed.")


@router.get("/sessions", tags=["GraphRAG Chat"])
async def list_chat_sessions():
    """Return saved chat session summaries ordered by most recently updated."""
    return {"sessions": _session_memory.list_sessions()}


@router.get("/sessions/{session_id}", tags=["GraphRAG Chat"])
async def get_chat_session(session_id: str):
    """Return stored turns for an isolated chat session."""
    session = _session_memory.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Chat session not found.")
    return session


@router.delete("/sessions/{session_id}", tags=["GraphRAG Chat"])
async def delete_chat_session(session_id: str):
    """Delete a saved chat session."""
    deleted = _session_memory.delete_session(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Chat session not found.")
    return {"status": "deleted", "session_id": session_id}
