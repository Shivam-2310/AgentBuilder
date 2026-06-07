"""TXT document loader."""

import logging
from pathlib import Path
from typing import Any

import aiofiles

from app.infrastructure.document_loader.base import BaseDocumentLoader, LoadedDocument

logger = logging.getLogger(__name__)


class TxtLoader(BaseDocumentLoader):
    """Loads text content from plain text files."""

    async def load(self, file_path: str) -> LoadedDocument:
        path = Path(file_path)

        async with aiofiles.open(path, "r", encoding="utf-8") as f:
            content = await f.read()

        metadata: dict[str, Any] = {
            "filename": path.name,
            "file_type": "txt",
            "lines": content.count("\n") + 1,
        }

        logger.info("Loaded TXT '%s': %d chars", path.name, len(content))
        return LoadedDocument(content=content, metadata=metadata)

    def supported_mime_types(self) -> list[str]:
        return ["text/plain"]
