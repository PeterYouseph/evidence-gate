"""OpenTelemetry-compatible tracing, latency p95, and cost/query aggregator."""

from __future__ import annotations

import secrets
import time
from collections import deque
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from threading import Lock


@dataclass(frozen=True)
class SpanEvent:
    """Recorded tracing span for local observability and Arize Phoenix / OTLP parity."""

    name: str
    trace_id: str
    duration_ms: float
    status: str
    attributes: dict[str, str | int | float | bool] = field(default_factory=dict)


class TelemetryTracker:
    """Bounded in-process span & query-telemetry recorder (zero external dependencies)."""

    def __init__(self, *, max_spans: int = 1000) -> None:
        self._lock = Lock()
        self._spans: deque[SpanEvent] = deque(maxlen=max_spans)

    def reset(self) -> None:
        with self._lock:
            self._spans.clear()

    @contextmanager
    def span(
        self,
        name: str,
        attributes: dict[str, str | int | float | bool] | None = None,
    ) -> Iterator[dict[str, str | int | float | bool]]:
        attrs: dict[str, str | int | float | bool] = dict(attributes or {})
        trace_id = secrets.token_hex(8)
        t0 = time.perf_counter()
        status = "ok"
        try:
            yield attrs
        except Exception:
            status = "error"
            raise
        finally:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            with self._lock:
                self._spans.append(
                    SpanEvent(
                        name=name,
                        trace_id=trace_id,
                        duration_ms=elapsed_ms,
                        status=status,
                        attributes=attrs,
                    )
                )

    def summary(self) -> dict[str, object]:
        with self._lock:
            spans = list(self._spans)

        by_op: dict[str, list[float]] = {}
        abstained = 0
        blocked = 0
        pii_redacted = 0
        total_tokens = 0
        total_cost = 0.0
        query_count = 0

        for sp in spans:
            by_op.setdefault(sp.name, []).append(sp.duration_ms)
            if sp.name == "evidence_gate.query":
                query_count += 1
                if sp.attributes.get("abstained") is True:
                    abstained += 1
                if sp.attributes.get("blocked") is True:
                    blocked += 1
                if sp.attributes.get("pii_redacted") is True:
                    pii_redacted += 1
                toks = sp.attributes.get("total_tokens", 0)
                if isinstance(toks, int):
                    total_tokens += toks
                cost = sp.attributes.get("cost_usd", 0.0)
                if isinstance(cost, (int, float)):
                    total_cost += float(cost)

        latency_by_op: dict[str, dict[str, float]] = {}
        for op, vals in by_op.items():
            ordered = sorted(vals)
            p95_idx = min(len(ordered) - 1, int(0.95 * (len(ordered) - 1)))
            latency_by_op[op] = {
                "avg_ms": round(sum(ordered) / len(ordered), 3),
                "p95_ms": round(ordered[p95_idx], 3),
                "max_ms": round(ordered[-1], 3),
            }

        return {
            "service": "evidence-gate",
            "total_spans": len(spans),
            "query_count": query_count,
            "abstained_count": abstained,
            "blocked_count": blocked,
            "pii_redacted_count": pii_redacted,
            "total_tokens": total_tokens,
            "total_cost_usd": round(total_cost, 6),
            "latency_by_operation_ms": latency_by_op,
        }


telemetry = TelemetryTracker()
