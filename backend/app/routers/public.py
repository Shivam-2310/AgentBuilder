"""Public agent routes — no authentication required."""

import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.database import get_db
from app.services.agent_service import AgentService
from app.services.chat_service import ChatService

router = APIRouter(prefix="/api/v1/public/agents", tags=["Public"])


class PublicChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))


@router.get("/{slug}")
async def get_public_agent_info(slug: str, db: AsyncSession = Depends(get_db)):
    """Get agent public info for the chat UI (no auth required)."""
    service = AgentService(db)
    agent = await service.get_agent_by_slug(slug)

    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    if agent.status != "active":
        raise HTTPException(status_code=404, detail="Agent is not currently active")

    branding = agent.branding
    return {
        "success": True,
        "data": {
            "agent_id": agent.id,
            "name": agent.name,
            "slug": agent.slug,
            "agent_type": agent.agent_type,
            "branding": {
                "agent_name": branding.agent_name if branding else agent.name,
                "brand_name": branding.brand_name if branding else agent.name,
                "logo_url": branding.logo_url if branding else None,
                "avatar_url": branding.avatar_url if branding else None,
                "primary_color": branding.primary_color if branding else "#6366f1",
                "secondary_color": branding.secondary_color if branding else "#818cf8",
                "background_color": branding.background_color if branding else "#f8fafc",
                "font_family": branding.font_family if branding else "inter",
                "welcome_message": branding.welcome_message if branding else "Hello! How can I help you today?",
                "placeholder_text": branding.placeholder_text if branding else "Type your message...",
                "bubble_style": branding.bubble_style if branding else "rounded",
                "dark_mode": branding.dark_mode if branding else False,
                "custom_css": branding.custom_css if branding else None,
            },
        },
    }


@router.post("/{slug}/chat")
async def public_agent_chat(
    slug: str,
    body: PublicChatRequest,
    db: AsyncSession = Depends(get_db),
):
    """Public SSE streaming chat endpoint for deployed agents (no auth required)."""
    service = AgentService(db)
    agent = await service.get_agent_by_slug(slug)

    if not agent or agent.status != "active":
        raise HTTPException(status_code=404, detail="Agent not found or not active")

    chat_service = ChatService(db)

    async def event_generator():
        async for event in chat_service.stream_response(
            agent=agent,
            message=body.message,
            session_id=body.session_id,
        ):
            yield event

    return EventSourceResponse(event_generator())
