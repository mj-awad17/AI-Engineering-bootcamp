"""Centralized application settings and constants."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Dict, List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application configuration loaded from environment variables / .env."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM Provider (OpenAI)
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")
    openai_temperature: float = Field(default=0.0, alias="OPENAI_TEMPERATURE")
    openai_timeout_seconds: int = Field(default=30, alias="OPENAI_TIMEOUT_SECONDS")

    # Local Embeddings (HuggingFace)
    embedding_model_name: str = Field(
        default="BAAI/bge-small-en-v1.5", alias="EMBEDDING_MODEL_NAME"
    )
    embedding_device: str = Field(default="cpu", alias="EMBEDDING_DEVICE")

    # Storage paths
    chroma_persist_dir: str = Field(
        default="storage/chroma_db", alias="CHROMA_PERSIST_DIR"
    )
    chroma_collection_name: str = Field(
        default="it_secops_docs", alias="CHROMA_COLLECTION_NAME"
    )
    index_manifest_path: str = Field(
        default="storage/index_manifest.json", alias="INDEX_MANIFEST_PATH"
    )
    data_dir: str = Field(default="data/raw", alias="DATA_DIR")
    metadata_path: str = Field(default="data/metadata.json", alias="METADATA_PATH")
    eval_report_path: str = Field(
        default="evaluation/reports/latest_metrics.json", alias="EVAL_REPORT_PATH"
    )

    # Chunking defaults
    chunk_size: int = Field(default=600, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=100, alias="CHUNK_OVERLAP")

    # Retrieval defaults
    default_retrieval_mode: str = Field(
        default="hybrid", alias="DEFAULT_RETRIEVAL_MODE"
    )
    default_top_k: int = Field(default=5, alias="DEFAULT_TOP_K")
    min_relevance_threshold: float = Field(
        default=0.25, alias="MIN_RELEVANCE_THRESHOLD"
    )
    rrf_k: int = Field(default=60, alias="RRF_K")

    # Frontend -> API URL
    api_base_url: str = Field(default="http://127.0.0.1:8000", alias="API_BASE_URL")

    def resolve_path(self, relative_or_abs: str) -> Path:
        p = Path(relative_or_abs)
        return p if p.is_absolute() else (PROJECT_ROOT / p)

    @property
    def has_valid_openai_key(self) -> bool:
        key = (self.openai_api_key or "").strip()
        return bool(key) and key != "your_openai_api_key_here"


# Role-based access hierarchy: each role can access documents in its allowed levels.
ROLE_ACCESS_LEVELS: Dict[str, List[str]] = {
    "employee": ["employee"],
    "it_support": ["employee", "it_support"],
    "security_admin": ["employee", "it_support", "security_admin"],
}

VALID_CATEGORIES: List[str] = [
    "Endpoint_Support",
    "Network_VPN",
    "Identity_IAM",
    "Incident_Response",
    "Security_Compliance",
]

VALID_RETRIEVAL_MODES: List[str] = ["dense", "bm25", "hybrid"]

CHUNKING_EXPERIMENTS: Dict[str, Dict[str, int]] = {
    "A": {"chunk_size": 300, "chunk_overlap": 50},
    "B": {"chunk_size": 600, "chunk_overlap": 100},
    "C": {"chunk_size": 1000, "chunk_overlap": 150},
}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
