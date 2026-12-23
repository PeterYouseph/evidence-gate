"""Deterministic local dense embeddings (384-dim) with zero external API dependencies."""

from __future__ import annotations

import hashlib
import math
import re

import numpy as np
from numpy.typing import NDArray

_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[/-][a-z0-9]+)*")

_STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can",
        "do",
        "does",
        "for",
        "from",
        "has",
        "have",
        "how",
        "if",
        "in",
        "into",
        "is",
        "it",
        "its",
        "may",
        "must",
        "of",
        "on",
        "or",
        "shall",
        "should",
        "that",
        "the",
        "their",
        "them",
        "there",
        "these",
        "they",
        "this",
        "to",
        "under",
        "was",
        "were",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "will",
        "with",
        "within",
        "without",
    }
)


def tokenize(text: str, *, remove_stopwords: bool = True) -> list[str]:
    """Tokenize regulatory text while preserving clause IDs like `510`, `524b`, `2017/745`."""
    raw_tokens = _TOKEN_RE.findall(text.lower())
    out: list[str] = []
    for tok in raw_tokens:
        if remove_stopwords and tok in _STOPWORDS:
            continue
        if len(tok) == 1 and not tok.isdigit():
            continue
        out.append(tok)
    return out


def embed_text(text: str, *, dim: int = 384) -> NDArray[np.float32]:
    """Produce a deterministic L2-normalized dense embedding using signed feature hashing.

    Combines unigram tokens, bigrams, and character 4-grams so both exact regulatory
    clauses (`524b`, `pccp`, `rule 11`) and morphological variants (`retraining`/`retrain`,
    `classification`/`classified`) align closely in cosine space at `$0` cost.
    """
    vec = np.zeros(dim, dtype=np.float32)
    tokens = tokenize(text, remove_stopwords=True)
    if not tokens:
        return vec

    features: list[tuple[str, float]] = []
    for tok in tokens:
        features.append((f"w:{tok}", 1.5))
        if len(tok) >= 5:
            # Prefix stem + character 4-grams handle inflections cleanly.
            features.append((f"p:{tok[:5]}", 0.9))
            for i in range(len(tok) - 3):
                features.append((f"g:{tok[i : i + 4]}", 0.35))

    for i in range(len(tokens) - 1):
        features.append((f"b:{tokens[i]}_{tokens[i + 1]}", 1.8))

    for feat, weight in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        h_val = int.from_bytes(digest[:4], "little")
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        idx = h_val % dim
        vec[idx] += sign * weight

    norm = float(math.sqrt(float(np.dot(vec, vec))))
    if norm > 1e-9:
        vec /= norm
    return vec
