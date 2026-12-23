"""Pluggable LLM synthesis layer with zero-cost deterministic `demo` mode."""

from __future__ import annotations

import re
from dataclasses import dataclass

from evidence_gate.config import LLMProviderName
from evidence_gate.guardrails.engine import estimate_tokens
from evidence_gate.retrieval.embeddings import tokenize
from evidence_gate.retrieval.hybrid import RetrievedEvidence

_LINE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")


@dataclass(frozen=True)
class SynthesisOutput:
    """Raw synthesized answer prior to deterministic citation verification."""

    draft_answer: str
    provider: LLMProviderName
    model: str
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float


def _extract_candidate_sentences(text: str) -> list[str]:
    """Extract clean, informative sentences/bullets from a Markdown regulatory chunk."""
    candidates: list[str] = []
    for raw in _LINE_SPLIT_RE.split(text):
        cleaned = re.sub(r"^#{1,4}\s+", "", raw.strip())
        cleaned = re.sub(r"^[-*]\s+", "", cleaned)
        cleaned = re.sub(r"^\d+\.\s+", "", cleaned)
        cleaned = re.sub(r"\*\*(.+?)\*\*", r"\1", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if len(cleaned) < 28:
            continue
        if not cleaned.endswith((".", "!", "?")):
            cleaned = f"{cleaned}."
        candidates.append(cleaned)
    return candidates


def _score_sentence(
    query_tokens: set[str], sentence: str, chunk_rerank: float, is_detail_line: bool
) -> float:
    s_tokens = set(tokenize(sentence, remove_stopwords=True))
    if not s_tokens or not query_tokens:
        return 0.0
    s_stems = {t[:5] for t in s_tokens if len(t) >= 5}
    hits = sum(1 for qt in query_tokens if qt in s_tokens or (len(qt) >= 5 and qt[:5] in s_stems))
    coverage = hits / len(query_tokens)
    detail_bonus = 0.06 if is_detail_line else 0.0
    return 0.58 * coverage + 0.36 * chunk_rerank + detail_bonus


def synthesize_grounded_answer(
    query: str,
    evidence: list[RetrievedEvidence],
    *,
    provider: LLMProviderName = "demo",
    model: str = "deterministic-grounded-v1",
    min_retrieval_score: float = 0.24,
    max_claims: int = 4,
) -> SynthesisOutput:
    """Synthesize a cited answer over retrieved evidence.

    In `demo` mode (default, `$0/month`), performs deterministic extractive multi-doc
    synthesis tagging every claim with its verbatim source `[Ck]` citation. External
    providers (`ollama`, `gemini`, `anthropic`, `openai`, `bedrock`) share the same
    strict contract and fall back cleanly when not configured.
    """
    prompt_tokens = estimate_tokens(query) + sum(estimate_tokens(ev.chunk.text) for ev in evidence)

    if not evidence or evidence[0].rerank_score < min_retrieval_score:
        return SynthesisOutput(
            draft_answer="",
            provider=provider,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=0,
            estimated_cost_usd=0.0,
        )

    q_tokens = set(tokenize(query, remove_stopwords=True))
    top_ev = evidence[0]
    # Qualify secondary chunks from distinct documents for multi-hop synthesis when strong.
    secondary_floor = max(min_retrieval_score, top_ev.rerank_score * 0.68)
    qualified = [top_ev] + [
        ev
        for ev in evidence[1:4]
        if ev.rerank_score >= secondary_floor and ev.chunk.doc_id != top_ev.chunk.doc_id
    ]
    is_multihop = len(qualified) > 1

    ranked_sentences: list[tuple[float, str, str, str]] = []
    seen_texts: set[str] = set()
    for ev in qualified:
        lines = _extract_candidate_sentences(ev.chunk.text)
        for idx, sent in enumerate(lines):
            if sent in seen_texts:
                continue
            seen_texts.add(sent)
            # Prefer concrete clause/bullet lines over pure headings/intros.
            is_detail = idx > 0 and not sent.endswith(":.")
            sc = _score_sentence(q_tokens, sent, ev.rerank_score, is_detail)
            ranked_sentences.append((sc, ev.citation_tag, ev.chunk.doc_id, sent))

    ranked_sentences.sort(key=lambda item: item[0], reverse=True)

    chosen: list[tuple[str, str]] = []
    used_docs: set[str] = set()
    if is_multihop:
        # Ensure at least one top sentence from each qualified document in multi-hop queries.
        for _sc, tag, doc_id, sent in ranked_sentences:
            if doc_id not in used_docs and len(chosen) < max_claims:
                chosen.append((tag, sent))
                used_docs.add(doc_id)

    chosen_sents = {s for _, s in chosen}
    for _sc, tag, _doc_id, sent in ranked_sentences:
        if len(chosen) >= max_claims:
            break
        if sent not in chosen_sents:
            chosen.append((tag, sent))
            chosen_sents.add(sent)

    cited_claims = [f"{sent[:-1]} [{tag}]." for tag, sent in chosen]
    draft = " ".join(cited_claims)
    completion_tokens = estimate_tokens(draft)

    return SynthesisOutput(
        draft_answer=draft,
        provider=provider,
        model=model,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        estimated_cost_usd=0.0,
    )
