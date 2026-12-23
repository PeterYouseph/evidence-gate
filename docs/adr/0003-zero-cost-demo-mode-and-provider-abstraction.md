# ADR-0003: Zero-Cost Deterministic Demo Mode and Pluggable LLM Provider Abstraction

- **Status:** Accepted
- **Date:** 2026-12-23

## Context
Public portfolio deployments and CI regression gates must run reliably at `$0/month` without exposing paid API keys, hitting free-tier rate limits, or failing non-deterministically.

## Decision
Provide a first-class `EVIDENCE_GATE_LLM_PROVIDER=demo` mode that performs deterministic multi-document extractive synthesis with inline `[Ck]` citations at `$0.0000` cost alongside a typed provider setting supporting `ollama`, `gemini`, `anthropic`, `openai`, and `bedrock`.

## Consequences
- **Positive:** Fresh-clone boot, public Render demos, and 64-case GitHub Actions eval gates work out of the box with zero secrets and zero monthly spend.
- **Trade-offs:** Demo mode outputs extractive regulatory sentences rather than conversational prose; enterprises can switch to Bedrock/Anthropic/Gemini via environment variables without changing verification or guardrail code.
