"""Provider repository."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.provider import ProviderConfig, ApiKey
from app.repositories.base import BaseRepository


class ProviderRepository(BaseRepository[ProviderConfig]):
    """Data access for ProviderConfig entities."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ProviderConfig)

    async def get_user_providers(self, user_id: str) -> list[ProviderConfig]:
        result = await self.session.execute(
            select(ProviderConfig).where(ProviderConfig.user_id == user_id)
        )
        return list(result.scalars().all())

    async def get_user_provider_by_name(
        self, user_id: str, provider: str
    ) -> ProviderConfig | None:
        result = await self.session.execute(
            select(ProviderConfig).where(
                ProviderConfig.user_id == user_id,
                ProviderConfig.provider == provider,
            )
        )
        return result.scalar_one_or_none()


class ApiKeyRepository(BaseRepository[ApiKey]):
    """Data access for ApiKey entities."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ApiKey)

    async def get_by_provider_id(self, provider_config_id: str) -> ApiKey | None:
        result = await self.session.execute(
            select(ApiKey).where(ApiKey.provider_config_id == provider_config_id)
        )
        return result.scalar_one_or_none()
