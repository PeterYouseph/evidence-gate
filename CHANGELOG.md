# Changelog

All notable changes to `EvidenceGate` are documented in this file.
This project follows [Semantic Versioning](https://semver.org/) and [Conventional Commits](https://www.conventionalcommits.org/).

## [1.0.0] - 2026-12-23

### Added
- **Clean-Room Regulatory Corpus (`data/corpus/`):** Structured Markdown references for FDA 510(k)/SaMD/PCCP/GMLP/Section 524B, EU MDR (2017/745) & EU AI Act (2024/1689), and NIST AI RMF 1.0 & AI 600-1.
- **Hybrid Retrieval Engine (`retrieval/`):** 384-dim dense cosine similarity + BM25 + Reciprocal Rank Fusion (RRF) + calibrated cross-feature reranker with exact character-offset citations.
- **Guardrails & Deterministic Citation Verifier (`guardrails/`, `verifier/`):** Pre-retrieval PII/PHI redaction, prompt-injection detection, token budget cap, and zero-unsupported-claims abstention with automatic HITL gap logging.
- **FastAPI Backend, SQLAlchemy/Alembic & MCP Server (`api/`, `db/`, `mcp_server/`):** REST API, OpenTelemetry span tracking, HITL gap-to-gold-eval promotion, and MCP JSON-RPC 2.0 server (`search_evidence`, `verify_claim`, `list_gaps`).
- **React + TypeScript Frontend (`frontend/`):** Evidence Query Console, HITL Gap Triage, and Eval Run & Retrieval Version Comparator with Zod runtime validation and Vitest tests.
- **64-Case CI Eval Gate & Terraform AWS Blueprint (`evals/`, `infra/`, `.github/workflows/ci.yml`):** Automated regression gate (`Faithfulness >= 0.92`, `Abstention >= 0.95`), Bandit SAST, `mypy --strict`, `>= 85%` coverage, and validated AWS ECS/RDS/S3 Terraform blueprint.
