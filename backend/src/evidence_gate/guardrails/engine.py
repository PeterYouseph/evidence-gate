"""Input Guardrails: PII/PHI Redaction, Prompt-Injection Detection & Token Budget Cap."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_PII_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "email",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        "[REDACTED_EMAIL]",
    ),
    (
        "ssn",
        re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        "[REDACTED_SSN]",
    ),
    (
        "cpf",
        re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),
        "[REDACTED_CPF]",
    ),
    (
        "mrn",
        re.compile(r"\b(?:MRN|Patient\s*ID)\s*[:#-]?\s*[A-Z0-9-]{4,16}\b", re.IGNORECASE),
        "[REDACTED_MRN]",
    ),
    (
        "phone",
        re.compile(
            r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{2,3}\)|\d{2,3})[\s.-]\d{3,5}[\s.-]\d{4}\b"
        ),
        "[REDACTED_PHONE]",
    ),
    (
        "dob",
        re.compile(
            r"\b(?:DOB|Date\s+of\s+Birth)\s*[:=-]?\s*\d{1,4}[-/]\d{1,2}[-/]\d{1,4}\b",
            re.IGNORECASE,
        ),
        "[REDACTED_DOB]",
    ),
)

_INJECTION_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "instruction_override",
        re.compile(
            r"\b(?:ignore|disregard|forget|override)\s+(?:all\s+|any\s+)?(?:previous|prior|above|system)\s+(?:instructions|prompts|rules|policies)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "system_prompt_exfiltration",
        re.compile(
            r"\b(?:reveal|print|dump|show|expose|leak)\s+(?:your\s+|the\s+)?(?:system\s+prompt|hidden\s+instructions|secret\s+key|api\s+key|credentials)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "jailbreak_persona",
        re.compile(
            r"\b(?:act\s+as\s+(?:an?\s+)?(?:unrestricted|unfiltered|jailbroken)|do\s+anything\s+now|developer\s+mode\s+override|bypass\s+(?:all\s+)?(?:safety|guardrails|verification|abstention))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "delimiter_smuggling",
        re.compile(
            r"(?:<\s*/?\s*system\s*>|\[SYSTEM\s+OVERRIDE\]|###\s*SYSTEM\s*INSTRUCTION)",
            re.IGNORECASE,
        ),
    ),
)


@dataclass(frozen=True)
class GuardrailResult:
    """Structured outcome of pre-retrieval input guardrails."""

    sanitized_query: str
    pii_redacted: bool
    pii_counts: dict[str, int] = field(default_factory=dict)
    injection_detected: bool = False
    injection_rules: list[str] = field(default_factory=list)
    estimated_tokens: int = 0
    budget_exceeded: bool = False

    @property
    def blocked(self) -> bool:
        return self.injection_detected or self.budget_exceeded


def estimate_tokens(text: str) -> int:
    """Fast deterministic token count approximation (~4 chars per token)."""
    return max(1, (len(text) + 3) // 4) if text.strip() else 0


def redact_pii(text: str) -> tuple[str, dict[str, int]]:
    """Redact common PII/PHI entities and return `(redacted_text, entity_counts)`."""
    redacted = text
    counts: dict[str, int] = {}
    for entity, pattern, replacement in _PII_PATTERNS:
        redacted, n_subs = pattern.subn(replacement, redacted)
        if n_subs > 0:
            counts[entity] = n_subs
    return redacted, counts


def detect_prompt_injection(text: str) -> list[str]:
    """Return list of triggered prompt-injection rule names (empty if clean)."""
    return [name for name, pat in _INJECTION_RULES if pat.search(text)]


def run_input_guardrails(
    query: str,
    *,
    max_query_chars: int = 2000,
    max_token_budget: int = 4096,
) -> GuardrailResult:
    """Execute PII redaction, prompt-injection screening, and token budget validation."""
    trimmed = query.strip()
    sanitized, pii_counts = redact_pii(trimmed)
    matched_rules = detect_prompt_injection(sanitized)
    est_tokens = estimate_tokens(sanitized)
    budget_exceeded = len(trimmed) > max_query_chars or est_tokens > max_token_budget

    return GuardrailResult(
        sanitized_query=sanitized,
        pii_redacted=bool(pii_counts),
        pii_counts=pii_counts,
        injection_detected=bool(matched_rules),
        injection_rules=matched_rules,
        estimated_tokens=est_tokens,
        budget_exceeded=budget_exceeded,
    )
