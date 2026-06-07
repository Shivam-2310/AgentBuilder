"""Agent Pydantic schemas."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, model_validator


class AgentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    agent_type: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=2000)
    provider: str = "deepseek"
    model: str = "deepseek-chat"


class AgentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    provider: Optional[str] = None
    model: Optional[str] = None


def _orm_to_dict(obj: Any, fields: list[str]) -> dict | None:
    """Safely convert an ORM object to a dict, returning None on any error."""
    if obj is None:
        return None
    try:
        result = {}
        for f in fields:
            try:
                result[f] = getattr(obj, f)
            except Exception:
                result[f] = None
        # Convert datetime objects to strings
        for k, v in result.items():
            if isinstance(v, datetime):
                result[k] = v.isoformat()
        return result
    except Exception:
        return None


class AgentOut(BaseModel):
    id: str
    user_id: str
    name: str
    slug: str
    agent_type: str
    status: str
    description: Optional[str] = None
    provider: str
    model: str
    template: str
    public_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    last_active_at: Optional[datetime] = None

    branding: Optional[dict] = None
    runtime_config: Optional[dict] = None
    knowledge_base: Optional[dict] = None

    model_config = {"from_attributes": True}

    @classmethod
    def from_orm_agent(cls, agent: Any) -> "AgentOut":
        """Build AgentOut from an ORM Agent, safely extracting relationships."""
        branding_fields = [
            "id", "agent_id", "agent_name", "brand_name", "logo_url",
            "avatar_url", "primary_color", "secondary_color", "background_color",
            "font_family", "welcome_message", "placeholder_text", "bubble_style",
            "dark_mode", "custom_css", "created_at", "updated_at",
        ]
        runtime_fields = [
            "id", "agent_id", "chunk_size", "chunk_overlap", "top_k",
            "temperature", "top_p", "retrieval_strategy", "embedding_model",
            "system_prompt", "max_tokens", "conversation_retention",
            "max_query_rows", "allowed_tables", "read_only",
            "created_at", "updated_at",
        ]
        kb_fields = [
            "id", "agent_id", "status", "document_count", "chunk_count",
            "total_size_bytes", "created_at", "updated_at", "last_indexed_at",
        ]

        # Safely extract basic fields
        def safe_get(obj, attr, default=None):
            try:
                return getattr(obj, attr, default)
            except Exception:
                return default

        return cls(
            id=safe_get(agent, "id"),
            user_id=safe_get(agent, "user_id"),
            name=safe_get(agent, "name"),
            slug=safe_get(agent, "slug"),
            agent_type=safe_get(agent, "agent_type"),
            status=safe_get(agent, "status"),
            description=safe_get(agent, "description"),
            provider=safe_get(agent, "provider"),
            model=safe_get(agent, "model"),
            template=safe_get(agent, "template"),
            public_url=safe_get(agent, "public_url"),
            created_at=safe_get(agent, "created_at"),
            updated_at=safe_get(agent, "updated_at"),
            last_active_at=safe_get(agent, "last_active_at"),
            branding=_orm_to_dict(safe_get(agent, "branding"), branding_fields),
            runtime_config=_orm_to_dict(safe_get(agent, "runtime_config"), runtime_fields),
            knowledge_base=_orm_to_dict(safe_get(agent, "knowledge_base"), kb_fields),
        )


class AgentListResponse(BaseModel):
    success: bool = True
    message: str = "OK"
    data: list[AgentOut]
    total: int
    offset: int
    limit: int
