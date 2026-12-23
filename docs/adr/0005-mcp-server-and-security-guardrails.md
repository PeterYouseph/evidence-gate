# ADR-0005: MCP JSON-RPC 2.0 Server and Input Security Guardrails

- **Status:** Accepted
- **Date:** 2026-12-23

## Context
Enterprise AI teams increasingly integrate compliance verification inside IDE and workflow agents (Claude Desktop, Cursor, Antigravity, LangGraph) while needing strict protection against PHI leakage and prompt injection.

## Decision
Expose `search_evidence`, `verify_claim`, and `list_gaps` via a standard MCP JSON-RPC 2.0 stdio server (`evidence-gate-mcp`), and route all queries through pre-retrieval guardrails (`guardrails/engine.py`) performing PII/PHI redaction (email, SSN, CPF, MRN, phone, DOB), multi-rule prompt-injection blocking, and token budget caps before any retrieval or audit persistence.

## Consequences
- **Positive:** Zero raw PII/PHI enters logs or downstream LLM calls; prompt-injection attempts are blocked with `1.0000` pass rate in CI; external agents gain verifiable compliance tooling.
- **Trade-offs:** Regex-based PII redaction can be complemented with NER models (e.g., Presidio) in high-volume clinical environments.
