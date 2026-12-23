# ADR-0002: Deterministic Citation Verifier and Zero-Unsupported-Claims Abstention

- **Status:** Accepted
- **Date:** 2026-12-23

## Context
In regulated HealthTech and MedTech compliance, a single hallucinated clause or fabricated filing timeline can trigger FDA 510(k) refusal-to-accept or EU MDR Notified Body non-conformity findings. Relying solely on an LLM judge is stochastic and incurs per-query inference cost.

## Decision
Enforce a deterministic post-synthesis verification gate (`verifier/citation_verifier.py`) that parses every sentence, validates every inline `[Ck]` tag against retrieved chunks, computes lexical/clause grounding overlap, strips unsupported claims, and automatically abstains when relevance or grounding falls below configured thresholds — automatically logging an open HITL gap.

## Consequences
- **Positive:** Guarantees `1.0000` citation precision and `>= 0.92` faithfulness in CI at `$0` verification cost, directly addressing NIST AI 600-1 confabulation controls.
- **Trade-offs:** Overly strict lexical overlap thresholds may abstain on heavily paraphrased generative responses; thresholds are configurable via `EVIDENCE_GATE_MIN_CLAIM_GROUNDING_SCORE`.
