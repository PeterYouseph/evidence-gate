"""SQLAlchemy 2.0 relational models for Audit Logs, HITL Gaps, and Eval Run Snapshots."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for EvidenceGate tables."""


class QueryAuditLog(Base):
    """Immutable compliance audit log recorded for every query."""

    __tablename__ = "query_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    sanitized_query: Mapped[str] = mapped_column(Text, nullable=False)
    retrieval_version: Mapped[str] = mapped_column(String(64), nullable=False)
    llm_provider: Mapped[str] = mapped_column(String(32), nullable=False)
    abstained: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    blocked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    pii_redacted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    faithfulness_score: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    citation_precision: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    top_retrieval_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    total_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    citation_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class FeedbackGap(Base):
    """HITL triage record created when EvidenceGate abstains or receives reviewer feedback."""

    __tablename__ = "feedback_gaps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    sanitized_query: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(String(128), nullable=False)
    top_retrieval_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    reviewer_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_doc_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    promoted_case_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


class EvalRunSnapshot(Base):
    """Persisted evaluation scorecard for version-to-version retrieval comparison."""

    __tablename__ = "eval_run_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    run_label: Mapped[str] = mapped_column(String(64), nullable=False)
    retrieval_version: Mapped[str] = mapped_column(String(64), nullable=False)
    total_cases: Mapped[int] = mapped_column(Integer, nullable=False)
    faithfulness: Mapped[float] = mapped_column(Float, nullable=False)
    context_recall: Mapped[float] = mapped_column(Float, nullable=False)
    citation_precision: Mapped[float] = mapped_column(Float, nullable=False)
    abstention_accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    security_pass_rate: Mapped[float] = mapped_column(Float, nullable=False)
    p95_latency_ms: Mapped[float] = mapped_column(Float, nullable=False)
    avg_cost_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
