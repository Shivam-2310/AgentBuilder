"""DOCX document loader using python-docx."""

import logging
from pathlib import Path
from typing import Any

from docx import Document as DocxDocument

from app.infrastructure.document_loader.base import BaseDocumentLoader, LoadedDocument

logger = logging.getLogger(__name__)


class DocxLoader(BaseDocumentLoader):
    """Loads text content from DOCX files using python-docx."""

    async def load(self, file_path: str) -> LoadedDocument:
        path = Path(file_path)

        import asyncio

        loop = asyncio.get_running_loop()

        def _extract() -> tuple[str, int]:
            doc = DocxDocument(str(path))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            return "\n\n".join(paragraphs), len(paragraphs)

        content, paragraph_count = await loop.run_in_executor(None, _extract)

        metadata: dict[str, Any] = {
            "filename": path.name,
            "file_type": "docx",
            "paragraphs": paragraph_count,
        }

        logger.info(
            "Loaded DOCX '%s': %d paragraphs, %d chars",
            path.name,
            paragraph_count,
            len(content),
        )

        return LoadedDocument(content=content, metadata=metadata)

    def supported_mime_types(self) -> list[str]:
        return [
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ]
