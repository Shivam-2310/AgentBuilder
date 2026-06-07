"""PDF document loader using pdfplumber."""

import logging
from pathlib import Path
from typing import Any

import pdfplumber

from app.infrastructure.document_loader.base import BaseDocumentLoader, LoadedDocument

logger = logging.getLogger(__name__)


class PDFLoader(BaseDocumentLoader):
    """Loads text content from PDF files using pdfplumber."""

    async def load(self, file_path: str) -> LoadedDocument:
        path = Path(file_path)
        content_parts: list[str] = []
        metadata: dict[str, Any] = {
            "filename": path.name,
            "file_type": "pdf",
            "pages": 0,
        }

        # pdfplumber is synchronous; run in thread
        import asyncio

        loop = asyncio.get_running_loop()

        def _extract() -> tuple[list[str], int]:
            parts: list[str] = []
            with pdfplumber.open(str(path)) as pdf:
                num_pages = len(pdf.pages)
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        parts.append(text)
            return parts, num_pages

        parts, num_pages = await loop.run_in_executor(None, _extract)
        content_parts.extend(parts)
        metadata["pages"] = num_pages

        full_content = "\n\n".join(content_parts)
        logger.info("Loaded PDF '%s': %d pages, %d chars", path.name, num_pages, len(full_content))

        return LoadedDocument(content=full_content, metadata=metadata)

    def supported_mime_types(self) -> list[str]:
        return ["application/pdf"]
