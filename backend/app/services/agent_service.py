"""Agent lifecycle management service."""

import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.agent_lifecycle import AgentStatus, transition
from app.domain.slug_generator import generate_slug
from app.models.agent import Agent
from app.models.branding import BrandingConfig
from app.models.runtime_config import RuntimeConfig
from app.models.knowledge_base import KnowledgeBase
from app.repositories.agent_repository import AgentRepository

logger = logging.getLogger(__name__)


class AgentService:
    """Manages the full lifecycle of agents."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = AgentRepository(db)

    async def create_agent(
        self,
        user_id: str,
        name: str,
        agent_type: str,
        description: str | None = None,
        provider: str = "deepseek",
        model: str = "deepseek-chat",
    ) -> Agent:
        """Create a new agent in draft status."""
        # Generate unique slug
        existing = await self._get_existing_slugs(user_id)
        slug = generate_slug(name, existing)

        agent = await self.repo.create(
            user_id=user_id,
            name=name,
            slug=slug,
            agent_type=agent_type,
            status=AgentStatus.DRAFT.value,
            description=description,
            provider=provider,
            model=model,
            public_url=f"/chat/{slug}",
        )

        # Create default branding
        branding = BrandingConfig(
            agent_id=agent.id,
            agent_name=name,
            brand_name=name,
        )
        self.db.add(branding)

        # Create default runtime config
        runtime = RuntimeConfig(agent_id=agent.id)
        self.db.add(runtime)

        # Create knowledge base
        kb = KnowledgeBase(agent_id=agent.id, status="empty")
        self.db.add(kb)

        await self.db.commit()
        await self.db.refresh(agent)
        logger.info("Agent created: %s (type=%s, slug=%s)", agent.id, agent_type, slug)

        # Eagerly load relationships for serialization
        agent = await self.repo.get_with_relations(agent.id)
        return agent

    async def get_agent(self, agent_id: str) -> Agent | None:
        return await self.repo.get_with_relations(agent_id)

    async def get_agent_by_slug(self, slug: str) -> Agent | None:
        agent = await self.repo.get_by_slug(slug)
        if agent:
            agent = await self.repo.get_with_relations(agent.id)
        return agent

    async def list_user_agents(
        self,
        user_id: str,
        search: str | None = None,
        agent_type: str | None = None,
        status: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[Agent], int]:
        return await self.repo.get_user_agents(
            user_id, search=search, agent_type=agent_type,
            status=status, offset=offset, limit=limit,
        )

    async def update_agent(self, agent_id: str, **kwargs: Any) -> Agent:
        agent = await self.repo.get_by_id(agent_id)
        if not agent:
            raise ValueError(f"Agent not found: {agent_id}")

        if "name" in kwargs and kwargs["name"] != agent.name:
            existing = await self._get_existing_slugs(agent.user_id)
            existing.discard(agent.slug)
            kwargs["slug"] = generate_slug(kwargs["name"], existing)
            kwargs["public_url"] = f"/agents/{kwargs['slug']}"

        return await self.repo.update(agent, **kwargs)

    async def delete_agent(self, agent_id: str) -> None:
        agent = await self.repo.get_by_id(agent_id)
        if agent:
            await self.repo.delete(agent)
            logger.info("Agent deleted: %s", agent_id)

    async def transition_status(self, agent_id: str, new_status: str) -> Agent:
        agent = await self.repo.get_by_id(agent_id)
        if not agent:
            raise ValueError(f"Agent not found: {agent_id}")

        agent.status = transition(agent.status, new_status)

        if new_status == AgentStatus.ACTIVE.value:
            agent.last_active_at = datetime.now(timezone.utc)

        await self.db.commit()
        await self.db.refresh(agent)
        logger.info("Agent %s: %s → %s", agent_id, agent.status, new_status)
        return agent

    async def clone_agent(self, agent_id: str) -> Agent:
        """Clone an existing agent with a new slug."""
        original = await self.repo.get_with_relations(agent_id)
        if not original:
            raise ValueError(f"Agent not found: {agent_id}")

        new_name = f"{original.name} (Copy)"
        existing = await self._get_existing_slugs(original.user_id)
        slug = generate_slug(new_name, existing)

        # Create clone
        clone = Agent(
            user_id=original.user_id,
            name=new_name,
            slug=slug,
            agent_type=original.agent_type,
            status=AgentStatus.DRAFT.value,
            description=original.description,
            provider=original.provider,
            model=original.model,
            public_url=f"/chat/{slug}",
        )
        self.db.add(clone)
        await self.db.flush()

        # Clone branding
        if original.branding:
            branding_data = {
                c.name: getattr(original.branding, c.name)
                for c in original.branding.__table__.columns
                if c.name not in ("id", "agent_id", "created_at", "updated_at")
            }
            branding = BrandingConfig(agent_id=clone.id, **branding_data)
            self.db.add(branding)

        # Clone runtime config
        if original.runtime_config:
            config_data = {
                c.name: getattr(original.runtime_config, c.name)
                for c in original.runtime_config.__table__.columns
                if c.name not in ("id", "agent_id", "created_at", "updated_at")
            }
            runtime = RuntimeConfig(agent_id=clone.id, **config_data)
            self.db.add(runtime)

        # New knowledge base (don't clone documents)
        kb = KnowledgeBase(agent_id=clone.id)
        self.db.add(kb)

        await self.db.commit()
        await self.db.refresh(clone)
        logger.info("Agent cloned: %s → %s", agent_id, clone.id)
        return clone

    async def _get_existing_slugs(self, user_id: str) -> set[str]:
        agents, _ = await self.repo.get_user_agents(user_id, limit=1000)
        return {a.slug for a in agents}
