"""Minimal MCP-compatible JSON-RPC 2.0 stdio server using only the Python standard library."""

from __future__ import annotations

import json
import sys

from aerospace_ncr_engine import (
    LOTS,
    audit_all,
    audit_lot,
    check_supplier_compliance,
    get_supply_chain_risk_summary,
)


TOOLS = [
    {
        "name": "audit_lot_ncr",
        "description": "Audita um lote por tolerancia dimensional, CoC, AS9100 e recorrencia de NCR.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "lot_id": {"type": "string"},
                "audit_date": {"type": "string", "description": "Data ISO YYYY-MM-DD"},
            },
            "required": ["lot_id"],
        },
    },
    {
        "name": "check_supplier_compliance",
        "description": "Consulta conformidade consolidada de um fornecedor.",
        "inputSchema": {
            "type": "object",
            "properties": {"supplier": {"type": "string"}},
            "required": ["supplier"],
        },
    },
    {
        "name": "get_supply_chain_risk_summary",
        "description": "Retorna resumo de risco da cadeia de suprimentos.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def tool_result(payload: dict) -> dict:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
        "isError": False,
    }


def call_tool(name: str, arguments: dict) -> dict:
    if name == "audit_lot_ncr":
        lot_id = arguments.get("lot_id")
        lot = next((item for item in LOTS if item["lot_id"] == lot_id), None)
        if lot is None:
            return {"content": [{"type": "text", "text": f"Lot not found: {lot_id}"}], "isError": True}
        return tool_result(audit_lot(lot, arguments.get("audit_date")))
    if name == "check_supplier_compliance":
        results = audit_all()
        return tool_result(check_supplier_compliance(arguments.get("supplier", ""), results))
    if name == "get_supply_chain_risk_summary":
        return tool_result(get_supply_chain_risk_summary(audit_all()))
    return {"content": [{"type": "text", "text": f"Unknown tool: {name}"}], "isError": True}


def handle(request: dict) -> dict:
    request_id = request.get("id")
    method = request.get("method")
    params = request.get("params") or {}

    if method == "initialize":
        result = {
            "protocolVersion": params.get("protocolVersion", "2024-11-05"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "aerospace-ncr-mcp-server", "version": "1.0.0"},
        }
    elif method == "notifications/initialized":
        return {"jsonrpc": "2.0", "method": method}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        result = call_tool(params.get("name", ""), params.get("arguments") or {})
    elif method == "ping":
        result = {}
    else:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "Method not found"}}
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
            response = handle(request)
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
        except json.JSONDecodeError as exc:
            sys.stdout.write(json.dumps({
                "jsonrpc": "2.0", "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc.msg}"},
            }) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
