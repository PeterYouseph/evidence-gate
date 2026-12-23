FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    EVIDENCE_GATE_ENVIRONMENT=production \
    EVIDENCE_GATE_LLM_PROVIDER=demo \
    EVIDENCE_GATE_PUBLIC_DEMO_MODE=true \
    EVIDENCE_GATE_CORPUS_DIR=/app/data/corpus \
    EVIDENCE_GATE_DATABASE_URL=sqlite:////tmp/evidence_gate.db \
    PORT=8000

WORKDIR /app

RUN adduser --disabled-password --gecos "" appuser \
    && chown -R appuser:appuser /app

COPY backend/pyproject.toml /app/backend/pyproject.toml
COPY backend/src /app/backend/src
COPY data /app/data

RUN pip install --no-cache-dir /app/backend

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"8000\")}/health/live')" || exit 1

CMD ["sh", "-c", "uvicorn evidence_gate.api.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
