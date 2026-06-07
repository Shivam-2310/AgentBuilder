"""Provider configuration service."""

import logging
from typing import Any

from cryptography.fernet import Fernet
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.provider import ProviderConfig, ApiKey
from app.repositories.provider_repository import ProviderRepository, ApiKeyRepository

logger = logging.getLogger(__name__)

# Encryption key derived from SECRET_KEY
def _get_cipher() -> Fernet:
    import base64
    import hashlib
    key = hashlib.sha256(settings.SECRET_KEY.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key))


class ProviderService:
    """Manages LLM provider configurations and API keys."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ProviderRepository(db)
        self.key_repo = ApiKeyRepository(db)

    async def list_providers(self, user_id: str) -> list[ProviderConfig]:
        return await self.repo.get_user_providers(user_id)

    async def add_provider(
        self,
        user_id: str,
        provider: str,
        display_name: str,
        api_key: str,
    ) -> ProviderConfig:
        # Check for existing
        existing = await self.repo.get_user_provider_by_name(user_id, provider)
        if existing:
            raise ValueError(f"Provider '{provider}' already configured")

        config = ProviderConfig(
            user_id=user_id,
            provider=provider,
            display_name=display_name,
        )
        self.db.add(config)
        await self.db.flush()

        # Encrypt and store API key
        cipher = _get_cipher()
        encrypted = cipher.encrypt(api_key.encode()).decode()

        key_entry = ApiKey(
            provider_config_id=config.id,
            key_prefix=api_key[:8] + "..." if len(api_key) > 8 else api_key[:4],
            encrypted_key=encrypted,
        )
        self.db.add(key_entry)
        await self.db.commit()
        await self.db.refresh(config)

        logger.info("Provider added: %s for user %s", provider, user_id)
        return config

    async def delete_provider(self, provider_id: str, user_id: str) -> None:
        config = await self.repo.get_by_id(provider_id)
        if not config or config.user_id != user_id:
            raise ValueError("Provider not found")

        await self.repo.delete(config)
        logger.info("Provider deleted: %s", provider_id)
