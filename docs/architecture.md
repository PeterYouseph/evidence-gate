# EvidenceGate Architecture (C4 Context & Container Views)

## C4 Level 1 — System Context

```mermaid
flowchart LR
    SME["Regulatory / Clinical SME"] --> EG["EvidenceGate Compliance Copilot"]
    Agent["External AI Agents (MCP / IDE / LangGraph)"] --> EG
    EG --> Corpus["Clean-Room Regulatory Corpus (FDA 510k / EU MDR & AI Act / NIST AI RMF)"]
    EG --> OTel["OpenTelemetry / Arize Phoenix Observability"]
```

## C4 Level 2 — Container Architecture

```mermaid
flowchart TB
    subgraph FE["Frontend (React + TypeScript + TanStack Query + Zod)"]
        Console["Evidence Query Console (Inline Citations + Abstention Banner)"]
        Triage["HITL Gap Triage (Promote Gap -> Gold Eval)"]
        Comp["Eval Run & Retrieval Comparator"]
    end

    subgraph BE["Backend API & MCP Server (FastAPI + Python 3.12)"]
        Guard["Guardrails Layer (PII Redactor + Injection Detector + Token Cap)"]
        Ret["Hybrid Retrieval Engine (Dense Cosine + BM25 + RRF + Reranker)"]
        Synth["Pluggable LLM Synthesizer (demo / ollama / gemini / anthropic / openai / bedrock)"]
        Ver["Deterministic Citation Verifier (Zero Unsupported Claims -> Auto-Abstain)"]
        MCP["MCP JSON-RPC 2.0 Stdio Server (search_evidence / verify_claim / list_gaps)"]
    end

    subgraph Data["Persistence & Telemetry"]
        DB["PostgreSQL + pgvector / SQLite (Alembic Migrations: Audit Logs, Gaps, Eval Runs)"]
        Obs["OpenTelemetry Span Recorder & Arize Phoenix"]
    end

    FE --> Guard --> Ret --> Synth --> Ver
    MCP --> Ret
    MCP --> Ver
    Ver --> DB
    BE --> Obs
```
