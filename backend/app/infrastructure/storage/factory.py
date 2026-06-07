"""Storage factory."""

import logging
from typing import Any

from app.infrastructure.storage.base import BaseStorage
from app.infrastructure.storage.local import LocalStorage

logger = logging.getLogger(__name__)

_STORE_CLASSES: dict[str, type[BaseStorage]] = {
    "local": LocalStorage,
}


class StorageFactory:
    """Creates storage backend instances."""

    @staticmethod
    def create(store_type: str = "local", **kwargs: Any) -> BaseStorage:
        store_cls = _STORE_CLASSES.get(store_type)
        if store_cls is None:
            raise ValueError(
                f"Unknown storage backend: '{store_type}'. "
                f"Available: {list(_STORE_CLASSES.keys())}"
            )

        logger.info("Creating storage backend: %s", store_type)
        return store_cls(**kwargs)
