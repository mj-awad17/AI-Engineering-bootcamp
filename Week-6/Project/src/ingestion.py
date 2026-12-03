"""Document ingestion, text cleaning, metadata enrichment, and chunking."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from docx import Document as DocxDocument
from langchain_community.document_loaders import CSVLoader, PyPDFLoader, TextLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config import get_settings


def clean_text(text: str) -> str:
    """Normalize whitespace, line endings, and remove control artifacts."""
    if not text:
        return ""
    # Normalize line endings and replace non-breaking spaces
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    # Remove non-printable control characters except newline and tab
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", cleaned)
    # Collapse trailing spaces on lines
    cleaned = "\n".join(line.strip() for line in cleaned.split("\n"))
    # Collapse 3+ consecutive newlines to 2
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    # Collapse repeated spaces/tabs inside lines
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip()


def compute_file_sha256(file_path: Path) -> str:
    """Compute SHA-256 hex digest for deduplication and incremental indexing."""
    hasher = hashlib.sha256()
    with file_path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            hasher.update(block)
    return hasher.hexdigest()


def load_metadata_manifest(metadata_path: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """Load metadata.json indexed by source filename."""
    settings = get_settings()
    path = metadata_path or settings.resolve_path(settings.metadata_path)
    if not path.exists():
        return {}
    records = json.loads(path.read_text(encoding="utf-8"))
    return {rec["source"]: rec for rec in records}


def load_single_file(file_path: Path, metadata: Dict[str, Any]) -> List[Document]:
    """Load a single file using LangChain document loaders and attach metadata."""
    ext = file_path.suffix.lower()
    raw_docs: List[Document] = []

    if ext == ".pdf":
        loader = PyPDFLoader(str(file_path))
        raw_docs = loader.load()
    elif ext in {".txt", ".md", ".markdown"}:
        loader = TextLoader(str(file_path), encoding="utf-8")
        raw_docs = loader.load()
    elif ext == ".csv":
        loader = CSVLoader(str(file_path), encoding="utf-8")
        raw_docs = loader.load()
    elif ext == ".docx":
        # Read paragraphs and tables cleanly using python-docx into LangChain Document
        docx_obj = DocxDocument(str(file_path))
        parts: List[str] = [p.text for p in docx_obj.paragraphs if p.text.strip()]
        for table in docx_obj.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        raw_docs = [Document(page_content="\n\n".join(parts), metadata={"source": file_path.name})]
    else:
        raise ValueError(f"Unsupported file format: {ext}")

    file_hash = compute_file_sha256(file_path)
    enriched_docs: List[Document] = []
    for idx, doc in enumerate(raw_docs):
        cleaned = clean_text(doc.page_content)
        if not cleaned:
            continue
        merged_meta = {
            "source": metadata.get("source", file_path.name),
            "title": metadata.get("title", file_path.stem),
            "category": metadata.get("category", "General"),
            "version": metadata.get("version", "v1.0"),
            "effective_date": metadata.get("effective_date", "2026-01-01"),
            "access_level": metadata.get("access_level", "employee"),
            "status": metadata.get("status", "active"),
            "file_format": ext.lstrip("."),
            "file_hash": file_hash,
            "page": doc.metadata.get("page", idx),
        }
        enriched_docs.append(Document(page_content=cleaned, metadata=merged_meta))

    return enriched_docs


def load_all_documents(
    data_dir: Optional[Path] = None,
    metadata_path: Optional[Path] = None,
) -> List[Document]:
    """Load all documents from data/raw enriched with metadata.json."""
    settings = get_settings()
    raw_dir = data_dir or settings.resolve_path(settings.data_dir)
    manifest = load_metadata_manifest(metadata_path)

    all_docs: List[Document] = []
    if not raw_dir.exists():
        return all_docs

    for file_path in sorted(raw_dir.iterdir()):
        if not file_path.is_file():
            continue
        if file_path.suffix.lower() not in {".pdf", ".docx", ".txt", ".md", ".markdown", ".csv"}:
            continue
        meta = manifest.get(file_path.name, {"source": file_path.name})
        all_docs.extend(load_single_file(file_path, meta))

    return all_docs


def chunk_documents(
    documents: List[Document],
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
) -> List[Document]:
    """Split documents into chunks with deterministic chunk IDs and full metadata."""
    settings = get_settings()
    c_size = chunk_size or settings.chunk_size
    c_overlap = chunk_overlap if chunk_overlap is not None else settings.chunk_overlap

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=c_size,
        chunk_overlap=c_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
    )

    chunks = splitter.split_documents(documents)

    # Assign deterministic per-source sequential chunk IDs
    per_source_counter: Dict[str, int] = {}
    final_chunks: List[Document] = []
    for chunk in chunks:
        src = chunk.metadata.get("source", "unknown")
        idx = per_source_counter.get(src, 0)
        per_source_counter[src] = idx + 1

        chunk_id = f"{src}::chunk_{idx:03d}"
        chunk.metadata["chunk_id"] = chunk_id
        chunk.metadata["chunk_index"] = idx
        chunk.metadata["chunk_size_config"] = c_size
        chunk.metadata["chunk_overlap_config"] = c_overlap
        final_chunks.append(chunk)

    return final_chunks
