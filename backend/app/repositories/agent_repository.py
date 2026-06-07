"""Agent repository."""

from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.agent import Agent
from app.repositories.base import BaseRepository


class AgentRepository(BaseRepository[Agent]):
    """Data access for Agent entities."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Agent)

    async def get_by_slug(self, slug: str) -> Agent | None:
        result = await self.session.execute(
            select(Agent).where(Agent.slug == slug)
        )
        return result.scalar_one_or_none()

    async def get_with_relations(self, agent_id: str) -> Agent | None:
        result = await self.session.execute(
            select(Agent)
            .options(
                joinedload(Agent.branding),
                joinedload(Agent.runtime_config),
                joinedload(Agent.knowledge_base),
            )
            .where(Agent.id == agent_id)
        )
        return result.unique().scalar_one_or_none()

    async def get_user_agents(
        self,
        user_id: str,
        search: str | None = None,
        agent_type: str | None = None,
        status: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[Agent], int]:
        query = select(Agent).where(Agent.user_id == user_id)

        if search:
            query = query.where(
                or_(
                    Agent.name.ilike(f"%{search}%"),
                    Agent.description.ilike(f"%{search}%"),
                )
            )
        if agent_type:
            query = query.where(Agent.agent_type == agent_type)
        if status:
            query = query.where(Agent.status == status)

        # Count
        from sqlalchemy import func as sqlfunc
        count_query = select(sqlfunc.count()).select_from(query.subquery())
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        # Paginated results
        query = query.order_by(Agent.created_at.desc()).offset(offset).limit(limit)
        result = await self.session.execute(query)
        agents = list(result.unique().scalars().all())

        return agents, total

    async def slug_exists(self, slug: str, exclude_id: str | None = None) -> bool:
        query = select(Agent).where(Agent.slug == slug)
        if exclude_id:
            query = query.where(Agent.id != exclude_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    async def get_active_agents_by_user(self, user_id: str) -> list[Agent]:
        result = await self.session.execute(
            select(Agent).where(
                Agent.user_id == user_id, Agent.status == "active"
            )
        )
        return list(result.scalars().all())
