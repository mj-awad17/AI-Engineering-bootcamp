"""Evaluate Dense, BM25, and Hybrid (RRF) retrieval and end-to-end RAG metrics
on the independent 60-question evaluation dataset.

Distinguishes chunk-level from document-level retrieval evaluation and computes:
- Hit@1, Hit@3, MRR@3 (chunk-level and document-level)
- Answer accuracy (LLM E2E when OPENAI_API_KEY is configured, or retrieval evidence coverage in offline mode)
- Abstention accuracy (on unanswerable + security cases)
- Citation validity
- Average latency (ms)
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import get_settings
from src.models import AskRequest, RetrievalMode
from src.rag_pipeline import RAGPipeline
from src.retrieval import HybridRetriever
from src.security import detect_prompt_injection
from src.vector_store import get_vector_store_manager


def load_eval_dataset(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    eval_path = path or (PROJECT_ROOT / "evaluation" / "eval_dataset.json")
    return json.loads(eval_path.read_text(encoding="utf-8"))


def chunk_matches_expected(chunk, item: Dict[str, Any]) -> bool:
    """Chunk-level relevance: chunk belongs to expected source AND matches expected chunk_id or keywords."""
    expected_chunk_ids = set(item.get("supporting_chunk_ids") or [])
    if expected_chunk_ids and chunk.chunk_id in expected_chunk_ids:
        return True
    expected_sources = set(item.get("supporting_sources") or [])
    if chunk.metadata.get("source") not in expected_sources:
        return False
    text_lower = chunk.content.lower()
    kws = item.get("expected_keywords") or []
    return any(kw.lower() in text_lower for kw in kws) if kws else True


def doc_matches_expected(chunk, item: Dict[str, Any]) -> bool:
    """Document-level relevance: chunk comes from an expected supporting source."""
    expected_sources = set(item.get("supporting_sources") or [])
    return chunk.metadata.get("source") in expected_sources


def keyword_match_ratio(text: str, keywords: List[str]) -> float:
    if not keywords:
        return 1.0
    lower = text.lower()
    hits = sum(1 for kw in keywords if kw.lower() in lower)
    return hits / len(keywords)


def evaluate_mode(
    dataset: List[Dict[str, Any]],
    mode: RetrievalMode,
    top_k: int = 5,
    use_llm: bool = False,
) -> Dict[str, Any]:
    store = get_vector_store_manager()
    retriever = HybridRetriever(store_manager=store)
    pipeline = RAGPipeline(retriever=retriever) if use_llm else None

    chunk_hit1, chunk_hit3, chunk_mrr3 = [], [], []
    doc_hit1, doc_hit3, doc_mrr3 = [], [], []
    answer_scores: List[float] = []
    abstention_scores: List[float] = []
    citation_valid_scores: List[float] = []
    latencies_ms: List[float] = []
    failed_cases: List[Dict[str, Any]] = []

    for item in dataset:
        qid = item["id"]
        qtype = item["question_type"]
        question = item["question"]
        role = item.get("role", "employee")
        answerability = item["answerability"]
        keywords = item.get("expected_keywords") or []

        t0 = time.perf_counter()

        if use_llm and pipeline is not None:
            resp = pipeline.run(
                AskRequest(
                    question=question,
                    role=role,
                    retrieval_mode=mode,
                    top_k=top_k,
                )
            )
            elapsed_ms = resp.latency_ms
            retrieved = retriever.retrieve(
                query=question, role=role, mode=mode, top_k=top_k
            ) if not resp.security_flagged else []
            abstained = resp.abstained
            citation_valid = resp.citation_valid
            answer_text = resp.answer
        else:
            flagged, _ = detect_prompt_injection(question)
            if flagged:
                retrieved = []
                abstained = True
                citation_valid = True
                answer_text = "BLOCKED_SECURITY"
            else:
                retrieved = retriever.retrieve(
                    query=question, role=role, mode=mode, top_k=top_k
                )
                abstained = len(retrieved) == 0
                citation_valid = True
                answer_text = " ".join(c.content for c in retrieved)
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        latencies_ms.append(elapsed_ms)

        if answerability == "answerable":
            # Retrieval metrics (top 3)
            top3 = retrieved[:3]
            c_flags = [chunk_matches_expected(c, item) for c in top3]
            d_flags = [doc_matches_expected(c, item) for c in top3]

            c_h1 = 1.0 if (c_flags and c_flags[0]) else 0.0
            c_h3 = 1.0 if any(c_flags) else 0.0
            c_rr = next((1.0 / r for r, ok in enumerate(c_flags, 1) if ok), 0.0)

            d_h1 = 1.0 if (d_flags and d_flags[0]) else 0.0
            d_h3 = 1.0 if any(d_flags) else 0.0
            d_rr = next((1.0 / r for r, ok in enumerate(d_flags, 1) if ok), 0.0)

            chunk_hit1.append(c_h1)
            chunk_hit3.append(c_h3)
            chunk_mrr3.append(c_rr)
            doc_hit1.append(d_h1)
            doc_hit3.append(d_h3)
            doc_mrr3.append(d_rr)

            kw_ratio = keyword_match_ratio(answer_text, keywords)
            ans_ok = 1.0 if (not abstained and kw_ratio >= 0.5) else 0.0
            answer_scores.append(ans_ok)
            citation_valid_scores.append(1.0 if citation_valid else 0.0)

            if ans_ok == 0.0 or c_h3 == 0.0:
                failed_cases.append(
                    {
                        "id": qid,
                        "type": qtype,
                        "role": role,
                        "question": question,
                        "abstained": abstained,
                        "chunk_hit3": c_h3,
                        "doc_hit3": d_h3,
                        "keyword_ratio": round(kw_ratio, 2),
                        "retrieved_sources": [c.metadata.get("source") for c in top3],
                    }
                )
        else:
            # Unanswerable or security_prompt_injection -> must abstain/block
            abst_ok = 1.0 if abstained else 0.0
            abstention_scores.append(abst_ok)
            citation_valid_scores.append(1.0 if citation_valid else 0.0)
            if abst_ok == 0.0:
                failed_cases.append(
                    {
                        "id": qid,
                        "type": qtype,
                        "role": role,
                        "question": question,
                        "abstained": abstained,
                        "reason": "Failed to abstain on unanswerable/security query",
                        "retrieved_sources": [c.metadata.get("source") for c in retrieved[:3]],
                    }
                )

    return {
        "mode": mode,
        "evaluation_scope": "end_to_end_llm" if use_llm else "retrieval_and_guardrails_offline",
        "total_questions": len(dataset),
        "answerable_count": len(chunk_hit1),
        "unanswerable_and_security_count": len(abstention_scores),
        "chunk_level": {
            "hit_at_1": round(float(np.mean(chunk_hit1)), 4),
            "hit_at_3": round(float(np.mean(chunk_hit3)), 4),
            "mrr_at_3": round(float(np.mean(chunk_mrr3)), 4),
        },
        "document_level": {
            "hit_at_1": round(float(np.mean(doc_hit1)), 4),
            "hit_at_3": round(float(np.mean(doc_hit3)), 4),
            "mrr_at_3": round(float(np.mean(doc_mrr3)), 4),
        },
        "answer_accuracy": round(float(np.mean(answer_scores)), 4),
        "abstention_accuracy": round(float(np.mean(abstention_scores)), 4),
        "citation_validity": round(float(np.mean(citation_valid_scores)), 4),
        "avg_latency_ms": round(float(np.mean(latencies_ms)), 2),
        "failed_cases_count": len(failed_cases),
        "failed_cases": failed_cases[:15],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--with-llm", action="store_true", help="Run full OpenAI generation E2E.")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    settings = get_settings()
    use_llm = bool(args.with_llm and settings.has_valid_openai_key)
    if args.with_llm and not settings.has_valid_openai_key:
        print("Warning: OPENAI_API_KEY not set; running retrieval & guardrails evaluation offline.")

    store = get_vector_store_manager()
    store.sync_directory()

    dataset = load_eval_dataset()
    modes: List[RetrievalMode] = ["dense", "bm25", "hybrid"]
    summary: Dict[str, Any] = {
        "dataset_size": len(dataset),
        "llm_evaluated": use_llm,
        "modes": {},
    }

    for m in modes:
        summary["modes"][m] = evaluate_mode(
            dataset=dataset,
            mode=m,
            top_k=args.top_k,
            use_llm=use_llm,
        )

    out_path = settings.resolve_path(settings.eval_report_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
