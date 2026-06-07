"""ChromaDB vector store implementation."""

import logging
import uuid
from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.infrastructure.vector_store.base import (
    BaseVectorStore,
    VectorDocument,
    VectorSearchResult,
)

logger = logging.getLogger(__name__)


class ChromaVectorStore(BaseVectorStore):
    """ChromaDB-backed vector store with per-agent collection isolation."""

    def __init__(self, agent_id: str, persist_directory: str | Path) -> None:
        self.agent_id = agent_id
        self.collection_name = f"agent_{agent_id}"
        persist_path = str(Path(persist_directory) / agent_id)

        self._client = chromadb.PersistentClient(
            path=persist_path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"agent_id": agent_id},
        )
        logger.info(
            "ChromaDB collection '%s' initialized at %s",
            self.collection_name,
            persist_path,
        )

    async def add(self, documents: list[VectorDocument]) -> None:
        if not documents:
            return

        ids = [doc.id or str(uuid.uuid4()) for doc in documents]
        contents = [doc.content for doc in documents]
        embeddings = [doc.embedding for doc in documents if doc.embedding is not None]
        metadatas = [doc.metadata for doc in documents]

        # ChromaDB requires embeddings or uses its own embedding function
        if embeddings and len(embeddings) == len(documents):
            self._collection.add(
                ids=ids,
                documents=contents,
                embeddings=embeddings,
                metadatas=metadatas,
            )
        else:
            # Fallback: let ChromaDB use its default embedding function
            self._collection.add(
                ids=ids,
                documents=contents,
                metadatas=metadatas,
            )

        logger.debug("Added %d documents to collection '%s'", len(documents), self.collection_name)

    async def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> list[VectorSearchResult]:
        where_filter = None
        if filters:
            where_filter = filters

        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        search_results: list[VectorSearchResult] = []
        if results["ids"] and results["ids"][0]:
            for i, doc_id in enumerate(results["ids"][0]):
                search_results.append(
                    VectorSearchResult(
                        id=doc_id,
                        content=results["documents"][0][i] if results["documents"] else "",
                        score=1.0 - results["distances"][0][i] if results["distances"] else 0.0,
                        metadata=results["metadatas"][0][i] if results["metadatas"] else {},
                    )
                )

        return search_results

    async def delete(self, ids: list[str]) -> None:
        if ids:
            self._collection.delete(ids=ids)
            logger.debug("Deleted %d documents from '%s'", len(ids), self.collection_name)

    async def count(self) -> int:
        return self._collection.count()

    async def clear(self) -> None:
        self._client.delete_collection(self.collection_name)
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"agent_id": self.agent_id},
        )
        logger.info("Cleared collection '%s'", self.collection_name)
