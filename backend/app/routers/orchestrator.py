"""Conversational orchestrator chat (SSE) routes."""

import json
import uuid

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from app.dependencies import get_current_user
from app.models.user import User
from app.services.orchestrator_service import OrchestratorService

router = APIRouter(prefix="/orchestrator", tags=["Orchestrator"])

orchestrator = OrchestratorService()


class OrchestratorChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    provider: str = "deepseek"
    model: str = "deepseek-chat"


@router.post("/chat")
async def orchestrator_chat(
    body: OrchestratorChatRequest,
    current_user: User = Depends(get_current_user),
):
    """Stream an SSE chat with the Master Orchestrator to build agents conversationally."""
    async def event_generator():
        async for token in orchestrator.stream_chat(
            session_id=body.session_id,
            user_message=body.message,
            provider=body.provider,
            model=body.model,
            user_id=current_user.id,
        ):
            yield {
                "event": "token",
                "data": json.dumps({"text": token}, ensure_ascii=False),
            }
        yield {
            "event": "done",
            "data": json.dumps({"session_id": body.session_id}),
        }

    return EventSourceResponse(event_generator())


@router.get("/sessions/{session_id}")
async def get_orchestrator_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
):
    """Get the conversation history and collected state for an orchestrator session."""
    history = await orchestrator.get_history(session_id)
    collected = await orchestrator.get_collected(session_id)
    return {
        "success": True,
        "session_id": session_id,
        "messages": history,
        "collected": collected,
    }
