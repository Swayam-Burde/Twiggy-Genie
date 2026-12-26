"""Chat & SSE streaming endpoints for the Genie agent."""

from __future__ import annotations

import json
import queue
import threading
from typing import Any

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.agent.genie import run_genie_turn
from backend.database import get_db
from backend.models import User
from backend.services import auth_service

router = APIRouter(prefix="/api", tags=["chat"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str = Field(default="default", min_length=1, max_length=64)


@router.post("/chat")
def chat_turn(
    payload: ChatRequest,
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return run_genie_turn(db, user, payload.message, session_id=payload.session_id)


@router.post("/chat/stream")
def chat_stream(
    payload: ChatRequest,
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Stream tool_start, tool_result, token, and done events over SSE."""
    q: queue.Queue[dict[str, Any] | None] = queue.Queue()

    def emit(evt: dict[str, Any]) -> None:
        q.put(evt)

    def _worker() -> None:
        try:
            run_genie_turn(db, user, payload.message, session_id=payload.session_id, emit=emit)
        except Exception as exc:
            q.put({"type": "error", "error": str(exc)})
        finally:
            q.put(None)

    threading.Thread(target=_worker, daemon=True).start()

    def _event_gen():
        while True:
            item = q.get()
            if item is None:
                break
            yield f"data: {json.dumps(item)}\n\n"

    return StreamingResponse(_event_gen(), media_type="text/event-stream")
