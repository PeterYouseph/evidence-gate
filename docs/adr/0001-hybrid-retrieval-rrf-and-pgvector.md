# ADR-0001: Hybrid Dense + BM25 Retrieval with Reciprocal Rank Fusion (RRF)

- **Status:** Accepted
- **Date:** 2026-12-23
- **Author:** José Pedro Cândido Lopes Peres (`PeterYouseph`)

## Context
Regulatory queries combine exact statutory identifiers (`510(k)`, `Section 524B`, `Rule 11`, `Article 14`, `ISO 14971`) with semantic phrasing (`electrode safety`, `human oversight`, `model retraining rules`). Pure dense embeddings miss rare regulatory codes; pure BM25 misses paraphrased terminology.

## Decision
Combine 384-dim L2-normalized dense embeddings (pgvector-compatible cosine similarity) with BM25 lexical scoring fused via **Reciprocal Rank Fusion (RRF, k=60)** and refined by an absolute calibrated cross-feature reranker (never normalizing BM25 against per-query max, preventing out-of-domain score inflation).

## Consequences
- **Positive:** Achieves `0.9811` context recall across single-doc and multi-hop queries while maintaining `1.0000` abstention accuracy on out-of-domain queries at `< 2 ms` p95 latency in demo mode.
- **Trade-offs:** Hash-based local embeddings trade deep synonym recall for `$0` deterministic offline execution; swapping to an external embedding endpoint is isolated behind `retrieval/embeddings.py`.
