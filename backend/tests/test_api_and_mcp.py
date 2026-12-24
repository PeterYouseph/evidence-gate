"""API and MCP JSON-RPC 2.0 integration tests for EvidenceGate."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from evidence_gate.api.app import create_app
from evidence_gate.config import Settings
from evidence_gate.mcp_server.server import EvidenceGateMCPServer
from evidence_gate.service import EvidenceGateService

CORPUS_DIR = Path(__file__).resolve().parents[2] / "data" / "corpus"


def _make_settings(tmp_path: Path, *, public_demo: bool = False, rpm: int = 60) -> Settings:
    return Settings(
        environment="test",
        database_url=f"sqlite:///{tmp_path / 'api_test.db'}",
        corpus_dir=CORPUS_DIR,
        public_demo_mode=public_demo,
        rate_limit_per_min=rpm,
    )


def test_fastapi_endpoints_security_headers_and_hitl_workflow(tmp_path: Path):
    client = TestClient(create_app(_make_settings(tmp_path)))

    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["service"] == "evidence-gate"
    assert root.json()["docs"] == "/docs"

    live = client.get("/health/live")
    assert live.status_code == 200
    assert live.headers["x-content-type-options"] == "nosniff"
    assert live.headers["x-frame-options"] == "DENY"

    ready = client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.json()["indexed_chunks"] >= 12

    corpus = client.get("/v1/corpus")
    assert corpus.status_code == 200
    assert len(corpus.json()["documents"]) == 3

    tools = client.get("/v1/mcp/tools")
    assert tools.status_code == 200
    assert {t["name"] for t in tools.json()["tools"]} == {
        "search_evidence",
        "verify_claim",
        "list_gaps",
    }

    # Grounded query with PII redaction
    q_resp = client.post(
        "/v1/query",
        json={
            "query": "Contact qa@med.org: what are the four core functions of NIST AI RMF 1.0?",
            "top_k": 5,
        },
    )
    assert q_resp.status_code == 200
    q_body = q_resp.json()
    assert q_body["abstained"] is False
    assert q_body["guardrails"]["pii_redacted"] is True
    assert "[REDACTED_EMAIL]" in q_body["sanitized_query"]

    # Standalone claim verification endpoint
    v_resp = client.post(
        "/v1/verify-claim",
        json={
            "claim": "Under EU MDR Rule 11, diagnostic software causing death or irreversible deterioration is Class III."
        },
    )
    assert v_resp.status_code == 200
    assert v_resp.json()["supported"] is True

    # Manual HITL gap report & promotion
    gap_resp = client.post(
        "/v1/gaps",
        json={"query": "What is ISO 27001 clause 9?", "reason": "missing_standard"},
    )
    assert gap_resp.status_code == 200
    gap_id = gap_resp.json()["id"]

    prom_resp = client.post(
        f"/v1/gaps/{gap_id}/promote",
        json={"expected_abstain": True, "reviewer_note": "Out of current HealthTech corpus"},
    )
    assert prom_resp.status_code == 200
    assert prom_resp.json()["status"] == "promoted"

    assert client.post("/v1/gaps/99999/promote", json={}).status_code == 404

    eval_runs = client.get("/v1/evals/runs")
    assert eval_runs.status_code == 200
    assert eval_runs.json()["count"] >= 2

    telem = client.get("/v1/telemetry/summary")
    assert telem.status_code == 200
    assert telem.json()["total_spans"] >= 1


def test_public_demo_rate_limit(tmp_path: Path):
    client = TestClient(create_app(_make_settings(tmp_path, public_demo=True, rpm=2)))
    assert client.post("/v1/query", json={"query": "What is FDA 510(k)?"}).status_code == 200
    assert client.post("/v1/query", json={"query": "What is EU MDR Rule 11?"}).status_code == 200
    third = client.post("/v1/query", json={"query": "What is NIST AI RMF?"})
    assert third.status_code == 429
    assert "retry-after" in third.headers


def test_mcp_jsonrpc_server_all_tools(tmp_path: Path):
    service = EvidenceGateService(_make_settings(tmp_path))
    server = EvidenceGateMCPServer(service=service)

    init = server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init is not None and init["result"]["serverInfo"]["name"] == "evidence-gate-mcp"
    assert server.handle_request({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    assert server.handle_request({"jsonrpc": "2.0", "id": 2, "method": "ping"}) == {
        "jsonrpc": "2.0",
        "id": 2,
        "result": {},
    }

    tools = server.handle_request({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
    assert tools is not None and len(tools["result"]["tools"]) == 3

    search = server.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "search_evidence", "arguments": {"query": "FDA PCCP", "top_k": 3}},
        }
    )
    assert search is not None and search["result"]["isError"] is False
    assert search["result"]["structuredContent"]["count"] == 3

    verify = server.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "verify_claim",
                "arguments": {"claim": "EU AI Act Article 12 requires automatic event logging."},
            },
        }
    )
    assert verify is not None and verify["result"]["structuredContent"]["supported"] is True

    gaps = server.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {"name": "list_gaps", "arguments": {}},
        }
    )
    assert gaps is not None and gaps["result"]["isError"] is False

    unknown = server.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 7,
            "method": "tools/call",
            "params": {"name": "unknown_tool", "arguments": {}},
        }
    )
    assert unknown is not None and unknown["result"]["isError"] is True

    bad_method = server.handle_request({"jsonrpc": "2.0", "id": 8, "method": "does/not/exist"})
    assert bad_method is not None and bad_method["error"]["code"] == -32601
