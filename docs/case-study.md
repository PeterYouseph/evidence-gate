# FDE Customer Engagement Case Study: Deploying EvidenceGate in a MedTech Regulatory Team

## Problem Statement
A mid-stage HealthTech AI company preparing a simultaneous **FDA 510(k) + PCCP** submission in the US and **EU MDR Rule 11 / EU AI Act High-Risk** technical file in Europe faced three bottlenecks:
1. Regulatory affairs and ML engineers spent **6–10 hours per week** cross-referencing overlapping statutory clauses (e.g., FDA Section 524B SBOM vs. EU AI Act Article 15 cybersecurity, FDA GMLP vs. EU AI Act Article 10 dataset governance).
2. Generic chat LLMs **hallucinated clause numbers and reporting timelines** (e.g., confusing EU MDR 15-day vigilance deadlines), creating severe compliance risk.
3. Engineers accidentally pasted patient MRNs or emails into external chat windows, violating HIPAA/GDPR hygiene.

## Forward Deployed Engineering Approach (4-Week Production Blueprint)
- **Week 1 (Corpus & Hybrid Retrieval):** Ingested versioned public regulatory guidances with exact character-offset citations and built a hybrid Dense + BM25 + RRF retriever (lifting context recall from `84%` BM25-only to `98.1%`).
- **Week 2 (Zero-Unsupported-Claims Verifier & Guardrails):** Added pre-retrieval PII/PHI redaction, prompt-injection blocking, and a deterministic citation verifier that auto-abstains when evidence falls short (driving abstention accuracy from `86%` to `100%`).
- **Week 3 (HITL & Eval-Driven CI):** Wired every abstention into an SME Gap Triage UI with 1-click promotion into a 64-case CI regression gate blocking PRs below `0.92` faithfulness or `0.95` abstention accuracy.
- **Week 4 (MCP & Enterprise Packaging):** Exposed `search_evidence`, `verify_claim`, and `list_gaps` via MCP so developers verify claims directly inside their IDE, backed by Terraform AWS IaC and OpenTelemetry telemetry.

## Key Engineering Trade-Offs
- **Deterministic Verifier vs. LLM-as-a-Judge:** Deterministic lexical/clause grounding runs in `< 1 ms` at `$0` and guarantees zero false citations in CI, trading some tolerance for loose paraphrasing.
- **Absolute vs. Relative Rerank Normalization:** Removing per-query max-BM25 normalization eliminated false positives on out-of-domain queries (`78.6%` → `100.0%` abstention accuracy).
- **`$0` Demo Mode vs. Hosted LLM:** Extractive grounded synthesis in `demo` mode ensures zero API-key leakage and zero cost for public testing while keeping the provider boundary clean for Bedrock/Anthropic/Gemini in enterprise VPCs.
