"""FastAPI backend for the AegisTech IT & SecOps RAG Knowledge Assistant."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware

from src.config import VALID_CATEGORIES, get_settings
from src.ingestion import load_metadata_manifest
from src.models import (
    AskRequest,
    AskResponse,
    HealthResponse,
    SourceInfo,
    UploadResponse,
    UserRole,
)
from src.rag_pipeline import LLMProviderError, RAGPipeline
from src.security import is_document_authorized
from src.vector_store import get_vector_store_manager

ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".csv"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Sync persistent vector index on startup without re-embedding unchanged docs."""
    store = get_vector_store_manager()
    raw_dir = get_settings().resolve_path(get_settings().data_dir)
    if raw_dir.exists() and any(raw_dir.iterdir()):
        store.sync_directory()
    yield


app = FastAPI(
    title="AegisTech IT Support & SecOps Knowledge Assistant API",
    version="1.0.0",
    description="Role-aware hybrid RAG backend with traceable citations and abstention.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_pipeline() -> RAGPipeline:
    return RAGPipeline()


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Return application, vector store, and LLM readiness status."""
    settings = get_settings()
    store = get_vector_store_manager()
    stats = store.get_stats()
    return HealthResponse(
        status="ok",
        vector_store_ready=stats["ready"],
        indexed_documents=stats["indexed_documents"],
        indexed_chunks=stats["indexed_chunks"],
        embedding_model=settings.embedding_model_name,
        llm_model=settings.openai_model,
        llm_configured=settings.has_valid_openai_key,
    )


@app.post("/ask", response_model=AskResponse)
def ask_question(request: AskRequest) -> AskResponse:
    """Answer a natural-language question using role-filtered RAG retrieval."""
    pipeline = get_pipeline()
    try:
        return pipeline.run(request)
    except LLMProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal RAG pipeline error: {exc}",
        ) from exc


@app.get("/sources", response_model=List[SourceInfo])
def list_authorized_sources(
    role: UserRole = Query(default="employee"),
    category: Optional[str] = Query(default=None),
    include_superseded: bool = Query(default=True),
) -> List[SourceInfo]:
    """List documents authorized for the specified user role."""
    store = get_vector_store_manager()
    manifest = store.load_index_manifest().get("documents", {})
    meta_map = load_metadata_manifest()

    sources: List[SourceInfo] = []
    for source_name, meta in sorted(meta_map.items()):
        if not is_document_authorized(meta, role):
            continue
        if category and meta.get("category") != category:
            continue
        if not include_superseded and meta.get("status", "active") != "active":
            continue

        chunk_count = manifest.get(source_name, {}).get("chunk_count", 0)
        sources.append(
            SourceInfo(
                source=source_name,
                title=meta.get("title"),
                category=meta.get("category", "General"),
                version=meta.get("version", "v1.0"),
                effective_date=meta.get("effective_date", "2026-01-01"),
                access_level=meta.get("access_level", "employee"),
                status=meta.get("status", "active"),
                file_format=meta.get("file_format", Path(source_name).suffix.lstrip(".")),
                chunk_count=chunk_count,
            )
        )
    return sources


@app.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    role: UserRole = Form(default="employee"),
    category: str = Form(default="Endpoint_Support"),
    version: str = Form(default="v1.0"),
    effective_date: str = Form(default="2026-03-01"),
    access_level: UserRole = Form(default="employee"),
    title: Optional[str] = Form(default=None),
) -> UploadResponse:
    """Authorized document upload and incremental vector indexing."""
    # Enforce server-side RBAC on uploads: only it_support and security_admin may upload
    if role == "employee":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Employees are not authorized to upload or index knowledge base documents.",
        )

    # Prevent privilege escalation where it_support tries to label or overwrite security_admin docs
    if role == "it_support" and access_level == "security_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="IT Support cannot assign 'security_admin' access level.",
        )

    if category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid category '{category}'. Valid options: {VALID_CATEGORIES}",
        )

    filename = Path(file.filename or "").name
    if not filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must have a valid filename.",
        )

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_UPLOAD_EXTENSIONS)}",
        )

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds 10 MB limit.",
        )

    settings = get_settings()
    raw_dir = settings.resolve_path(settings.data_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    target_path = raw_dir / filename
    target_path.write_bytes(content)

    doc_meta = {
        "source": filename,
        "title": title or Path(filename).stem.replace("_", " ").title(),
        "category": category,
        "version": version,
        "effective_date": effective_date,
        "access_level": access_level,
        "status": "active",
        "file_format": ext.lstrip("."),
    }

    store = get_vector_store_manager()
    try:
        chunks_indexed, skipped = store.index_uploaded_file(target_path, doc_meta)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to parse and index file: {exc}",
        ) from exc

    msg = (
        f"Document '{filename}' already indexed with identical content (skipped re-embedding)."
        if skipped
        else f"Document '{filename}' indexed into {chunks_indexed} chunks."
    )
    return UploadResponse(
        status="ok",
        source=filename,
        chunks_indexed=chunks_indexed,
        skipped_unchanged=skipped,
        message=msg,
    )


@app.get("/metrics")
def get_evaluation_metrics():
    """Return latest saved evaluation report metrics."""
    settings = get_settings()
    report_path = settings.resolve_path(settings.eval_report_path)
    if not report_path.exists():
        return {
            "status": "not_run",
            "message": "No evaluation report found yet. Run evaluation/run_retrieval_eval.py to generate metrics.",
        }
    return json.loads(report_path.read_text(encoding="utf-8"))
