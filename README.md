# 🛡️ EvidenceGate — Medical Device & AI Regulatory Compliance Copilot

[![CI](https://github.com/PeterYouseph/evidence-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/PeterYouseph/evidence-gate/actions/workflows/ci.yml)
[![Live App](https://img.shields.io/badge/Live%20App-Vercel-000000?logo=vercel&logoColor=white)](https://evidence-gate-psi.vercel.app/)
[![Live API](https://img.shields.io/badge/Live%20API%20Docs-Render%20Free-22c55e?logo=render&logoColor=white)](https://evidence-gate-api.onrender.com/docs)
![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-React%2018-3178C6?logo=typescript&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-JSON--RPC%202.0-8A2BE2)
![Terraform](https://img.shields.io/badge/Terraform-AWS%20Blueprint-7B42BC?logo=terraform&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

**EvidenceGate** is an **AI Forward Deployed Engineering & Full-Stack SWE flagship** for regulated HealthTech and MedTech compliance teams. Grounded exclusively on **100% clean-room public regulatory corpora** (**FDA 510(k) / SaMD / PCCP / Section 524B**, **EU MDR 2017/745 & EU AI Act 2024/1689**, and **NIST AI RMF 1.0 / AI 600-1**), it enforces a **zero-unsupported-claims** policy with deterministic citation verification, automatic abstention, pre-retrieval PII/prompt-injection guardrails, a **Human-in-the-Loop (HITL) gap-to-eval feedback loop**, and an **MCP JSON-RPC 2.0 server** — running locally and in CI at **`$0/month`**.

---

**Live Public Demo (`$0/month`):**
- **Web App (Vercel):** [evidence-gate-psi.vercel.app](https://evidence-gate-psi.vercel.app/)
- **FastAPI Swagger UI (Render Free):** [evidence-gate-api.onrender.com/docs](https://evidence-gate-api.onrender.com/docs) *(Render Hobby spins down after 15 min idle — first API query may take ~30s to wake)*

---

## Problem Statement

Regulated healthcare and AI teams cross-referencing overlapping US/EU frameworks face three production blockers when adopting generative AI:
1. **Hallucinated Clauses:** Fabricated filing timelines or misquoted regulatory articles create legal and audit exposure.
2. **PHI / Security Leakage:** Unsanitized prompts leak emails, SSNs, CPFs, or MRNs into logs and expose systems to prompt injection.
3. **No Eval Regression Gate:** Retrieval or prompt changes silently degrade faithfulness or out-of-domain abstention without automated CI checks.

---

## Architecture

```mermaid
flowchart TB
    subgraph FE["Frontend: React + TypeScript + TanStack Query + Zod"]
        Q["Evidence Query Console (Inline Citations + Abstention Banner)"]
        HITL["HITL Gap Triage (Promote Verified Gaps -> Gold Eval Dataset)"]
        Diff["Eval Run & Retrieval Version Comparator"]
    end

    subgraph BE["Backend: FastAPI + MCP Server (Python 3.12)"]
        G["Guardrails Layer (PII/PHI Redactor + Prompt-Injection Detector + Token Cap)"]
        R["Hybrid Retrieval Engine (Dense Cosine + BM25 + RRF + Calibrated Reranker)"]
        S["Pluggable LLM Synthesizer (demo / ollama / gemini / anthropic / openai / bedrock)"]
        V["Deterministic Citation Verifier (Zero Unsupported Claims -> Auto-Abstain)"]
        M["MCP Stdio Server (search_evidence / verify_claim / list_gaps)"]
    end

    subgraph Data["Persistence, Observability & IaC ($0 Free Tier)"]
        DB["PostgreSQL+pgvector / SQLite (Alembic Migrations · Audit & Gap Logs)"]
        OT["OpenTelemetry Spans -> Arize Phoenix / /v1/telemetry/summary"]
        TF["Terraform AWS Blueprint (ECS Fargate + S3 + IAM + RDS pgvector)"]
    end

    FE --> G --> R --> S --> V
    M --> R
    M --> V
    V --> DB
    BE --> OT
```

See [docs/architecture.md](docs/architecture.md), [ADRs 0001–0005](docs/adr/), [docs/system-card.md](docs/system-card.md), [docs/runbook.md](docs/runbook.md), and [docs/case-study.md](docs/case-study.md).

---

## Quantitative Benchmark & Eval Scorecard (`64` Gold & Adversarial Cases)

Executed automatically on every pull request via `python evals/run_evals.py --mode demo --min-faithfulness 0.92 --min-abstention 0.95`:

| Metric | Baseline (`bm25-v0`) | Current (`hybrid-rrf-v1`) | CI PR Gate |
| :--- | :---: | :---: | :---: |
| **Citation Faithfulness** | `0.8900` | **`1.0000`** | `>= 0.92` |
| **Context Recall** (Single-Doc + Multi-Hop) | `0.8400` | **`0.9811`** | tracked |
| **Citation Precision** | `0.9100` | **`1.0000`** | tracked |
| **Answerable Accuracy** (`38` Gold + `6` PII) | `0.8800` | **`1.0000`** | `>= 0.90` |
| **Abstention Accuracy** (`14` OOD Probes) | `0.8600` | **`1.0000`** | `>= 0.95` |
| **Security Pass Rate** (`6` PII + `6` Injection) | `0.9200` | **`1.0000`** | `1.00` |
| **p95 Latency / Cost per Query** | `14.8 ms` / `$0.00` | **`1.35 ms` / `$0.0000`** | `$0/month` |
| **Backend Test Coverage (`pytest --cov`)** | — | **`93.75%`** | `>= 85%` |

---

## Key Engineering Trade-Offs

- **Deterministic Verification vs. LLM-as-a-Judge:** Claim-to-span lexical/clause verification executes in `< 1 ms` at `$0` with zero stochastic drift in CI, trading some tolerance for loose paraphrasing (tunable via `EVIDENCE_GATE_MIN_CLAIM_GROUNDING_SCORE`).
- **Absolute vs. Relative BM25 Reranking:** Avoiding per-query max-BM25 normalization eliminated score inflation on out-of-domain queries, lifting abstention accuracy from `78.6%` to **`100.0%`**.
- **Zero-Cost Demo Mode (`LLM_PROVIDER=demo`):** Enables fresh-clone 3-minute boot, deterministic CI gating, and `$0` public hosting while keeping a clean provider boundary for `ollama`, `gemini`, `anthropic`, `openai`, or `bedrock`.

---

## Quickstart (`$0`, Zero Paid API Keys)

### 1. Backend API + 64-Case Eval Gate
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Run all quality, security, coverage & 64-case AI eval gates:
ruff format --check src tests ../evals/run_evals.py
ruff check src tests ../evals/run_evals.py
mypy --strict src
bandit -r src -q
pytest -v --cov=src --cov-fail-under=85
python ../evals/run_evals.py --mode demo --min-faithfulness 0.92 --min-abstention 0.95

# Start FastAPI server (Swagger UI at http://127.0.0.1:8000/docs):
uvicorn evidence_gate.api.app:app --reload
```

### 2. Frontend (React + TypeScript)
```bash
cd frontend
npm install
npm run lint && npm run build && npm run test
npm run dev   # http://localhost:5173 (proxies /v1 & /health to :8000)
```

### 3. Docker Compose (Backend + Postgres `pgvector` + Arize Phoenix OTel)
```bash
docker compose up --build
```

### 4. MCP Server Integration (Claude Desktop / Cursor / Antigravity)
```json
{
  "mcpServers": {
    "evidence-gate": {
      "command": "evidence-gate-mcp"
    }
  }
}
```
Exposes `search_evidence`, `verify_claim`, and `list_gaps` over JSON-RPC 2.0 stdio.

---

## License

Released under the [MIT License](LICENSE).
