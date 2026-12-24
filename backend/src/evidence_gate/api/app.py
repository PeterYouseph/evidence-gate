"""FastAPI REST API for EvidenceGate Compliance Copilot."""

from __future__ import annotations

from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from evidence_gate import __version__
from evidence_gate.config import Settings
from evidence_gate.mcp_server.server import MCP_TOOLS
from evidence_gate.security import SecurityHeadersMiddleware, TokenBucketRateLimiter, client_ip
from evidence_gate.service import EvidenceGateService
from evidence_gate.telemetry.otel import telemetry


class EvidenceQueryRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=2500)
    top_k: int = Field(default=5, ge=1, le=10)
    doc_filter: str | None = Field(default=None)


class ClaimVerifyRequest(BaseModel):
    claim: str = Field(..., min_length=5, max_length=1500)
    top_k: int = Field(default=3, ge=1, le=10)


class GapReportRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=2000)
    reason: str = Field(default="sme_reported_gap", min_length=2, max_length=120)
    reviewer_note: str | None = Field(default=None, max_length=1000)


class GapPromoteRequest(BaseModel):
    expected_abstain: bool = True
    expected_doc_id: str | None = Field(default=None, max_length=128)
    reviewer_note: str | None = Field(default=None, max_length=1000)


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or Settings()
    service = EvidenceGateService(settings=cfg)
    limiter = TokenBucketRateLimiter(cfg.rate_limit_per_min if cfg.public_demo_mode else 0)

    app = FastAPI(
        title="EvidenceGate — Medical Device & AI Regulatory Compliance Copilot",
        version=__version__,
        description=(
            "Hybrid pgvector/BM25 RAG with deterministic citation verification, zero-unsupported-claims "
            "abstention, PII/injection guardrails, MCP server, and HITL gap triage."
        ),
    )

    app.add_middleware(SecurityHeadersMiddleware)
    if cfg.cors_origin_list or cfg.cors_origin_regex:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cfg.cors_origin_list,
            allow_origin_regex=cfg.cors_origin_regex,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
        )

    def check_rate_limit(request: Request) -> None:
        if limiter.rpm <= 0:
            return
        ok, retry = limiter.allow(client_ip(request))
        if not ok:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded. Please retry shortly.",
                headers={"Retry-After": str(retry)},
            )

    @app.get("/", tags=["Health"])
    def root() -> dict[str, Any]:
        return {
            "service": "evidence-gate",
            "version": __version__,
            "status": "ok",
            "public_demo_mode": cfg.public_demo_mode,
            "ui_url": "https://evidence-gate-psi.vercel.app/",
            "docs": "/docs",
            "redoc": "/redoc",
            "health": "/health/ready",
        }

    @app.get("/health/live", tags=["Health"])
    def health_live() -> dict[str, Any]:
        return {"status": "alive", "service": "evidence-gate", "version": __version__}

    @app.get("/health/ready", tags=["Health"])
    def health_ready() -> dict[str, Any]:
        return {
            "status": "ready",
            "service": "evidence-gate",
            "version": __version__,
            "indexed_chunks": len(service.chunks),
            "retrieval_version": cfg.retrieval_version,
            "llm_provider": cfg.llm_provider,
            "public_demo_mode": cfg.public_demo_mode,
        }

    @app.get("/v1/corpus", tags=["Corpus"])
    def get_corpus() -> dict[str, Any]:
        return service.corpus_summary()

    @app.get("/v1/mcp/tools", tags=["MCP"])
    def list_mcp_tools() -> dict[str, Any]:
        return {"tools": MCP_TOOLS}

    @app.post("/v1/query", tags=["Compliance Copilot"], dependencies=[Depends(check_rate_limit)])
    def query_evidence(payload: EvidenceQueryRequest) -> dict[str, Any]:
        return service.answer_query(
            payload.query,
            top_k=payload.top_k,
            doc_filter=payload.doc_filter,
        )

    @app.post(
        "/v1/verify-claim", tags=["Compliance Copilot"], dependencies=[Depends(check_rate_limit)]
    )
    def verify_claim(payload: ClaimVerifyRequest) -> dict[str, Any]:
        return service.verify_standalone_claim(payload.claim, top_k=payload.top_k)

    @app.get("/v1/gaps", tags=["HITL Feedback"])
    def list_gaps(
        status: str | None = Query(default=None, pattern="^(open|promoted)$"),
        limit: int = Query(default=50, ge=1, le=200),
    ) -> dict[str, Any]:
        gaps = service.list_gaps(status=status, limit=limit)
        return {"count": len(gaps), "gaps": gaps}

    @app.post("/v1/gaps", tags=["HITL Feedback"], dependencies=[Depends(check_rate_limit)])
    def create_gap(payload: GapReportRequest) -> dict[str, Any]:
        return service.report_feedback_gap(
            query=payload.query,
            reason=payload.reason,
            reviewer_note=payload.reviewer_note,
        )

    @app.post(
        "/v1/gaps/{gap_id}/promote",
        tags=["HITL Feedback"],
        dependencies=[Depends(check_rate_limit)],
    )
    def promote_gap(gap_id: int, payload: GapPromoteRequest) -> dict[str, Any]:
        try:
            return service.promote_gap_to_gold_eval(
                gap_id,
                expected_abstain=payload.expected_abstain,
                expected_doc_id=payload.expected_doc_id,
                reviewer_note=payload.reviewer_note,
                write_to_disk=False,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/v1/evals/runs", tags=["Evaluations"])
    def get_eval_runs(limit: int = Query(default=20, ge=1, le=100)) -> dict[str, Any]:
        runs = service.list_eval_runs(limit=limit)
        return {"count": len(runs), "runs": runs}

    @app.get("/v1/telemetry/summary", tags=["Observability"])
    def get_telemetry_summary() -> dict[str, Any]:
        return telemetry.summary()

    return app


app = create_app()
