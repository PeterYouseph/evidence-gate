"""Model Context Protocol (MCP JSON-RPC 2.0 stdio) server for EvidenceGate."""

from __future__ import annotations

import json
import sys
from typing import Any

from evidence_gate import __version__
from evidence_gate.service import EvidenceGateService

MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "search_evidence",
        "description": (
            "Run hybrid Dense + BM25 + RRF retrieval across FDA 510(k)/SaMD/PCCP, "
            "EU MDR/EU AI Act, and NIST AI RMF regulatory corpora with exact span offsets."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Regulatory compliance question."},
                "top_k": {"type": "integer", "default": 5},
                "doc_filter": {
                    "type": "string",
                    "description": "Optional doc_id filter (e.g. fda_samd_510k, eu_mdr_ai_act, nist_ai_rmf).",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "verify_claim",
        "description": (
            "Deterministically verify whether a medical-device or AI regulatory claim is grounded "
            "in authoritative evidence spans from the indexed corpus."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "claim": {"type": "string", "description": "Compliance claim to verify."},
                "top_k": {"type": "integer", "default": 3},
            },
            "required": ["claim"],
        },
    },
    {
        "name": "list_gaps",
        "description": "List open or promoted Human-in-the-Loop (HITL) abstention and feedback gaps.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["open", "promoted"]},
                "limit": {"type": "integer", "default": 20},
            },
        },
    },
]


class EvidenceGateMCPServer:
    """JSON-RPC 2.0 MCP server exposing `search_evidence`, `verify_claim`, and `list_gaps`."""

    def __init__(self, service: EvidenceGateService | None = None) -> None:
        self.service = service or EvidenceGateService()

    def handle_request(self, req: dict[str, Any]) -> dict[str, Any] | None:
        method = req.get("method")
        req_id = req.get("id")

        if method == "notifications/initialized":
            return None

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "evidence-gate-mcp", "version": __version__},
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

        if method == "tools/call":
            params = req.get("params") or {}
            tool_name = str(params.get("name", ""))
            args: dict[str, Any] = params.get("arguments") or {}
            try:
                payload = self._dispatch(tool_name, args)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "isError": False,
                        "content": [{"type": "text", "text": json.dumps(payload)}],
                        "structuredContent": payload,
                    },
                }
            except Exception as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "isError": True,
                        "content": [{"type": "text", "text": str(exc)}],
                    },
                }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def _dispatch(self, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        if tool_name == "search_evidence":
            results = self.service.search_evidence(
                str(args["query"]),
                top_k=int(args.get("top_k", 5)),
                doc_filter=args.get("doc_filter"),
            )
            return {
                "count": len(results),
                "results": [
                    {
                        "citation_tag": ev.citation_tag,
                        "chunk_id": ev.chunk.chunk_id,
                        "doc_id": ev.chunk.doc_id,
                        "section_heading": ev.chunk.section_heading,
                        "start_char": ev.chunk.start_char,
                        "end_char": ev.chunk.end_char,
                        "rerank_score": ev.rerank_score,
                        "excerpt": ev.chunk.text[:260],
                    }
                    for ev in results
                ],
            }

        if tool_name == "verify_claim":
            return self.service.verify_standalone_claim(
                str(args["claim"]),
                top_k=int(args.get("top_k", 3)),
            )

        if tool_name == "list_gaps":
            gaps = self.service.list_gaps(
                status=args.get("status"),
                limit=int(args.get("limit", 20)),
            )
            return {"count": len(gaps), "gaps": gaps}

        raise ValueError(f"Unknown MCP tool: {tool_name}")


def main() -> None:
    """Run newline-delimited JSON-RPC 2.0 MCP server on stdin/stdout."""
    server = EvidenceGateMCPServer()
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        response = server.handle_request(json.loads(raw))
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
