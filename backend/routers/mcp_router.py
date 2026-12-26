"""Streamable HTTP MCP endpoint (/mcp) with per-user Bearer token authentication."""

from __future__ import annotations

import json
import secrets
from typing import Any

from fastapi import APIRouter, Depends, Header, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.mcp_server import MCP_PROTOCOL_VERSION, execute_mcp_tool, list_mcp_tools
from backend.models import User
from backend.services import auth_service
from backend.services.guardrails_service import GuardrailViolation

router = APIRouter(tags=["mcp"])


@router.get("/mcp")
async def mcp_stream_get(
    user: User = Depends(auth_service.get_current_user),
) -> StreamingResponse:
    """Streamable HTTP GET endpoint for SSE notifications."""

    async def _keepalive():
        yield f": connected as {user.id}\n\n"

    return StreamingResponse(_keepalive(), media_type="text/event-stream")


@router.post("/mcp")
async def mcp_jsonrpc(
    request: Request,
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
    mcp_session_id: str | None = Header(default=None, alias="Mcp-Session-Id"),
) -> Response:
    """Streamable HTTP POST endpoint handling MCP JSON-RPC 2.0 messages."""
    try:
        payload: dict[str, Any] = await request.json()
    except Exception as exc:
        return JSONResponse(
            status_code=400,
            content={"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}},
        )

    req_id = payload.get("id")
    method = payload.get("method", "")
    params = payload.get("params") or {}

    # Notifications have no id and expect 202 Accepted
    if method == "notifications/initialized" or (req_id is None and method.startswith("notifications/")):
        headers = {"Mcp-Session-Id": mcp_session_id} if mcp_session_id else {}
        return Response(status_code=202, headers=headers)

    if method == "initialize":
        sid = mcp_session_id or f"mcp_{secrets.token_urlsafe(12)}"
        resp_obj = {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "twiggy-mcp", "version": "1.0.0"},
            },
        }
        return _format_mcp_response(request, resp_obj, session_id=sid)

    if method == "ping":
        return _format_mcp_response(request, {"jsonrpc": "2.0", "id": req_id, "result": {}}, session_id=mcp_session_id)

    if method == "tools/list":
        return _format_mcp_response(
            request,
            {"jsonrpc": "2.0", "id": req_id, "result": {"tools": list_mcp_tools()}},
            session_id=mcp_session_id,
        )

    if method == "tools/call":
        tool_name = params.get("name", "")
        arguments = params.get("arguments") or {}
        try:
            result = execute_mcp_tool(db, user, tool_name, arguments)
            resp_obj = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(result)}],
                    "structuredContent": result,
                    "isError": False,
                },
            }
        except GuardrailViolation as exc:
            err_payload = {"error_code": exc.code, "message": exc.message, "details": exc.details}
            resp_obj = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(err_payload)}],
                    "structuredContent": err_payload,
                    "isError": True,
                },
            }
        except Exception as exc:
            err_payload = {"error_code": "TOOL_ERROR", "message": str(exc)}
            resp_obj = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(err_payload)}],
                    "structuredContent": err_payload,
                    "isError": True,
                },
            }
        return _format_mcp_response(request, resp_obj, session_id=mcp_session_id)

    return _format_mcp_response(
        request,
        {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        },
        session_id=mcp_session_id,
    )


def _format_mcp_response(request: Request, resp_obj: dict[str, Any], *, session_id: str | None) -> Response:
    headers = {"Mcp-Session-Id": session_id} if session_id else {}
    accept = request.headers.get("accept", "")
    if "text/event-stream" in accept and "application/json" not in accept:
        sse_body = f"event: message\ndata: {json.dumps(resp_obj)}\n\n"
        return Response(content=sse_body, media_type="text/event-stream", headers=headers)
    return JSONResponse(content=resp_obj, headers=headers)
