"""Abstract base class for document loaders."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class LoadedDocument:
    """A document loaded from a file."""

    content: str
    metadata: dict[str, Any]
    chunks: list[str] | None = None


class BaseDocumentLoader(ABC):
    """Interface that all document loaders must implement.

    Each loader handles a specific file type (PDF, DOCX, TXT, CSV).
    """

    @abstractmethod
    async def load(self, file_path: str) -> LoadedDocument:
        """Load and extract text from a document file.

        Args:
            file_path: Absolute path to the document file.

        Returns:
            LoadedDocument with extracted content and metadata.
        """
        ...

    @abstractmethod
    def supported_mime_types(self) -> list[str]:
        """List of MIME types this loader supports."""
        ...
