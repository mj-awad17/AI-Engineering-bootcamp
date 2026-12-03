"""Compare Chunking Configurations A (300/50), B (600/100), and C (1000/150)
on retrieval metrics (Hit@1, Hit@3, MRR@3, chunk counts, avg chunk length)
to justify the production chunking configuration.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from langchain_huggingface import HuggingFaceEmbeddings

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import CHUNKING_EXPERIMENTS, get_settings
from src.ingestion import chunk_documents, load_all_documents
from src.security import is_document_authorized


# Development benchmark queries (kept separate from the 60-question independent eval set)
CHUNKING_BENCHMARK_QUERIES: List[Dict[str, Any]] = [
    {
        "query": "What RAM and SSD specs do Engineering staff get in the laptop refresh?",
        "expected_source": "laptop_provisioning_sop.pdf",
        "expected_keywords": ["32 gb ram", "1 tb"],
        "role": "employee",
    },
    {
        "query": "Which command forces Jamf Pro inventory check-in on macOS?",
        "expected_source": "macos_jamf_troubleshooting.md",
        "expected_keywords": ["sudo jamf recon"],
        "role": "it_support",
    },
    {
        "query": "How do you suspend BitLocker for one reboot before a BIOS update?",
        "expected_source": "windows_bitlocker_recovery.docx",
        "expected_keywords": ["manage-bde", "rebootcount 1"],
        "role": "it_support",
    },
    {
        "query": "What is the maximum VPN session duration on AegisConnect ZTNA?",
        "expected_source": "vpn_client_guide_v2.md",
        "expected_keywords": ["12 hours"],
        "role": "employee",
    },
    {
        "query": "Which VLAN is used for BYOD personal devices?",
        "expected_source": "vlan_firewall_ports.csv",
        "expected_keywords": ["40", "byod"],
        "role": "it_support",
    },
    {
        "query": "What is the minimum passphrase length for privileged admin accounts?",
        "expected_source": "password_policy_2025_v2.pdf",
        "expected_keywords": ["20 characters"],
        "role": "employee",
    },
    {
        "query": "What is the SLA for immediate involuntary termination token revocation?",
        "expected_source": "ad_account_unlock_runbook.docx",
        "expected_keywords": ["15 minutes"],
        "role": "it_support",
    },
    {
        "query": "What happens if an employee clicks a phishing link and disconnects network?",
        "expected_source": "phishing_reporting_employee_guide.md",
        "expected_keywords": ["9111"],
        "role": "employee",
    },
    {
        "query": "What is the remediation SLA for CISA KEV exploited critical vulnerabilities?",
        "expected_source": "patch_management_sla_matrix.csv",
        "expected_keywords": ["48 hours"],
        "role": "it_support",
    },
    {
        "query": "Where are sealed Break-Glass physical envelopes stored?",
        "expected_source": "pam_breakglass_vault_sop.txt",
        "expected_keywords": ["vault room b12"],
        "role": "security_admin",
    },
]


def is_chunk_relevant(chunk, item: Dict[str, Any]) -> bool:
    if chunk.metadata.get("source") != item["expected_source"]:
        return False
    text_lower = chunk.page_content.lower()
    return all(kw.lower() in text_lower for kw in item["expected_keywords"])


def run_chunking_comparison() -> Dict[str, Any]:
    settings = get_settings()
    raw_docs = load_all_documents()
    embedder = HuggingFaceEmbeddings(
        model_name=settings.embedding_model_name,
        model_kwargs={"device": settings.embedding_device},
        encode_kwargs={"normalize_embeddings": True},
    )

    query_texts = [q["query"] for q in CHUNKING_BENCHMARK_QUERIES]
    query_vecs = np.array(embedder.embed_documents(query_texts), dtype=np.float32)

    results: Dict[str, Any] = {"configs": {}}

    for cfg_name, cfg in CHUNKING_EXPERIMENTS.items():
        chunks = chunk_documents(
            raw_docs,
            chunk_size=cfg["chunk_size"],
            chunk_overlap=cfg["chunk_overlap"],
        )
        chunk_texts = [c.page_content for c in chunks]
        chunk_vecs = np.array(embedder.embed_documents(chunk_texts), dtype=np.float32)

        lengths = [len(t) for t in chunk_texts]
        hit1_list: List[float] = []
        hit3_list: List[float] = []
        mrr3_list: List[float] = []

        for q_idx, item in enumerate(CHUNKING_BENCHMARK_QUERIES):
            # Filter authorized & active chunks before scoring
            auth_indices = [
                i
                for i, c in enumerate(chunks)
                if is_document_authorized(c.metadata, item["role"])
                and c.metadata.get("status", "active") == "active"
            ]
            sims = chunk_vecs[auth_indices] @ query_vecs[q_idx]
            ranked_order = np.argsort(-sims)[:3]
            top_chunks = [chunks[auth_indices[idx]] for idx in ranked_order]

            rel_flags = [is_chunk_relevant(c, item) for c in top_chunks]
            hit1_list.append(1.0 if rel_flags and rel_flags[0] else 0.0)
            hit3_list.append(1.0 if any(rel_flags) else 0.0)
            rr = 0.0
            for rank, is_rel in enumerate(rel_flags, start=1):
                if is_rel:
                    rr = 1.0 / rank
                    break
            mrr3_list.append(rr)

        results["configs"][cfg_name] = {
            "chunk_size": cfg["chunk_size"],
            "chunk_overlap": cfg["chunk_overlap"],
            "total_chunks": len(chunks),
            "avg_chunk_chars": round(float(np.mean(lengths)), 1),
            "max_chunk_chars": int(np.max(lengths)),
            "hit_at_1": round(float(np.mean(hit1_list)), 4),
            "hit_at_3": round(float(np.mean(hit3_list)), 4),
            "mrr_at_3": round(float(np.mean(mrr3_list)), 4),
        }

    out_path = PROJECT_ROOT / "evaluation" / "reports" / "chunking_comparison.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    return results


if __name__ == "__main__":
    run_chunking_comparison()
