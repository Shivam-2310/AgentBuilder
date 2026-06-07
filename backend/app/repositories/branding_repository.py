"""Branding repository."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.branding import BrandingConfig
from app.repositories.base import BaseRepository


class BrandingRepository(BaseRepository[BrandingConfig]):
    """Data access for BrandingConfig entities."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, BrandingConfig)

    async def get_by_agent_id(self, agent_id: str) -> BrandingConfig | None:
        result = await self.session.execute(
            select(BrandingConfig).where(BrandingConfig.agent_id == agent_id)
        )
        return result.scalar_one_or_none()
