"""
Module 5: Backend API
File: graph_api.py
Purpose: APIRouter for dynamic Knowledge Graph visualization backed by Neo4j.
"""

import importlib
import logging
from fastapi import APIRouter, Query
from typing import Optional

try:
    from .models import GraphResponse, GraphNode, GraphEdge
except (ImportError, ValueError):
    from models import GraphResponse, GraphNode, GraphEdge


router = APIRouter(tags=["Knowledge Graph"])
logger = logging.getLogger("backend_logger")

_neo4j_manager = None


def _get_neo4j_manager():
    global _neo4j_manager
    mod2 = importlib.import_module("Module-2_Knowledge_Representation.neo4j_manager")
    Neo4jManager = getattr(mod2, "Neo4jManager")
    if _neo4j_manager is None or getattr(_neo4j_manager, "_fallback_mode", True):
        _neo4j_manager = Neo4jManager()
    return _neo4j_manager


@router.get("/graph", response_model=GraphResponse)
async def get_knowledge_graph(
    query_entity: str = Query("", description="Optional entity or relationship filter"),
    entity_type: str = Query("", description="Optional entity label filter"),
    source_document: str = Query("", description="Optional source document filename filter"),
    limit: int = Query(120, ge=10, le=300, description="Maximum graph edges/nodes returned"),
) -> GraphResponse:
    """Fetch dynamic nodes, semantic relationships, and evidence properties from Neo4j."""
    try:
        manager = _get_neo4j_manager()
        if hasattr(manager, "get_graph_overview"):
            overview = manager.get_graph_overview(
                query_entity=query_entity,
                entity_type=entity_type,
                source_document=source_document,
                limit=limit,
            )
        else:
            subgraph = manager.query_subgraph([query_entity] if query_entity else [])
            overview = {
                "nodes": subgraph.get("nodes", []),
                "edges": subgraph.get("edges", []),
                "source_documents": [],
                "entity_types": [],
                "source": "neo4j",
            }

        nodes = [
            GraphNode(
                id=n["id"],
                label=n.get("label", "CONCEPT"),
                source_document=n.get("source_document"),
                page_number=n.get("page_number"),
            )
            for n in overview.get("nodes", [])
            if n.get("id")
        ]
        edges = [
            GraphEdge(
                source=e["source"],
                target=e["target"],
                relationship=e["relationship"],
                evidence=e.get("evidence"),
                source_document=e.get("source_document"),
                page_number=e.get("page_number"),
            )
            for e in overview.get("edges", [])
            if e.get("source") and e.get("target") and e.get("relationship")
        ]

        source_label = overview.get("source", "neo4j")
        is_persisted = not getattr(manager, "_fallback_mode", True) and str(source_label).startswith("neo4j:")

        return GraphResponse(
            total_nodes=len(nodes),
            total_edges=len(edges),
            nodes=nodes,
            edges=edges,
            source_documents=overview.get("source_documents", []),
            entity_types=overview.get("entity_types", []),
            source=source_label,
            persisted=is_persisted,
        )
    except Exception as e:
        logger.error("Failed to retrieve knowledge graph (error type: %s).", type(e).__name__)
        return GraphResponse(
            total_nodes=0,
            total_edges=0,
            nodes=[],
            edges=[],
            source_documents=[],
            entity_types=[],
            source="unavailable",
            persisted=False,
        )


@router.post("/graph/sync-documents", summary="Additively extract entities and semantic edges into Neo4j from indexed PDFs")
async def sync_graph_from_indexed_documents(
    filename: Optional[str] = Query(None, description="Optional specific filename to extract into Neo4j"),
    max_chunks_per_doc: int = Query(15, ge=1, le=60, description="Max chunks per PDF to index into Neo4j"),
):
    """Non-destructively extract Entity->Relation->Entity triples from ChromaDB chunks into Neo4j via MERGE."""
    try:
        mod_cm = importlib.import_module("Module-2_Knowledge_Representation.chroma_manager")
        mod_ee = importlib.import_module("Module-2_Knowledge_Representation.entity_extractor")
        mod_rb = importlib.import_module("Module-2_Knowledge_Representation.relationship_builder")

        chroma = getattr(mod_cm, "ChromaManager")()
        extractor = getattr(mod_ee, "EntityExtractor")()
        rel_builder = getattr(mod_rb, "RelationshipBuilder")(nlp=getattr(extractor, "nlp", None))
        neo4j = _get_neo4j_manager()

        docs = [d for d in chroma.list_documents() if not filename or d["filename"] == filename]
        docs = [d for d in docs if not d["filename"].startswith("_tmp")]

        all_rels = {
            "CONTAINS": [],
            "MENTIONS": [],
            "RELATED_TO": [],
            "BELONGS_TO": [],
            "HAS_KEYWORD": [],
        }
        processed_files = []

        for doc in docs:
            fname = doc["filename"]
            chunks = chroma.get_document_chunks(where={"source_file": fname}, limit=max_chunks_per_doc)
            if not chunks:
                continue
            processed_files.append(fname)
            for ch in chunks:
                cid = ch["id"]
                text = ch.get("document", "")
                meta = ch.get("metadata") or {}
                page_num = meta.get("page_number")
                entities = extractor.extract_entities(text)
                keywords = extractor.extract_keywords(text)
                topics = extractor.extract_topics(text)
                rels = rel_builder.build_chunk_relationships(
                    doc_name=fname,
                    chunk_id=cid,
                    chunk_text=text,
                    entities=entities,
                    topics=topics,
                    keywords=keywords,
                    page_number=page_num if isinstance(page_num, int) else None,
                )
                for k, v in rels.items():
                    all_rels[k].extend(v)

        persisted = not getattr(neo4j, "_fallback_mode", True)
        if any(all_rels.values()):
            batch_res = neo4j.batch_insert_graph_data(all_rels)
            if isinstance(batch_res, dict):
                persisted = bool(batch_res.get("persistent", persisted))

        return {
            "status": "success" if persisted else "fallback_only",
            "persisted": persisted,
            "storage_mode": "neo4j" if persisted else "memory_fallback",
            "documents_synced": len(processed_files),
            "filenames": processed_files,
            "semantic_edges_merged": len(all_rels["RELATED_TO"]),
            "entity_mentions_merged": len(all_rels["MENTIONS"]),
            "message": (
                "Knowledge graph triples persisted to Neo4j."
                if persisted
                else "Neo4j is unavailable; extracted graph is held in temporary memory fallback only and not persisted."
            ),
        }
    except Exception as e:
        logger.error("Failed to sync graph from indexed documents (error type: %s).", type(e).__name__)
        return {"status": "error", "persisted": False, "storage_mode": "error", "documents_synced": 0, "semantic_edges_merged": 0}
