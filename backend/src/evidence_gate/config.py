"""Typed application settings via Pydantic BaseSettings (zero hardcoded secrets)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

LLMProviderName = Literal["demo", "ollama", "gemini", "anthropic", "openai", "bedrock"]


def _default_corpus_dir() -> Path:
    # backend/src/evidence_gate/config.py -> repo_root/data/corpus
    candidate = Path(__file__).resolve().parents[3] / "data" / "corpus"
    if candidate.is_dir():
        return candidate
    return Path("data/corpus")


def _default_gold_eval_path() -> Path:
    candidate = Path(__file__).resolve().parents[3] / "evals" / "gold_dataset.jsonl"
    if candidate.parent.is_dir():
        return candidate
    return Path("evals/gold_dataset.jsonl")


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="EVIDENCE_GATE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "EvidenceGate"
    environment: Literal["development", "test", "production"] = "development"
    database_url: str = Field(
        default="sqlite:///./evidence_gate.db",
        description="SQLAlchemy URL (PostgreSQL+pgvector in prod/Docker, SQLite for zero-setup local/demo).",
    )
    corpus_dir: Path = Field(default_factory=_default_corpus_dir)
    gold_eval_path: Path = Field(default_factory=_default_gold_eval_path)

    llm_provider: LLMProviderName = "demo"
    llm_model: str = "deterministic-grounded-v1"
    llm_api_key: str | None = Field(default=None, repr=False)
    ollama_base_url: str = "http://localhost:11434"

    retrieval_version: str = "hybrid-rrf-v1"
    embedding_dim: int = 384
    top_k: int = 5
    min_retrieval_score: float = 0.24
    min_claim_grounding_score: float = 0.34
    max_query_chars: int = 2000
    max_token_budget: int = 4096

    public_demo_mode: bool = False
    rate_limit_per_min: int = 60
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    cors_origin_regex: str | None = None
    otel_exporter: Literal["memory", "console", "otlp"] = "memory"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]
