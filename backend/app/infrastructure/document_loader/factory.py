"""Document loader factory — routes to the correct loader by MIME type."""

import logging
from typing import Any

from app.infrastructure.document_loader.base import BaseDocumentLoader
from app.infrastructure.document_loader.pdf import PDFLoader
from app.infrastructure.document_loader.docx_loader import DocxLoader
from app.infrastructure.document_loader.txt import TxtLoader
from app.infrastructure.document_loader.csv_loader import CsvLoader

logger = logging.getLogger(__name__)

# Auto-register built-in loaders
_BUILTIN_LOADERS: list[BaseDocumentLoader] = [
    PDFLoader(),
    DocxLoader(),
    TxtLoader(),
    CsvLoader(),
]

_mime_registry: dict[str, BaseDocumentLoader] = {}
for loader in _BUILTIN_LOADERS:
    for mime_type in loader.supported_mime_types():
        _mime_registry[mime_type] = loader


class DocumentLoaderFactory:
    """Factory that routes documents to the correct loader based on MIME type."""

    @staticmethod
    def get_loader(mime_type: str) -> BaseDocumentLoader:
        """Get the appropriate loader for a given MIME type."""
        loader = _mime_registry.get(mime_type)
        if loader is None:
            raise ValueError(
                f"No document loader registered for MIME type: '{mime_type}'. "
                f"Supported types: {list(_mime_registry.keys())}"
            )
        return loader

    @staticmethod
    def register_loader(loader: BaseDocumentLoader) -> None:
        """Register a custom document loader."""
        for mime_type in loader.supported_mime_types():
            _mime_registry[mime_type] = loader
            logger.info("Registered document loader for: %s", mime_type)

    @staticmethod
    def list_supported_types() -> list[str]:
        return list(_mime_registry.keys())
