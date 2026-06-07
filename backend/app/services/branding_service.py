"""Branding configuration service."""

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.branding import BrandingConfig
from app.repositories.branding_repository import BrandingRepository

logger = logging.getLogger(__name__)


class BrandingService:
    """Manages agent branding configurations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = BrandingRepository(db)

    async def get_branding(self, agent_id: str) -> BrandingConfig | None:
        return await self.repo.get_by_agent_id(agent_id)

    async def update_branding(self, agent_id: str, **kwargs: Any) -> BrandingConfig:
        branding = await self.repo.get_by_agent_id(agent_id)
        if not branding:
            raise ValueError(f"No branding config found for agent {agent_id}")

        # Ensure agent_name and brand_name are never empty
        if "agent_name" in kwargs and not kwargs["agent_name"]:
            raise ValueError("agent_name cannot be empty")
        if "brand_name" in kwargs and not kwargs["brand_name"]:
            raise ValueError("brand_name cannot be empty")

        return await self.repo.update(branding, **kwargs)
