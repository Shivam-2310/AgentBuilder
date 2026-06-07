"""Abstract base class for embedding providers."""

from abc import ABC, abstractmethod
from typing import Any


class BaseEmbeddingProvider(ABC):
    """Interface that all embedding providers must implement."""

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of texts.

        Args:
            texts: List of text strings to embed.

        Returns:
            List of embedding vectors (each a list of floats).
        """
        ...

    @abstractmethod
    async def embed_query(self, text: str) -> list[float]:
        """Generate an embedding for a single query text.

        Args:
            text: The query text to embed.

        Returns:
            An embedding vector as a list of floats.
        """
        ...

    @property
    @abstractmethod
    def dimension(self) -> int:
        """The dimensionality of embeddings produced by this provider."""
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Unique provider identifier."""
        ...
