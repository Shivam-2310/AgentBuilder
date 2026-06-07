"""Local sentence-transformers embedding provider."""

import logging
from typing import Any

from sentence_transformers import SentenceTransformer

from app.infrastructure.embeddings.base import BaseEmbeddingProvider

logger = logging.getLogger(__name__)

# Cache the model globally so it's loaded once
_MODEL_CACHE: dict[str, SentenceTransformer] = {}


class LocalEmbeddingProvider(BaseEmbeddingProvider):
    """Local embedding provider using sentence-transformers.

    Uses all-MiniLM-L6-v2 by default (384 dimensions, ~80MB).
    """

    DEFAULT_MODEL = "all-MiniLM-L6-v2"

    def __init__(self, model_name: str | None = None, **kwargs: Any) -> None:
        self._model_name = model_name or self.DEFAULT_MODEL
        self._model: SentenceTransformer | None = None

    @property
    def provider_name(self) -> str:
        return "local"

    @property
    def dimension(self) -> int:
        return self.model.get_sentence_embedding_dimension()

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            if self._model_name in _MODEL_CACHE:
                self._model = _MODEL_CACHE[self._model_name]
            else:
                logger.info("Loading embedding model: %s", self._model_name)
                self._model = SentenceTransformer(self._model_name)
                _MODEL_CACHE[self._model_name] = self._model
                logger.info(
                    "Embedding model loaded: %s (dim=%d)",
                    self._model_name,
                    self._model.get_sentence_embedding_dimension(),
                )
        return self._model

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of texts.

        Note: sentence-transformers encode is synchronous, but we run it
        in the default executor to avoid blocking the event loop.
        """
        import asyncio

        loop = asyncio.get_running_loop()
        embeddings = await loop.run_in_executor(
            None,
            lambda: self.model.encode(
                texts,
                show_progress_bar=False,
                convert_to_numpy=True,
            ),
        )
        return embeddings.tolist()

    async def embed_query(self, text: str) -> list[float]:
        """Generate an embedding for a single query text."""
        embeddings = await self.embed([text])
        return embeddings[0]
