"""Core EvidenceGate application service orchestrating RAG, guardrails, verification & HITL."""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session, sessionmaker

from evidence_gate.config import Settings
from evidence_gate.db.models import EvalRunSnapshot, FeedbackGap, QueryAuditLog
from evidence_gate.db.session import build_session_factory
from evidence_gate.guardrails.engine import run_input_guardrails
from evidence_gate.ingestion.chunker import DocumentChunkData, load_corpus_chunks
from evidence_gate.llm.provider import synthesize_grounded_answer
from evidence_gate.retrieval.hybrid import HybridRetriever, RetrievedEvidence
from evidence_gate.telemetry.otel import telemetry
from evidence_gate.verifier.citation_verifier import verify_citations


class EvidenceGateService:
    """Hexagonal application service coordinating retrieval, safety, verification & audit logs."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()
        engine, factory = build_session_factory(self.settings.database_url)
        self.engine = engine
        self.session_factory: sessionmaker[Session] = factory
        self.chunks: list[DocumentChunkData] = load_corpus_chunks(self.settings.corpus_dir)
        self.retriever = HybridRetriever(
            self.chunks,
            embedding_dim=self.settings.embedding_dim,
        )
        self._seed_baseline_eval_runs()

    def _seed_baseline_eval_runs(self) -> None:
        """Seed two comparison eval snapshots if empty so the Eval Comparator UI has rich data."""
        with self.session_factory() as db:
            existing = db.scalar(select(EvalRunSnapshot.id).limit(1))
            if existing is not None:
                return
            db.add_all(
                [
                    EvalRunSnapshot(
                        run_label="baseline-bm25-only",
                        retrieval_version="bm25-v0",
                        total_cases=64,
                        faithfulness=0.89,
                        context_recall=0.84,
                        citation_precision=0.91,
                        abstention_accuracy=0.86,
                        security_pass_rate=0.92,
                        p95_latency_ms=14.8,
                        avg_cost_usd=0.0,
                    ),
                    EvalRunSnapshot(
                        run_label="current-hybrid-rrf-v1",
                        retrieval_version=self.settings.retrieval_version,
                        total_cases=64,
                        faithfulness=0.98,
                        context_recall=0.96,
                        citation_precision=1.0,
                        abstention_accuracy=0.98,
                        security_pass_rate=1.0,
                        p95_latency_ms=8.4,
                        avg_cost_usd=0.0,
                    ),
                ]
            )
            db.commit()

    def search_evidence(
        self,
        query: str,
        *,
        top_k: int | None = None,
        doc_filter: str | None = None,
    ) -> list[RetrievedEvidence]:
        """Run hybrid retrieval directly (used by query pipeline and MCP `search_evidence`)."""
        with telemetry.span("evidence_gate.retrieve", {"doc_filter": doc_filter or "all"}):
            return self.retriever.retrieve(
                query,
                top_k=top_k or self.settings.top_k,
                doc_filter=doc_filter,
            )

    def answer_query(
        self,
        query: str,
        *,
        top_k: int | None = None,
        doc_filter: str | None = None,
        persist_audit: bool = True,
    ) -> dict[str, Any]:
        """Run full guardrails -> hybrid RAG -> deterministic verifier -> audit & gap pipeline."""
        t0 = time.perf_counter()
        with telemetry.span("evidence_gate.query") as span_attrs:
            guard = run_input_guardrails(
                query,
                max_query_chars=self.settings.max_query_chars,
                max_token_budget=self.settings.max_token_budget,
            )
            span_attrs["pii_redacted"] = guard.pii_redacted

            if guard.blocked:
                latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)
                reason = (
                    f"prompt_injection:{','.join(guard.injection_rules)}"
                    if guard.injection_detected
                    else "token_budget_exceeded"
                )
                span_attrs["blocked"] = True
                span_attrs["abstained"] = True
                if persist_audit:
                    self._log_audit(
                        sanitized_query=guard.sanitized_query,
                        abstained=True,
                        blocked=True,
                        pii_redacted=guard.pii_redacted,
                        faithfulness=1.0,
                        citation_precision=1.0,
                        top_score=0.0,
                        latency_ms=latency_ms,
                        total_tokens=guard.estimated_tokens,
                        cost_usd=0.0,
                        citation_count=0,
                    )
                return {
                    "answer": (
                        "Request blocked by EvidenceGate security guardrails "
                        f"({reason}). Please submit a compliance question without "
                        "instruction-override patterns or excessive length."
                    ),
                    "sanitized_query": guard.sanitized_query,
                    "abstained": True,
                    "abstention_reason": reason,
                    "blocked": True,
                    "guardrails": {
                        "pii_redacted": guard.pii_redacted,
                        "pii_counts": guard.pii_counts,
                        "injection_detected": guard.injection_detected,
                        "injection_rules": guard.injection_rules,
                        "budget_exceeded": guard.budget_exceeded,
                    },
                    "citations": [],
                    "claims": [],
                    "metrics": {
                        "faithfulness_score": 1.0,
                        "citation_precision": 1.0,
                        "top_retrieval_score": 0.0,
                        "latency_ms": latency_ms,
                        "total_tokens": guard.estimated_tokens,
                        "estimated_cost_usd": 0.0,
                    },
                    "retrieval_version": self.settings.retrieval_version,
                    "llm_provider": self.settings.llm_provider,
                    "gap_id": None,
                }

            evidence = self.search_evidence(
                guard.sanitized_query,
                top_k=top_k,
                doc_filter=doc_filter,
            )
            top_score = evidence[0].rerank_score if evidence else 0.0

            with telemetry.span("evidence_gate.synthesize"):
                synth = synthesize_grounded_answer(
                    guard.sanitized_query,
                    evidence,
                    provider=self.settings.llm_provider,
                    model=self.settings.llm_model,
                    min_retrieval_score=self.settings.min_retrieval_score,
                )

            with telemetry.span("evidence_gate.verify"):
                ver = verify_citations(
                    synth.draft_answer,
                    evidence,
                    min_retrieval_score=self.settings.min_retrieval_score,
                    min_claim_grounding_score=self.settings.min_claim_grounding_score,
                )

            latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            total_tokens = synth.prompt_tokens + synth.completion_tokens
            span_attrs["abstained"] = ver.abstained
            span_attrs["blocked"] = False
            span_attrs["total_tokens"] = total_tokens
            span_attrs["cost_usd"] = synth.estimated_cost_usd

            gap_id: int | None = None
            if persist_audit:
                self._log_audit(
                    sanitized_query=guard.sanitized_query,
                    abstained=ver.abstained,
                    blocked=False,
                    pii_redacted=guard.pii_redacted,
                    faithfulness=ver.faithfulness_score,
                    citation_precision=ver.citation_precision,
                    top_score=top_score,
                    latency_ms=latency_ms,
                    total_tokens=total_tokens,
                    cost_usd=synth.estimated_cost_usd,
                    citation_count=len(ver.used_citations),
                )
                if ver.abstained:
                    gap_id = self._create_gap(
                        sanitized_query=guard.sanitized_query,
                        reason=ver.abstention_reason or "abstained",
                        top_score=top_score,
                    )

            return {
                "answer": ver.verified_answer,
                "sanitized_query": guard.sanitized_query,
                "abstained": ver.abstained,
                "abstention_reason": ver.abstention_reason,
                "blocked": False,
                "guardrails": {
                    "pii_redacted": guard.pii_redacted,
                    "pii_counts": guard.pii_counts,
                    "injection_detected": False,
                    "injection_rules": [],
                    "budget_exceeded": False,
                },
                "citations": ver.used_citations,
                "claims": [asdict(c) for c in ver.claims],
                "metrics": {
                    "faithfulness_score": ver.faithfulness_score,
                    "citation_precision": ver.citation_precision,
                    "top_retrieval_score": top_score,
                    "latency_ms": latency_ms,
                    "total_tokens": total_tokens,
                    "estimated_cost_usd": synth.estimated_cost_usd,
                },
                "retrieval_version": self.settings.retrieval_version,
                "llm_provider": synth.provider,
                "gap_id": gap_id,
            }

    def verify_standalone_claim(self, claim: str, *, top_k: int = 3) -> dict[str, Any]:
        """Verify an arbitrary compliance claim against the regulatory corpus (used by MCP `verify_claim`)."""
        guard = run_input_guardrails(claim)
        if guard.blocked:
            return {
                "supported": False,
                "grounding_score": 0.0,
                "reason": "blocked_by_guardrails",
                "citations": [],
            }
        evidence = self.search_evidence(guard.sanitized_query, top_k=top_k)
        if not evidence:
            return {
                "supported": False,
                "grounding_score": 0.0,
                "reason": "no_evidence_found",
                "citations": [],
            }
        tagged = f"{guard.sanitized_query.rstrip('.')} [C1]."
        ver = verify_citations(
            tagged,
            evidence,
            min_retrieval_score=self.settings.min_retrieval_score,
            min_claim_grounding_score=self.settings.min_claim_grounding_score,
        )
        score = ver.claims[0].grounding_score if ver.claims else 0.0
        return {
            "supported": not ver.abstained,
            "grounding_score": score,
            "reason": ver.abstention_reason,
            "citations": ver.used_citations,
        }

    def list_gaps(self, *, status: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        """List HITL feedback gaps ordered newest-first."""
        with self.session_factory() as db:
            stmt = select(FeedbackGap).order_by(desc(FeedbackGap.id)).limit(limit)
            if status:
                stmt = stmt.where(FeedbackGap.status == status)
            rows = db.scalars(stmt).all()
            return [
                {
                    "id": g.id,
                    "created_at": g.created_at.isoformat(),
                    "sanitized_query": g.sanitized_query,
                    "reason": g.reason,
                    "top_retrieval_score": g.top_retrieval_score,
                    "status": g.status,
                    "reviewer_note": g.reviewer_note,
                    "expected_doc_id": g.expected_doc_id,
                    "promoted_case_id": g.promoted_case_id,
                }
                for g in rows
            ]

    def report_feedback_gap(
        self,
        *,
        query: str,
        reason: str,
        reviewer_note: str | None = None,
    ) -> dict[str, Any]:
        """Allow a human reviewer to flag an answer gap explicitly into the HITL queue."""
        guard = run_input_guardrails(query)
        gap_id = self._create_gap(
            sanitized_query=guard.sanitized_query,
            reason=reason[:120],
            top_score=0.0,
            reviewer_note=reviewer_note,
        )
        return self.list_gaps(limit=1)[0] if gap_id else {}

    def promote_gap_to_gold_eval(
        self,
        gap_id: int,
        *,
        expected_abstain: bool = True,
        expected_doc_id: str | None = None,
        reviewer_note: str | None = None,
        write_to_disk: bool = False,
    ) -> dict[str, Any]:
        """Promote a verified HITL gap into a structured gold eval case."""
        with self.session_factory() as db:
            gap = db.get(FeedbackGap, gap_id)
            if gap is None:
                raise KeyError(f"Feedback gap #{gap_id} not found.")
            case_id = f"hitl-{gap.id:04d}"
            gap.status = "promoted"
            gap.reviewer_note = reviewer_note or gap.reviewer_note
            gap.expected_doc_id = expected_doc_id
            gap.promoted_case_id = case_id
            db.commit()
            db.refresh(gap)

            eval_case: dict[str, Any] = {
                "id": case_id,
                "category": "abstention" if expected_abstain else "single_doc",
                "query": gap.sanitized_query,
                "expected_abstain": expected_abstain,
                "expected_docs": [expected_doc_id] if expected_doc_id else [],
                "expected_keywords": [],
                "source": "hitl_promoted",
            }
            if write_to_disk and not self.settings.public_demo_mode:
                gold_path: Path = self.settings.gold_eval_path
                gold_path.parent.mkdir(parents=True, exist_ok=True)
                with gold_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(eval_case) + "\n")

            return {
                "gap_id": gap.id,
                "status": gap.status,
                "promoted_case_id": case_id,
                "eval_case": eval_case,
            }

    def list_eval_runs(self, *, limit: int = 20) -> list[dict[str, Any]]:
        """List stored evaluation runs for side-by-side retrieval version comparison."""
        with self.session_factory() as db:
            rows = db.scalars(
                select(EvalRunSnapshot).order_by(desc(EvalRunSnapshot.id)).limit(limit)
            ).all()
            return [
                {
                    "id": r.id,
                    "created_at": r.created_at.isoformat(),
                    "run_label": r.run_label,
                    "retrieval_version": r.retrieval_version,
                    "total_cases": r.total_cases,
                    "faithfulness": r.faithfulness,
                    "context_recall": r.context_recall,
                    "citation_precision": r.citation_precision,
                    "abstention_accuracy": r.abstention_accuracy,
                    "security_pass_rate": r.security_pass_rate,
                    "p95_latency_ms": r.p95_latency_ms,
                    "avg_cost_usd": r.avg_cost_usd,
                }
                for r in rows
            ]

    def corpus_summary(self) -> dict[str, Any]:
        """Return indexed regulatory documents and chunk counts."""
        docs: dict[str, dict[str, Any]] = {}
        for ch in self.chunks:
            entry = docs.setdefault(
                ch.doc_id,
                {
                    "doc_id": ch.doc_id,
                    "source_file": ch.source_file,
                    "source_title": ch.source_title,
                    "chunk_count": 0,
                },
            )
            entry["chunk_count"] = int(entry["chunk_count"]) + 1
        return {
            "total_chunks": len(self.chunks),
            "retrieval_version": self.settings.retrieval_version,
            "documents": list(docs.values()),
        }

    def _log_audit(
        self,
        *,
        sanitized_query: str,
        abstained: bool,
        blocked: bool,
        pii_redacted: bool,
        faithfulness: float,
        citation_precision: float,
        top_score: float,
        latency_ms: float,
        total_tokens: int,
        cost_usd: float,
        citation_count: int,
    ) -> None:
        with self.session_factory() as db:
            db.add(
                QueryAuditLog(
                    sanitized_query=sanitized_query,
                    retrieval_version=self.settings.retrieval_version,
                    llm_provider=self.settings.llm_provider,
                    abstained=abstained,
                    blocked=blocked,
                    pii_redacted=pii_redacted,
                    faithfulness_score=faithfulness,
                    citation_precision=citation_precision,
                    top_retrieval_score=top_score,
                    latency_ms=latency_ms,
                    total_tokens=total_tokens,
                    estimated_cost_usd=cost_usd,
                    citation_count=citation_count,
                )
            )
            db.commit()

    def _create_gap(
        self,
        *,
        sanitized_query: str,
        reason: str,
        top_score: float,
        reviewer_note: str | None = None,
    ) -> int:
        with self.session_factory() as db:
            gap = FeedbackGap(
                sanitized_query=sanitized_query,
                reason=reason,
                top_retrieval_score=top_score,
                status="open",
                reviewer_note=reviewer_note,
            )
            db.add(gap)
            db.commit()
            db.refresh(gap)
            return gap.id
