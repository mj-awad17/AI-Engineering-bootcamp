"""Pydantic data models for ingestion, retrieval, RAG generation, and FastAPI."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


RetrievalMode = Literal["dense", "bm25", "hybrid"]
UserRole = Literal["employee", "it_support", "security_admin"]


class DocumentMetadata(BaseModel):
    """Metadata attached to every source document and its chunks."""

    source: str = Field(..., description="Filename or canonical source name.")
    category: str = Field(..., description="One of the 5 IT & SecOps categories.")
    version: str = Field(..., description="Document version, e.g. v1.0, v2.1.")
    effective_date: str = Field(..., description="ISO date YYYY-MM-DD.")
    access_level: UserRole = Field(
        default="employee",
        description="Minimum role required to retrieve this document.",
    )
    status: Literal["active", "superseded"] = Field(
        default="active",
        description="Whether this document version is current or superseded.",
    )
    title: Optional[str] = Field(default=None, description="Human-readable document title.")


class RetrievedChunk(BaseModel):
    """A single chunk returned from retrieval with score and metadata."""

    chunk_id: str
    citation_label: str
    content: str
    score: float
    retrieval_method: str
    metadata: Dict[str, Any]


class CitationItem(BaseModel):
    """Traceable citation verified against retrieved context."""

    citation_label: str
    chunk_id: str
    source: str
    category: str
    version: str
    effective_date: str
    snippet: str
    score: float


class AskRequest(BaseModel):
    """Request body for POST /ask."""

    question: str = Field(..., min_length=1, max_length=2000)
    role: UserRole = Field(default="employee")
    retrieval_mode: RetrievalMode = Field(default="hybrid")
    top_k: int = Field(default=5, ge=1, le=20)
    min_relevance_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    category: Optional[str] = Field(default=None)
    source: Optional[str] = Field(default=None)
    version: Optional[str] = Field(default=None)
    active_only: bool = Field(
        default=True,
        description="Prefer active documents and exclude superseded versions unless False.",
    )

    @field_validator("question")
    @classmethod
    def strip_and_validate_question(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Question cannot be empty or whitespace.")
        return cleaned


class AskResponse(BaseModel):
    """Response body for POST /ask."""

    answer: str
    abstained: bool
    abstention_reason: Optional[str] = None
    citations: List[CitationItem] = Field(default_factory=list)
    citation_valid: bool = True
    retrieved_chunks_count: int = 0
    retrieval_mode: RetrievalMode
    role: UserRole
    latency_ms: float
    security_flagged: bool = False
    warnings: List[str] = Field(default_factory=list)


class SourceInfo(BaseModel):
    """Authorized source metadata returned by GET /sources."""

    source: str
    title: Optional[str] = None
    category: str
    version: str
    effective_date: str
    access_level: UserRole
    status: str
    file_format: str
    chunk_count: int = 0


class UploadResponse(BaseModel):
    """Response body for POST /upload."""

    status: str
    source: str
    chunks_indexed: int
    skipped_unchanged: bool = False
    message: str


class HealthResponse(BaseModel):
    """Response body for GET /health."""

    status: str
    vector_store_ready: bool
    indexed_documents: int
    indexed_chunks: int
    embedding_model: str
    llm_model: str
    llm_configured: bool
