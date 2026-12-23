# EvidenceGate Operations Runbook

## Health Probes
- **Liveness:** `GET /health/live` — returns `200 OK` if the FastAPI process is responsive.
- **Readiness:** `GET /health/ready` — verifies indexed regulatory chunk count, active `retrieval_version`, `llm_provider`, and `public_demo_mode`.

## Key Telemetry Signals (`GET /v1/telemetry/summary`)
- **Abstention Spike (`abstained_count / query_count > 30%`):** Review open items in `GET /v1/gaps?status=open` to determine whether a new regulatory guidance document needs indexing or threshold tuning.
- **Blocked Spike (`blocked_count`):** Inspect rate-limit (`429`) and prompt-injection triggers; tighten `EVIDENCE_GATE_RATE_LIMIT_PER_MIN` if abusive traffic is observed.
- **Latency Degradation (`p95 > 250 ms` in demo mode or `> 4000 ms` with external LLM):** Check `latency_by_operation_ms` to isolate retrieval vs. upstream LLM latency; switch `EVIDENCE_GATE_LLM_PROVIDER=demo` for immediate degraded-mode continuity.

## Database Migrations & Rollback
```bash
cd backend
alembic upgrade head
# Roll back one revision if needed:
alembic downgrade -1
```

## Incident Response Checklist
1. Confirm `/health/live` and `/health/ready` status.
2. Verify zero secrets or unredacted PII appear in `query_audit_logs`.
3. Run `python evals/run_evals.py --mode demo --min-faithfulness 0.92 --min-abstention 0.95` before deploying any retrieval or threshold change.
