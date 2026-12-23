# ADR-0004: Human-in-the-Loop (HITL) Gap Promotion Feedback Loop

- **Status:** Accepted
- **Date:** 2026-12-23

## Context
Production compliance copilots continually encounter edge-case regulations, newly issued guidances, and ambiguous queries. Without a closed feedback loop, abstentions remain dead ends.

## Decision
Persist every auto-abstention (and optional SME-reported gap) into `feedback_gaps` (SQLAlchemy + Alembic) and expose a `POST /v1/gaps/{id}/promote` workflow + React triage UI that converts verified gaps into structured `gold_dataset.jsonl` regression cases.

## Consequences
- **Positive:** Turns production failures and missing standards directly into permanent CI regression tests, directly supporting EU AI Act Article 14 (human oversight) and NIST AI RMF MEASURE/MANAGE.
- **Trade-offs:** Disk-append promotion is disabled in `public_demo_mode=true` so untrusted visitors cannot mutate container filesystems; promotion state persists in the database.
