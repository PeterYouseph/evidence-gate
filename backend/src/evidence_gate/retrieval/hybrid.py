"""Hybrid Retrieval Engine: Dense Cosine + Sparse BM25 + Reciprocal Rank Fusion + Reranker."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from evidence_gate.ingestion.chunker import DocumentChunkData
from evidence_gate.retrieval.embeddings import embed_text, tokenize


@dataclass(frozen=True)
class RetrievedEvidence:
    """Single ranked evidence chunk with transparent dense, sparse, RRF, and rerank scores."""

    rank: int
    citation_tag: str
    chunk: DocumentChunkData
    dense_score: float
    bm25_score: float
    rrf_score: float
    rerank_score: float


class HybridRetriever:
    """In-memory / pgvector-compatible hybrid retriever with RRF fusion and feature reranking."""

    def __init__(
        self,
        chunks: list[DocumentChunkData],
        *,
        embedding_dim: int = 384,
        rrf_k: int = 60,
        bm25_k1: float = 1.5,
        bm25_b: float = 0.75,
    ) -> None:
        self.chunks = list(chunks)
        self.embedding_dim = embedding_dim
        self.rrf_k = rrf_k
        self.bm25_k1 = bm25_k1
        self.bm25_b = bm25_b

        self._doc_tokens: list[list[str]] = [
            tokenize(f"{c.source_title} {c.section_heading} {c.text}") for c in self.chunks
        ]
        self._heading_tokens: list[set[str]] = [
            set(tokenize(f"{c.source_title} {c.section_heading}")) for c in self.chunks
        ]
        self._doc_tf: list[Counter[str]] = [Counter(toks) for toks in self._doc_tokens]
        self._doc_lengths: list[int] = [len(toks) for toks in self._doc_tokens]
        self._avg_dl: float = (
            sum(self._doc_lengths) / len(self._doc_lengths) if self._doc_lengths else 1.0
        )

        # Compute BM25 IDF across corpus.
        df: Counter[str] = Counter()
        for tf in self._doc_tf:
            for term in tf:
                df[term] += 1
        n_docs = max(len(self.chunks), 1)
        self._idf: dict[str, float] = {
            term: math.log(1.0 + (n_docs - freq + 0.5) / (freq + 0.5)) for term, freq in df.items()
        }

        # Precompute dense embedding matrix [N, D] for vectorized cosine scoring.
        if self.chunks:
            self._matrix: NDArray[np.float32] = np.vstack(
                [
                    embed_text(
                        f"{c.source_title} {c.section_heading} {c.text}",
                        dim=self.embedding_dim,
                    )
                    for c in self.chunks
                ]
            )
        else:
            self._matrix = np.zeros((0, self.embedding_dim), dtype=np.float32)

    def _score_bm25(self, query_tokens: list[str]) -> list[float]:
        scores: list[float] = []
        for idx, tf in enumerate(self._doc_tf):
            dl = self._doc_lengths[idx]
            score = 0.0
            for term in query_tokens:
                freq = tf.get(term, 0)
                if freq == 0:
                    continue
                idf = self._idf.get(term, 0.0)
                denom = freq + self.bm25_k1 * (1.0 - self.bm25_b + self.bm25_b * dl / self._avg_dl)
                score += idf * (freq * (self.bm25_k1 + 1.0)) / max(denom, 1e-9)
            scores.append(score)
        return scores

    def _rerank_score(
        self,
        query_tokens: list[str],
        chunk_idx: int,
        dense_score: float,
        bm25_score: float,
        max_bm25: float,
    ) -> float:
        """Calibrated cross-feature reranker in [0, 1] combining semantic, lexical & heading alignment."""
        if not query_tokens:
            return 0.0
        q_set = set(query_tokens)
        doc_terms = set(self._doc_tf[chunk_idx].keys())
        heading_terms = self._heading_tokens[chunk_idx]

        # Stem-aware lexical coverage for query terms present in the chunk.
        doc_stems = {t[:5] for t in doc_terms if len(t) >= 5}
        matched = sum(
            1 for qt in q_set if qt in doc_terms or (len(qt) >= 5 and qt[:5] in doc_stems)
        )
        coverage = matched / len(q_set)

        heading_overlap = len(q_set & heading_terms) / max(len(q_set), 1)
        # Use strictly absolute BM25 strength (never normalize against max_bm25, which inflates OOD queries).
        _ = max_bm25
        bm25_strength = min(1.0, bm25_score / 7.5)
        dense_clamped = max(0.0, min(1.0, dense_score))

        # Calibrated combination: requires genuine lexical/domain alignment to score high.
        raw = (
            0.34 * dense_clamped
            + 0.30 * bm25_strength
            + 0.26 * coverage
            + 0.10 * min(1.0, heading_overlap * 2.0)
        )
        # Gate down pure hash collisions or coincidental 1-word matches on out-of-domain queries.
        if matched == 0:
            raw *= 0.20
        elif matched == 1 and len(q_set) >= 3:
            raw *= 0.45
        elif coverage < 0.22 and heading_overlap == 0.0:
            raw *= 0.60
        return round(max(0.0, min(1.0, raw)), 4)

    def retrieve(
        self,
        query: str,
        *,
        top_k: int = 5,
        doc_filter: str | None = None,
    ) -> list[RetrievedEvidence]:
        """Execute hybrid Dense + BM25 retrieval fused via RRF and refined by cross-feature reranking."""
        if not self.chunks or not query.strip():
            return []

        q_tokens = tokenize(query, remove_stopwords=True)
        q_vec = embed_text(query, dim=self.embedding_dim)
        dense_scores_arr = self._matrix @ q_vec
        dense_scores = [float(s) for s in dense_scores_arr]
        bm25_scores = self._score_bm25(q_tokens)

        candidate_indices = [
            i for i, c in enumerate(self.chunks) if doc_filter is None or c.doc_id == doc_filter
        ]
        if not candidate_indices:
            return []

        dense_order = sorted(candidate_indices, key=lambda i: dense_scores[i], reverse=True)
        bm25_order = sorted(candidate_indices, key=lambda i: bm25_scores[i], reverse=True)

        dense_rank = {idx: r + 1 for r, idx in enumerate(dense_order)}
        bm25_rank = {idx: r + 1 for r, idx in enumerate(bm25_order)}
        max_bm25 = max((bm25_scores[i] for i in candidate_indices), default=0.0)

        scored: list[tuple[int, float, float, float, float]] = []
        for idx in candidate_indices:
            rrf = (1.0 / (self.rrf_k + dense_rank[idx])) + (1.0 / (self.rrf_k + bm25_rank[idx]))
            rerank = self._rerank_score(
                q_tokens, idx, dense_scores[idx], bm25_scores[idx], max_bm25
            )
            scored.append((idx, dense_scores[idx], bm25_scores[idx], rrf, rerank))

        # Sort primarily by calibrated rerank score, breaking ties with RRF fusion score.
        scored.sort(key=lambda item: (item[4], item[3]), reverse=True)
        top = scored[: max(1, top_k)]

        return [
            RetrievedEvidence(
                rank=pos + 1,
                citation_tag=f"C{pos + 1}",
                chunk=self.chunks[idx],
                dense_score=round(d_score, 4),
                bm25_score=round(b_score, 4),
                rrf_score=round(rrf_score, 5),
                rerank_score=rerank_score,
            )
            for pos, (idx, d_score, b_score, rrf_score, rerank_score) in enumerate(top)
        ]
