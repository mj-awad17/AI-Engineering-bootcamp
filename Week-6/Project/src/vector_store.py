"""Persistent ChromaDB vector store with local HuggingFace embeddings
and SHA-256 manifest deduplication to avoid re-embedding unchanged documents.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from src.config import get_settings
from src.ingestion import (
    chunk_documents,
    compute_file_sha256,
    load_metadata_manifest,
    load_single_file,
)


class VectorStoreManager:
    """Manages persistent embeddings, Chroma collection, and incremental index manifest."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.persist_dir = self.settings.resolve_path(self.settings.chroma_persist_dir)
        self.manifest_path = self.settings.resolve_path(self.settings.index_manifest_path)
        self.collection_name = self.settings.chroma_collection_name
        self._lock = threading.Lock()
        self._embeddings: Optional[HuggingFaceEmbeddings] = None
        self._vectorstore: Optional[Chroma] = None

    @property
    def embeddings(self) -> HuggingFaceEmbeddings:
        if self._embeddings is None:
            self._embeddings = HuggingFaceEmbeddings(
                model_name=self.settings.embedding_model_name,
                model_kwargs={"device": self.settings.embedding_device},
                encode_kwargs={"normalize_embeddings": True},
            )
        return self._embeddings

    @property
    def vectorstore(self) -> Chroma:
        if self._vectorstore is None:
            self.persist_dir.mkdir(parents=True, exist_ok=True)
            self._vectorstore = Chroma(
                collection_name=self.collection_name,
                embedding_function=self.embeddings,
                persist_directory=str(self.persist_dir),
                collection_metadata={"hnsw:space": "cosine"},
            )
        return self._vectorstore

    def load_index_manifest(self) -> Dict[str, Any]:
        if not self.manifest_path.exists():
            return {"documents": {}, "embedding_model": self.settings.embedding_model_name}
        return json.loads(self.manifest_path.read_text(encoding="utf-8"))

    def save_index_manifest(self, manifest: Dict[str, Any]) -> None:
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        self.manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    def sync_directory(
        self,
        data_dir: Optional[Path] = None,
        metadata_path: Optional[Path] = None,
        force_reindex: bool = False,
    ) -> Dict[str, Any]:
        """Synchronize raw documents into Chroma, skipping unchanged files."""
        raw_dir = data_dir or self.settings.resolve_path(self.settings.data_dir)
        meta_map = load_metadata_manifest(metadata_path)
        manifest = self.load_index_manifest()
        indexed_docs = manifest.setdefault("documents", {})

        stats = {
            "embedded_files": [],
            "skipped_unchanged_files": [],
            "removed_files": [],
            "total_chunks_added": 0,
        }

        if not raw_dir.exists():
            return stats

        with self._lock:
            current_files: Dict[str, Path] = {}
            for p in sorted(raw_dir.iterdir()):
                if p.is_file() and p.suffix.lower() in {".pdf", ".docx", ".txt", ".md", ".markdown", ".csv"}:
                    current_files[p.name] = p

            # Remove deleted files from Chroma & manifest
            for old_source in list(indexed_docs.keys()):
                if old_source not in current_files:
                    old_ids = indexed_docs[old_source].get("chunk_ids", [])
                    if old_ids:
                        self.vectorstore.delete(ids=old_ids)
                    del indexed_docs[old_source]
                    stats["removed_files"].append(old_source)

            for source_name, file_path in current_files.items():
                file_hash = compute_file_sha256(file_path)
                doc_meta = meta_map.get(source_name, {"source": source_name})
                meta_sig = json.dumps(doc_meta, sort_keys=True)
                existing = indexed_docs.get(source_name)

                unchanged = (
                    not force_reindex
                    and existing is not None
                    and existing.get("file_hash") == file_hash
                    and existing.get("meta_sig") == meta_sig
                    and existing.get("chunk_size") == self.settings.chunk_size
                    and existing.get("chunk_overlap") == self.settings.chunk_overlap
                    and manifest.get("embedding_model") == self.settings.embedding_model_name
                )

                if unchanged:
                    stats["skipped_unchanged_files"].append(source_name)
                    continue

                # Delete old chunks if file changed
                if existing and existing.get("chunk_ids"):
                    self.vectorstore.delete(ids=existing["chunk_ids"])

                loaded = load_single_file(file_path, doc_meta)
                chunks = chunk_documents(loaded)
                if not chunks:
                    continue

                chunk_ids = [c.metadata["chunk_id"] for c in chunks]
                self.vectorstore.add_documents(documents=chunks, ids=chunk_ids)

                indexed_docs[source_name] = {
                    "file_hash": file_hash,
                    "meta_sig": meta_sig,
                    "chunk_ids": chunk_ids,
                    "chunk_count": len(chunk_ids),
                    "chunk_size": self.settings.chunk_size,
                    "chunk_overlap": self.settings.chunk_overlap,
                    "metadata": doc_meta,
                    "indexed_at": datetime.now(timezone.utc).isoformat(),
                }
                stats["embedded_files"].append(source_name)
                stats["total_chunks_added"] += len(chunk_ids)

            manifest["embedding_model"] = self.settings.embedding_model_name
            self.save_index_manifest(manifest)

        return stats

    def index_uploaded_file(
        self,
        file_path: Path,
        doc_meta: Dict[str, Any],
    ) -> Tuple[int, bool]:
        """Index a single uploaded file into Chroma & update metadata + manifest.

        Returns (chunks_indexed, skipped_unchanged).
        """
        source_name = doc_meta["source"]
        file_hash = compute_file_sha256(file_path)
        meta_sig = json.dumps(doc_meta, sort_keys=True)

        with self._lock:
            manifest = self.load_index_manifest()
            indexed_docs = manifest.setdefault("documents", {})
            existing = indexed_docs.get(source_name)

            if (
                existing is not None
                and existing.get("file_hash") == file_hash
                and existing.get("meta_sig") == meta_sig
            ):
                return existing.get("chunk_count", 0), True

            if existing and existing.get("chunk_ids"):
                self.vectorstore.delete(ids=existing["chunk_ids"])

            loaded = load_single_file(file_path, doc_meta)
            chunks = chunk_documents(loaded)
            if not chunks:
                return 0, False

            chunk_ids = [c.metadata["chunk_id"] for c in chunks]
            self.vectorstore.add_documents(documents=chunks, ids=chunk_ids)

            indexed_docs[source_name] = {
                "file_hash": file_hash,
                "meta_sig": meta_sig,
                "chunk_ids": chunk_ids,
                "chunk_count": len(chunk_ids),
                "chunk_size": self.settings.chunk_size,
                "chunk_overlap": self.settings.chunk_overlap,
                "metadata": doc_meta,
                "indexed_at": datetime.now(timezone.utc).isoformat(),
            }
            manifest["embedding_model"] = self.settings.embedding_model_name
            self.save_index_manifest(manifest)

            # Persist metadata into data/metadata.json so restarts retain uploaded doc metadata
            meta_file = self.settings.resolve_path(self.settings.metadata_path)
            existing_meta_list: List[Dict[str, Any]] = []
            if meta_file.exists():
                existing_meta_list = json.loads(meta_file.read_text(encoding="utf-8"))
            updated_meta = [m for m in existing_meta_list if m.get("source") != source_name]
            updated_meta.append(doc_meta)
            meta_file.write_text(json.dumps(updated_meta, indent=2), encoding="utf-8")

            return len(chunks), False

    def similarity_search(
        self,
        query: str,
        k: int = 5,
        chroma_filter: Optional[Dict[str, Any]] = None,
    ) -> List[Tuple[Document, float]]:
        """Run dense similarity search with optional Chroma metadata filter."""
        results = self.vectorstore.similarity_search_with_relevance_scores(
            query=query,
            k=k,
            filter=chroma_filter,
        )
        # Clamp scores cleanly into [0.0, 1.0]
        return [(doc, max(0.0, min(1.0, float(score)))) for doc, score in results]

    def get_all_chunks(self) -> List[Document]:
        """Fetch all stored chunks & metadata directly from persistent Chroma."""
        raw = self.vectorstore.get(include=["documents", "metadatas"])
        docs: List[Document] = []
        texts = raw.get("documents") or []
        metas = raw.get("metadatas") or []
        for text, meta in zip(texts, metas):
            if text:
                docs.append(Document(page_content=text, metadata=meta or {}))
        return docs

    def get_stats(self) -> Dict[str, Any]:
        """Return persistent store readiness and counts."""
        manifest = self.load_index_manifest()
        docs_map = manifest.get("documents", {})
        total_chunks = sum(d.get("chunk_count", 0) for d in docs_map.values())
        try:
            chroma_count = self.vectorstore._collection.count()
        except Exception:
            chroma_count = total_chunks
        return {
            "ready": chroma_count > 0,
            "indexed_documents": len(docs_map),
            "indexed_chunks": chroma_count,
        }


_store_manager: Optional[VectorStoreManager] = None


def get_vector_store_manager() -> VectorStoreManager:
    global _store_manager
    if _store_manager is None:
        _store_manager = VectorStoreManager()
    return _store_manager
