"""Build job repository."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.build_job import BuildJob, BuildStep
from app.repositories.base import BaseRepository


class BuildJobRepository(BaseRepository[BuildJob]):
    """Data access for BuildJob entities."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, BuildJob)

    async def get_with_steps(self, job_id: str) -> BuildJob | None:
        result = await self.session.execute(
            select(BuildJob)
            .options(joinedload(BuildJob.steps))
            .where(BuildJob.id == job_id)
        )
        return result.unique().scalar_one_or_none()

    async def get_agent_jobs(self, agent_id: str, limit: int = 10) -> list[BuildJob]:
        result = await self.session.execute(
            select(BuildJob)
            .where(BuildJob.agent_id == agent_id)
            .order_by(BuildJob.created_at.desc())
            .limit(limit)
            .options(joinedload(BuildJob.steps))
        )
        return list(result.unique().scalars().all())


class BuildStepRepository(BaseRepository[BuildStep]):
    """Data access for BuildStep entities."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, BuildStep)
