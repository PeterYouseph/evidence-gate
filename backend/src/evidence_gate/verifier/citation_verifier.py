"""Deterministic Citation Verifier — Zero Unsupported Claims & Auto-Abstention Gate."""

from __future__ import annotations

import re
from dataclasses import dataclass

from evidence_gate.retrieval.embeddings import tokenize
from evidence_gate.retrieval.hybrid import RetrievedEvidence

_CITATION_TAG_RE = re.compile(r"\[(C\d+)\]")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\[])")


@dataclass(frozen=True)
class ClaimVerification:
    """Verification result for a single synthesized claim sentence."""

    claim: str
    cited_tags: list[str]
    grounding_score: float
    supported: bool
    evidence_chunk_ids: list[str]


@dataclass(frozen=True)
class VerificationResult:
    """Aggregate citation verification outcome driving abstention and gap logging."""

    verified_answer: str
    abstained: bool
    abstention_reason: str | None
    faithfulness_score: float
    citation_precision: float
    claims: list[ClaimVerification]
    used_citations: list[dict[str, object]]


def _overlap_score(claim_text: str, evidence_text: str) -> float:
    """Compute content-word and numeric/clause grounding overlap between claim and cited span."""
    stripped_claim = _CITATION_TAG_RE.sub("", claim_text)
    c_tokens = tokenize(stripped_claim, remove_stopwords=True)
    if not c_tokens:
        return 0.0
    e_tokens = set(tokenize(evidence_text, remove_stopwords=True))
    e_stems = {t[:5] for t in e_tokens if len(t) >= 5}

    matched = 0
    for tok in c_tokens:
        if tok in e_tokens or (len(tok) >= 5 and tok[:5] in e_stems):
            matched += 1
    return round(matched / len(c_tokens), 4)


def verify_citations(
    draft_answer: str,
    evidence: list[RetrievedEvidence],
    *,
    min_retrieval_score: float = 0.24,
    min_claim_grounding_score: float = 0.34,
) -> VerificationResult:
    """Verify every claim in `draft_answer` against retrieved evidence spans.

    Enforces a strict zero-unsupported-claims policy:
    - If retrieval evidence is empty or top rerank score < `min_retrieval_score`, auto-abstains.
    - Every sentence must cite at least one valid `[Ck]` tag and achieve grounding >= threshold.
    - Unsupported claims are stripped; if zero supported claims remain, auto-abstains.
    """
    if not evidence or evidence[0].rerank_score < min_retrieval_score:
        top_score = evidence[0].rerank_score if evidence else 0.0
        return VerificationResult(
            verified_answer=(
                "I cannot verify a grounded answer from the current regulatory corpus "
                f"(highest evidence relevance {top_score:.2f} < threshold {min_retrieval_score:.2f}). "
                "This query has been logged to the HITL Gap Triage queue for SME review."
            ),
            abstained=True,
            abstention_reason="insufficient_evidence_relevance",
            faithfulness_score=1.0,
            citation_precision=1.0,
            claims=[],
            used_citations=[],
        )

    evidence_by_tag: dict[str, RetrievedEvidence] = {ev.citation_tag: ev for ev in evidence}
    raw_sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(draft_answer.strip()) if s.strip()]

    claim_results: list[ClaimVerification] = []
    supported_sentences: list[str] = []
    valid_tag_refs = 0
    total_tag_refs = 0
    used_tag_order: list[str] = []

    for sent in raw_sentences:
        tags = _CITATION_TAG_RE.findall(sent)
        total_tag_refs += len(tags)
        valid_evs = [evidence_by_tag[t] for t in tags if t in evidence_by_tag]
        valid_tag_refs += len(valid_evs)

        if not valid_evs:
            claim_results.append(
                ClaimVerification(
                    claim=sent,
                    cited_tags=tags,
                    grounding_score=0.0,
                    supported=False,
                    evidence_chunk_ids=[],
                )
            )
            continue

        combined_evidence = " ".join(
            f"{ev.chunk.source_title} {ev.chunk.section_heading} {ev.chunk.text}"
            for ev in valid_evs
        )
        score = _overlap_score(sent, combined_evidence)
        supported = score >= min_claim_grounding_score
        claim_results.append(
            ClaimVerification(
                claim=sent,
                cited_tags=tags,
                grounding_score=score,
                supported=supported,
                evidence_chunk_ids=[ev.chunk.chunk_id for ev in valid_evs],
            )
        )
        if supported:
            supported_sentences.append(sent)
            for ev in valid_evs:
                if ev.citation_tag not in used_tag_order:
                    used_tag_order.append(ev.citation_tag)

    if not supported_sentences:
        return VerificationResult(
            verified_answer=(
                "I abstained from answering because no synthesized claim met the deterministic "
                "citation grounding threshold against the retrieved regulatory passages. "
                "This query has been logged to the HITL Gap Triage queue."
            ),
            abstained=True,
            abstention_reason="ungrounded_claims_filtered",
            faithfulness_score=1.0,
            citation_precision=0.0,
            claims=claim_results,
            used_citations=[],
        )

    faithfulness = round(len(supported_sentences) / max(len(claim_results), 1), 4)
    citation_precision = round(valid_tag_refs / max(total_tag_refs, 1), 4)

    used_citations: list[dict[str, object]] = []
    for tag in used_tag_order:
        ev = evidence_by_tag[tag]
        snippet = ev.chunk.text[:260].replace("\n", " ").strip()
        used_citations.append(
            {
                "citation_tag": ev.citation_tag,
                "chunk_id": ev.chunk.chunk_id,
                "doc_id": ev.chunk.doc_id,
                "source_file": ev.chunk.source_file,
                "source_title": ev.chunk.source_title,
                "section_heading": ev.chunk.section_heading,
                "start_char": ev.chunk.start_char,
                "end_char": ev.chunk.end_char,
                "rerank_score": ev.rerank_score,
                "excerpt": snippet,
            }
        )

    return VerificationResult(
        verified_answer=" ".join(supported_sentences),
        abstained=False,
        abstention_reason=None,
        faithfulness_score=faithfulness,
        citation_precision=citation_precision,
        claims=claim_results,
        used_citations=used_citations,
    )
