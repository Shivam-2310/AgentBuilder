"""Abstract base class for vector stores."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class VectorDocument:
    """A document stored in a vector store."""

    id: str
    content: str
    embedding: list[float] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class VectorSearchResult:
    """A single result from a vector similarity search."""

    id: str
    content: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseVectorStore(ABC):
    """Interface that all vector stores must implement."""

    @abstractmethod
    async def add(self, documents: list[VectorDocument]) -> None:
        """Add documents to the vector store."""
        ...

    @abstractmethod
    async def search(
        self, query_embedding: list[float], top_k: int = 5, filters: dict[str, Any] | None = None
    ) -> list[VectorSearchResult]:
        """Search for similar documents by embedding."""
        ...

    @abstractmethod
    async def delete(self, ids: list[str]) -> None:
        """Delete documents by ID."""
        ...

    @abstractmethod
    async def count(self) -> int:
        """Return the total number of documents."""
        ...

    @abstractmethod
    async def clear(self) -> None:
        """Remove all documents from the store."""
        ...
