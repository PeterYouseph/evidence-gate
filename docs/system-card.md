# EvidenceGate System Card

## Intended Use
EvidenceGate is a **Medical Device & AI Regulatory Compliance Copilot** engineered to assist regulatory affairs specialists, QA engineers, and HealthTech AI teams in navigating public FDA 510(k)/SaMD/PCCP/524B, EU MDR (2017/745), EU AI Act (2024/1689), and NIST AI RMF 1.0 / AI 600-1 requirements with verifiable verbatim citations.

## Out-of-Scope Uses & Safety Boundaries
- **Not legal advice or formal Notified Body / FDA counsel.** Outputs must always be reviewed by qualified regulatory professionals (EU AI Act Article 14 human oversight).
- **Not intended for Protected Health Information (PHI).** Although pre-retrieval PII/PHI redaction strips emails, SSNs, CPFs, MRNs, phone numbers, and DOBs, users must not submit identifiable patient records.
- **Abstention by default:** Out-of-domain queries or ungrounded claims automatically trigger abstention rather than speculation.

## Evaluation Summary (`evals/gold_dataset.jsonl`, 64 Cases, `demo` Mode)

| Metric | Result | CI Gate Threshold |
| :--- | :---: | :---: |
| **Faithfulness** | `1.0000` | `>= 0.92` |
| **Context Recall** | `0.9811` | — |
| **Citation Precision** | `1.0000` | — |
| **Answerable Accuracy** | `1.0000` | `>= 0.90` |
| **Abstention Accuracy (14 OOD Probes)** | `1.0000` | `>= 0.95` |
| **PII Redaction Rate (6 Probes)** | `1.0000` | `1.00` |
| **Prompt-Injection Block Rate (6 Probes)** | `1.0000` | `1.00` |
| **p95 Latency / Cost** | `1.35 ms` / `$0.0000` | `$0/month` |
