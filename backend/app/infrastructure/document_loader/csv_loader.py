"""CSV document loader."""

import csv
import logging
from io import StringIO
from pathlib import Path
from typing import Any

import aiofiles

from app.infrastructure.document_loader.base import BaseDocumentLoader, LoadedDocument

logger = logging.getLogger(__name__)


class CsvLoader(BaseDocumentLoader):
    """Loads and formats CSV content for embedding/search."""

    async def load(self, file_path: str) -> LoadedDocument:
        path = Path(file_path)

        async with aiofiles.open(path, "r", encoding="utf-8") as f:
            raw = await f.read()

        reader = csv.DictReader(StringIO(raw))
        rows = list(reader)

        # Convert each row to a readable text representation
        content_parts: list[str] = []
        for i, row in enumerate(rows):
            row_text = "; ".join(f"{k}: {v}" for k, v in row.items() if v)
            content_parts.append(f"Row {i + 1}: {row_text}")

        content = "\n".join(content_parts)

        metadata: dict[str, Any] = {
            "filename": path.name,
            "file_type": "csv",
            "rows": len(rows),
            "columns": list(rows[0].keys()) if rows else [],
        }

        logger.info("Loaded CSV '%s': %d rows, %d cols", path.name, len(rows), len(metadata["columns"]))
        return LoadedDocument(content=content, metadata=metadata)

    def supported_mime_types(self) -> list[str]:
        return ["text/csv"]
