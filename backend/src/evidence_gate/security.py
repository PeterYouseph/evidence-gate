"""Security headers middleware and bounded per-IP rate limiting for EvidenceGate API."""

from __future__ import annotations

import math
import time
from threading import Lock

from fastapi import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class TokenBucketRateLimiter:
    """Bounded-memory per-IP token-bucket rate limiter."""

    def __init__(self, requests_per_minute: int, *, max_clients: int = 2048) -> None:
        self.rpm = max(0, int(requests_per_minute))
        self.capacity = float(self.rpm)
        self.refill_rate = self.capacity / 60.0 if self.rpm > 0 else 0.0
        self.max_clients = max(64, max_clients)
        self._lock = Lock()
        self._buckets: dict[str, tuple[float, float]] = {}

    def allow(self, key: str) -> tuple[bool, int]:
        if self.rpm <= 0:
            return True, 0
        now = time.monotonic()
        with self._lock:
            if len(self._buckets) >= self.max_clients and key not in self._buckets:
                oldest = min(self._buckets, key=lambda k: self._buckets[k][1])
                del self._buckets[oldest]
            tokens, last_ts = self._buckets.get(key, (self.capacity, now))
            tokens = min(self.capacity, tokens + max(0.0, now - last_ts) * self.refill_rate)
            if tokens >= 1.0:
                self._buckets[key] = (tokens - 1.0, now)
                return True, 0
            self._buckets[key] = (tokens, now)
            return False, max(1, int(math.ceil((1.0 - tokens) / self.refill_rate)))


def client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        first = xff.split(",")[0].strip()
        if first:
            return first[:64]
    return request.client.host if request.client else "unknown"


class SecurityHeadersMiddleware:
    """Pure ASGI middleware injecting defensive HTTP security headers."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self._headers: list[tuple[bytes, bytes]] = [
            (b"x-content-type-options", b"nosniff"),
            (b"x-frame-options", b"DENY"),
            (b"referrer-policy", b"no-referrer"),
            (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
            (b"cross-origin-opener-policy", b"same-origin"),
        ]

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_wrapped(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                existing = {k.lower() for k, _ in headers}
                for key, val in self._headers:
                    if key not in existing:
                        headers.append((key, val))
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_wrapped)
