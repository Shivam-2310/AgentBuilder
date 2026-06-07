"""Vector store factory."""

import logging
from typing import Any

from app.infrastructure.vector_store.base import BaseVectorStore
from app.infrastructure.vector_store.chroma import ChromaVectorStore

logger = logging.getLogger(__name__)

_STORE_CLASSES: dict[str, type[BaseVectorStore]] = {
    "chromadb": ChromaVectorStore,
}


class VectorStoreFactory:
    """Creates vector store instances."""

    @staticmethod
    def create(store_type: str = "chromadb", **kwargs: Any) -> BaseVectorStore:
        store_cls = _STORE_CLASSES.get(store_type)
        if store_cls is None:
            raise ValueError(
                f"Unknown vector store: '{store_type}'. "
                f"Available: {list(_STORE_CLASSES.keys())}"
            )

        logger.info("Creating vector store: %s", store_type)
        return store_cls(**kwargs)

    @staticmethod
    def register_store(name: str, store_cls: type[BaseVectorStore]) -> None:
        """Register a custom vector store."""
        _STORE_CLASSES[name] = store_cls

    @staticmethod
    def list_stores() -> list[str]:
        return list(_STORE_CLASSES.keys())
