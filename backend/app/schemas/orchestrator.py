"""Orchestrator Pydantic schemas."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class OrchestratorChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = None


class OrchestratorSessionOut(BaseModel):
    session_id: str
    messages: list[dict]
    collected: dict[str, Any]
