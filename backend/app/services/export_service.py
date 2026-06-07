"""Agent export/import service."""

import json
import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent import Agent
from app.repositories.agent_repository import AgentRepository

logger = logging.getLogger(__name__)


class ExportService:
    """Handles agent export, import, and cloning."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = AgentRepository(db)

    async def export_agent(self, agent_id: str) -> dict[str, Any]:
        """Export an agent's full configuration as a JSON-serializable dict."""
        agent = await self.repo.get_with_relations(agent_id)
        if not agent:
            raise ValueError(f"Agent not found: {agent_id}")

        export_data = {
            "version": "1.0",
            "agent": {
                "name": agent.name,
                "agent_type": agent.agent_type,
                "description": agent.description,
                "provider": agent.provider,
                "model": agent.model,
                "template": agent.template,
            },
            "branding": {},
            "runtime_config": {},
        }

        if agent.branding:
            export_data["branding"] = {
                "agent_name": agent.branding.agent_name,
                "brand_name": agent.branding.brand_name,
                "logo_url": agent.branding.logo_url,
                "avatar_url": agent.branding.avatar_url,
                "primary_color": agent.branding.primary_color,
                "secondary_color": agent.branding.secondary_color,
                "background_color": agent.branding.background_color,
                "font_family": agent.branding.font_family,
                "welcome_message": agent.branding.welcome_message,
                "placeholder_text": agent.branding.placeholder_text,
                "bubble_style": agent.branding.bubble_style,
                "dark_mode": agent.branding.dark_mode,
                "custom_css": agent.branding.custom_css,
            }

        if agent.runtime_config:
            export_data["runtime_config"] = {
                "chunk_size": agent.runtime_config.chunk_size,
                "chunk_overlap": agent.runtime_config.chunk_overlap,
                "top_k": agent.runtime_config.top_k,
                "temperature": agent.runtime_config.temperature,
                "top_p": agent.runtime_config.top_p,
                "retrieval_strategy": agent.runtime_config.retrieval_strategy,
                "embedding_model": agent.runtime_config.embedding_model,
                "system_prompt": agent.runtime_config.system_prompt,
                "max_tokens": agent.runtime_config.max_tokens,
                "conversation_retention": agent.runtime_config.conversation_retention,
            }

        return export_data

    async def import_agent(self, user_id: str, data: dict[str, Any]) -> Agent:
        """Import an agent from exported JSON data."""
        from app.domain.agent_lifecycle import AgentStatus
        from app.domain.slug_generator import generate_slug
        from app.models.branding import BrandingConfig
        from app.models.runtime_config import RuntimeConfig
        from app.models.knowledge_base import KnowledgeBase

        agent_data = data.get("agent", {})
        if not agent_data.get("name") or not agent_data.get("agent_type"):
            raise ValueError("Invalid import data: missing name or agent_type")

        # Generate unique slug
        existing = await self._get_user_slugs(user_id)
        slug = generate_slug(agent_data["name"], existing)

        # Create agent
        agent = Agent(
            user_id=user_id,
            name=agent_data.get("name", "Imported Agent"),
            slug=slug,
            agent_type=agent_data.get("agent_type", "rag"),
            status=AgentStatus.DRAFT.value,
            description=agent_data.get("description"),
            provider=agent_data.get("provider", "deepseek"),
            model=agent_data.get("model", "deepseek-chat"),
            template=agent_data.get("template", "minimal"),
            public_url=f"/chat/{slug}",
        )
        self.db.add(agent)
        await self.db.flush()

        # Import branding
        branding_data = data.get("branding", {})
        branding = BrandingConfig(
            agent_id=agent.id,
            agent_name=branding_data.get("agent_name", agent.name),
            brand_name=branding_data.get("brand_name", agent.name),
            logo_url=branding_data.get("logo_url"),
            avatar_url=branding_data.get("avatar_url"),
            primary_color=branding_data.get("primary_color", "#6366f1"),
            secondary_color=branding_data.get("secondary_color", "#818cf8"),
            background_color=branding_data.get("background_color", "#f8fafc"),
            font_family=branding_data.get("font_family", "inter"),
            welcome_message=branding_data.get("welcome_message", "Hello! How can I help you?"),
            placeholder_text=branding_data.get("placeholder_text", "Type your message..."),
            bubble_style=branding_data.get("bubble_style", "rounded"),
            dark_mode=branding_data.get("dark_mode", False),
            custom_css=branding_data.get("custom_css"),
        )
        self.db.add(branding)

        # Import runtime config
        runtime_data = data.get("runtime_config", {})
        runtime = RuntimeConfig(
            agent_id=agent.id,
            chunk_size=runtime_data.get("chunk_size", 500),
            chunk_overlap=runtime_data.get("chunk_overlap", 50),
            top_k=runtime_data.get("top_k", 5),
            temperature=runtime_data.get("temperature", 0.7),
            top_p=runtime_data.get("top_p", 0.9),
            retrieval_strategy=runtime_data.get("retrieval_strategy", "semantic"),
            embedding_model=runtime_data.get("embedding_model", "all-MiniLM-L6-v2"),
            system_prompt=runtime_data.get("system_prompt"),
            max_tokens=runtime_data.get("max_tokens", 4096),
            conversation_retention=runtime_data.get("conversation_retention", 20),
        )
        self.db.add(runtime)

        # Create empty knowledge base
        kb = KnowledgeBase(agent_id=agent.id)
        self.db.add(kb)

        await self.db.commit()
        await self.db.refresh(agent)
        logger.info("Agent imported: %s (type=%s) for user %s", agent.id, agent.agent_type, user_id)
        return agent

    async def _get_user_slugs(self, user_id: str) -> set[str]:
        agents, _ = await self.repo.get_user_agents(user_id, limit=1000)
        return {a.slug for a in agents}
