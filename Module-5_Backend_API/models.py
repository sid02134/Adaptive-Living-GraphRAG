"""
Module 5: Backend API
File: models.py
Purpose: Pydantic request and response models for API validation.
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


# ----------------------------------------------------
# 1. Health API Models
# ----------------------------------------------------
class ComponentStatus(BaseModel):
    status: str = Field(..., description="Status string (online / offline / degraded)")
    details: Optional[str] = Field(None, description="Detailed component description")


class HealthResponse(BaseModel):
    status: str = Field("healthy", description="Overall system health status")
    api_version: str = Field("/api/v1", description="API version")
    components: Dict[str, ComponentStatus] = Field(..., description="Health status of components")


# ----------------------------------------------------
# 2. Upload API Models
# ----------------------------------------------------
class UploadResponse(BaseModel):
    status: str = Field(..., description="Processing status (success / error)")
    document_id: Optional[str] = Field(None, description="Unique document identifier")
    filename: str = Field(..., description="Uploaded PDF filename")
    extracted_characters: Optional[int] = Field(None, description="Extracted character count")
    chunks_processed: int = Field(..., description="Number of text chunks created and stored")
    entities_extracted: int = Field(..., description="Number of entities extracted")
    neo4j_persisted: bool = Field(True, description="True if graph data persisted to Neo4j, False if in-memory fallback")
    graph_storage_mode: str = Field("neo4j", description="Active graph storage backend mode")
    warning: Optional[str] = Field(None, description="Warning if Neo4j fallback mode was used")
    graph_building_summary: Dict[str, Any] = Field(..., description="Summary of graph relationship construction")


# ----------------------------------------------------
# 3. Chat / Query API Models
# ----------------------------------------------------
class AskRequest(BaseModel):
    query: str = Field(..., min_length=2, description="User question string")
    top_k: Optional[int] = Field(5, ge=1, le=20, description="Top-K context chunks to retrieve")
    alpha: Optional[float] = Field(0.6, ge=0.0, le=1.0, description="Hybrid vector score weight alpha")
    document_id: Optional[str] = Field(None, description="Optional document ID filter")
    filename: Optional[str] = Field(None, description="Optional source filename filter")
    document_ids: Optional[List[str]] = Field(default=None, description="Optional multiple document IDs filter")
    filenames: Optional[List[str]] = Field(default=None, description="Optional multiple source filenames filter")
    session_id: Optional[str] = Field(None, description="Optional chat session ID for isolated conversational memory")
    chat_history: Optional[List[Dict[str, str]]] = Field(default=None, description="Recent conversation turns")


class TrustBreakdown(BaseModel):
    semantic_similarity: float = Field(..., description="Semantic similarity score percentage")
    source_reliability: float = Field(..., description="Source reliability score percentage")
    graph_consistency: float = Field(..., description="Graph consistency score percentage")
    citation_coverage: float = Field(..., description="Citation coverage score percentage")


class SourceCitation(BaseModel):
    citation_id: str = Field(..., description="Citation identifier (e.g. [1])")
    source_file: str = Field(..., description="Source PDF document filename")
    chunk_id: str = Field(..., description="Chunk ID string")
    page_number: Optional[int] = Field(None, description="One-based PDF page number when available")
    relevance_score: float = Field(..., description="Hybrid relevance score")
    formatted_citation: str = Field(..., description="Formatted inline citation string")


class AskResponse(BaseModel):
    query: str = Field(..., description="Original query text")
    session_id: Optional[str] = Field(None, description="Chat session ID when session tracking is active")
    answer: str = Field(..., description="Generated text answer")
    markdown_response: str = Field(..., description="Complete GitHub Markdown response")
    trust_score: float = Field(..., description="Overall Trust score [0.0 - 1.0]")
    trust_percentage: float = Field(..., description="Trust score percentage")
    confidence_level: str = Field(..., description="Confidence rating text")
    trust_breakdown: TrustBreakdown = Field(..., description="4-tier metric breakdown")
    citations: List[SourceCitation] = Field(default_factory=list, description="Verified source citations")
    sources: List[Dict[str, Any]] = Field(default_factory=list, description="Ranked context sources")
    conflict_resolution: Dict[str, Any] = Field(default_factory=dict, description="Potential conflicts in retrieved evidence")
    processing_time_ms: float = Field(..., description="Total processing time in milliseconds")


# ----------------------------------------------------
# 4. Graph API Models
# ----------------------------------------------------
class GraphNode(BaseModel):
    id: str = Field(..., description="Node unique ID or name")
    label: str = Field("Entity", description="Node label/category")
    source_document: Optional[str] = Field(None, description="Originating PDF filename")
    page_number: Optional[int] = Field(None, description="PDF page reference if known")


class GraphEdge(BaseModel):
    source: str = Field(..., description="Source node ID")
    target: str = Field(..., description="Target node ID")
    relationship: str = Field(..., description="Edge relationship type")
    evidence: Optional[str] = Field(None, description="Supporting sentence evidence from uploaded document")
    source_document: Optional[str] = Field(None, description="Originating PDF filename")
    page_number: Optional[int] = Field(None, description="PDF page reference if known")


class GraphResponse(BaseModel):
    total_nodes: int = Field(..., description="Total nodes count")
    total_edges: int = Field(..., description="Total edges count")
    nodes: List[GraphNode] = Field(..., description="List of graph nodes")
    edges: List[GraphEdge] = Field(..., description="List of graph edges")
    source_documents: List[str] = Field(default_factory=list, description="Available source documents in graph")
    entity_types: List[str] = Field(default_factory=list, description="Available entity types in graph")
    source: str = Field("neo4j", description="Active graph store backend")
    persisted: bool = Field(True, description="True when backed by live persistent Neo4j, False in memory fallback")


# ----------------------------------------------------
# 5. Dashboard & Trust API Models
# ----------------------------------------------------
class DashboardResponse(BaseModel):
    total_documents: int = Field(..., description="Total PDF documents ingested")
    total_chunks: int = Field(..., description="Total text chunks in ChromaDB")
    total_entities: int = Field(..., description="Total entities in Neo4j")
    total_relationships: int = Field(..., description="Total edges in Neo4j")
    queries_processed: int = Field(..., description="Total user chat queries processed")
    avg_trust_score: float = Field(..., description="Average trust score percentage")
    avg_processing_time_ms: float = Field(..., description="Average processing speed in ms")


# ----------------------------------------------------
# 6. Settings Models
# ----------------------------------------------------
class SettingsUpdateRequest(BaseModel):
    chunk_size: Optional[int] = Field(500, description="Chunk character size")
    chunk_overlap: Optional[int] = Field(100, description="Chunk overlap size")
    top_k: Optional[int] = Field(5, description="Default Top-K retrieval count")
    temperature: Optional[float] = Field(0.2, description="LLM sampling temperature")
    embedding_model: Optional[str] = Field("all-MiniLM-L6-v2", description="Embedding model name")
    llm_model: Optional[str] = Field("llama3", description="LLM model name")
    neo4j_uri: Optional[str] = Field("bolt://localhost:7687", description="Neo4j URI")
    ollama_url: Optional[str] = Field("http://localhost:11434", description="Ollama base URL")
