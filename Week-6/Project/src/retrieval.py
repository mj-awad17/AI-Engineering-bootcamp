"""Advanced retrieval: pre-retrieval RBAC filtering, dense vector search,
BM25 keyword search, and hybrid Reciprocal Rank Fusion (RRF).
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from langchain_core.documents import Document
from rank_bm25 import BM25Okapi

from src.config import get_settings
from src.models import RetrievalMode, RetrievedChunk, UserRole
from src.security import get_allowed_access_levels, is_document_authorized
from src.vector_store import VectorStoreManager, get_vector_store_manager


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "he",
    "in", "is", "it", "its", "of", "on", "or", "that", "the", "to", "was", "were",
    "will", "with", "what", "when", "where", "who", "whom", "which", "why", "how",
    "can", "could", "should", "would", "do", "does", "did", "i", "we", "you", "my",
    "our", "your", "they", "their", "this", "these", "those", "there", "if", "about",
}


def tokenize_for_bm25(text: str) -> List[str]:
    """Lowercase alphanumeric tokenizer that removes common stopwords."""
    tokens = re.findall(r"[a-z0-9][a-z0-9_\-\.]*", text.lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


def build_chroma_where_filter(
    role: UserRole,
    category: Optional[str] = None,
    source: Optional[str] = None,
    version: Optional[str] = None,
    active_only: bool = True,
) -> Dict[str, Any]:
    """Construct Chroma `where` metadata filter enforcing RBAC before retrieval."""
    allowed_levels = get_allowed_access_levels(role)
    conditions: List[Dict[str, Any]] = [{"access_level": {"$in": allowed_levels}}]

    if active_only:
        conditions.append({"status": "active"})
    if category:
        conditions.append({"category": category})
    if source:
        conditions.append({"source": source})
    if version:
        conditions.append({"version": version})

    if len(conditions) == 1:
        return conditions[0]
    return {"$and": conditions}


def matches_filters(
    doc: Document,
    role: UserRole,
    category: Optional[str] = None,
    source: Optional[str] = None,
    version: Optional[str] = None,
    active_only: bool = True,
) -> bool:
    """In-memory metadata + RBAC check applied prior to BM25 scoring."""
    meta = doc.metadata
    if not is_document_authorized(meta, role):
        return False
    if active_only and meta.get("status", "active") != "active":
        return False
    if category and meta.get("category") != category:
        return False
    if source and meta.get("source") != source:
        return False
    if version and meta.get("version") != version:
        return False
    return True


class HybridRetriever:
    """Supports dense, BM25 keyword, and RRF hybrid retrieval with RBAC & thresholds."""

    def __init__(self, store_manager: Optional[VectorStoreManager] = None) -> None:
        self.settings = get_settings()
        self.store = store_manager or get_vector_store_manager()

    def _dense_search(
        self,
        query: str,
        role: UserRole,
        top_k: int,
        category: Optional[str],
        source: Optional[str],
        version: Optional[str],
        active_only: bool,
    ) -> List[Tuple[Document, float]]:
        where_filter = build_chroma_where_filter(
            role=role,
            category=category,
            source=source,
            version=version,
            active_only=active_only,
        )
        return self.store.similarity_search(query=query, k=top_k, chroma_filter=where_filter)

    def _bm25_search(
        self,
        query: str,
        role: UserRole,
        top_k: int,
        category: Optional[str],
        source: Optional[str],
        version: Optional[str],
        active_only: bool,
        candidate_docs: Optional[List[Document]] = None,
    ) -> List[Tuple[Document, float]]:
        all_docs = candidate_docs if candidate_docs is not None else self.store.get_all_chunks()
        # Strict pre-retrieval RBAC & metadata filtering before BM25 indexing
        authorized_docs = [
            d
            for d in all_docs
            if matches_filters(
                d,
                role=role,
                category=category,
                source=source,
                version=version,
                active_only=active_only,
            )
        ]
        if not authorized_docs:
            return []

        query_tokens = tokenize_for_bm25(query)
        if not query_tokens:
            return []

        corpus_tokens = [tokenize_for_bm25(d.page_content) for d in authorized_docs]
        bm25 = BM25Okapi(corpus_tokens)
        # Prevent IDF from collapsing to <= 0 when metadata filters narrow the corpus to a few chunks
        if len(authorized_docs) < 10:
            bm25.idf = {tok: max(val, 0.5) for tok, val in bm25.idf.items()}
        raw_scores = bm25.get_scores(query_tokens)

        scored: List[Tuple[Document, float]] = []
        for doc, raw in zip(authorized_docs, raw_scores):
            if raw > 0:
                # Saturating normalization to [0, 1) so weak 1-word hits stay low
                norm_score = float(raw / (raw + 4.0))
                scored.append((doc, norm_score))

        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:top_k]

    def retrieve(
        self,
        query: str,
        role: UserRole = "employee",
        mode: RetrievalMode = "hybrid",
        top_k: int = 5,
        min_relevance_threshold: Optional[float] = None,
        category: Optional[str] = None,
        source: Optional[str] = None,
        version: Optional[str] = None,
        active_only: bool = True,
        candidate_docs: Optional[List[Document]] = None,
    ) -> List[RetrievedChunk]:
        """Retrieve authorized chunks using dense, bm25, or hybrid (RRF)."""
        threshold = (
            self.settings.min_relevance_threshold
            if min_relevance_threshold is None
            else min_relevance_threshold
        )
        rrf_k = self.settings.rrf_k
        pool_k = max(top_k * 3, 15)

        ranked_results: List[Tuple[Document, float, str]] = []

        if mode == "dense":
            dense_hits = self._dense_search(
                query, role, pool_k, category, source, version, active_only
            )
            for doc, score in dense_hits:
                if score >= threshold:
                    ranked_results.append((doc, score, "dense"))

        elif mode == "bm25":
            bm25_hits = self._bm25_search(
                query, role, pool_k, category, source, version, active_only, candidate_docs
            )
            for doc, score in bm25_hits:
                if score >= threshold:
                    ranked_results.append((doc, score, "bm25"))

        elif mode == "hybrid":
            dense_hits = self._dense_search(
                query, role, pool_k, category, source, version, active_only
            )
            bm25_hits = self._bm25_search(
                query, role, pool_k, category, source, version, active_only, candidate_docs
            )

            # Build RRF fused ranking
            rrf_scores: Dict[str, float] = {}
            best_component_score: Dict[str, float] = {}
            doc_by_id: Dict[str, Document] = {}

            for rank, (doc, d_score) in enumerate(dense_hits, start=1):
                cid = doc.metadata.get("chunk_id", doc.page_content[:40])
                doc_by_id[cid] = doc
                best_component_score[cid] = max(best_component_score.get(cid, 0.0), d_score)
                if d_score >= threshold * 0.6:
                    rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)

            for rank, (doc, b_score) in enumerate(bm25_hits, start=1):
                cid = doc.metadata.get("chunk_id", doc.page_content[:40])
                doc_by_id[cid] = doc
                best_component_score[cid] = max(best_component_score.get(cid, 0.0), b_score)
                if b_score >= threshold * 0.6:
                    rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)

            max_possible_rrf = 2.0 / (rrf_k + 1.0)
            fused_list: List[Tuple[Document, float, str]] = []
            for cid, raw_rrf in rrf_scores.items():
                norm_rrf = min(1.0, raw_rrf / max_possible_rrf)
                # Ensure at least one retriever cleared the relevance threshold
                if best_component_score.get(cid, 0.0) >= threshold:
                    fused_list.append((doc_by_id[cid], round(norm_rrf, 4), "hybrid_rrf"))

            fused_list.sort(key=lambda item: item[1], reverse=True)
            ranked_results = fused_list

        else:
            raise ValueError(f"Unsupported retrieval mode: {mode}")

        # Slice top_k and assign clean [C1], [C2]... citation labels
        final_chunks: List[RetrievedChunk] = []
        for idx, (doc, score, method) in enumerate(ranked_results[:top_k], start=1):
            meta = dict(doc.metadata)
            chunk_id = meta.get("chunk_id", f"chunk_{idx:03d}")
            # Double-check RBAC invariant before returning
            if not is_document_authorized(meta, role):
                continue
            final_chunks.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    citation_label=f"C{idx}",
                    content=doc.page_content,
                    score=round(float(score), 4),
                    retrieval_method=method,
                    metadata=meta,
                )
            )

        return final_chunks
