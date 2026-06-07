"""Embedding provider factory."""

import logging
from typing import Any

from app.infrastructure.embeddings.base import BaseEmbeddingProvider
from app.infrastructure.embeddings.local import LocalEmbeddingProvider

logger = logging.getLogger(__name__)

_PROVIDER_CLASSES: dict[str, type[BaseEmbeddingProvider]] = {
    "local": LocalEmbeddingProvider,
}


class EmbeddingFactory:
    """Creates embedding provider instances."""

    @staticmethod
    def create(provider: str = "local", **kwargs: Any) -> BaseEmbeddingProvider:
        provider_cls = _PROVIDER_CLASSES.get(provider)
        if provider_cls is None:
            raise ValueError(
                f"Unknown embedding provider: '{provider}'. "
                f"Available: {list(_PROVIDER_CLASSES.keys())}"
            )

        logger.info("Creating embedding provider: %s", provider)
        return provider_cls(**kwargs)

    @staticmethod
    def register_provider(name: str, provider_cls: type[BaseEmbeddingProvider]) -> None:
        """Register a custom embedding provider."""
        _PROVIDER_CLASSES[name] = provider_cls

    @staticmethod
    def list_providers() -> list[str]:
        return list(_PROVIDER_CLASSES.keys())
