"""Local filesystem storage implementation."""

import logging
import shutil
from pathlib import Path
from typing import BinaryIO

import aiofiles
import aiofiles.os

from app.infrastructure.storage.base import BaseStorage, StoredFile

logger = logging.getLogger(__name__)


class LocalStorage(BaseStorage):
    """Local filesystem storage organized by agent ID."""

    def __init__(self, base_path: str | Path) -> None:
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _agent_dir(self, agent_id: str) -> Path:
        return self.base_path / agent_id

    async def save(self, file: BinaryIO, filename: str, agent_id: str) -> StoredFile:
        agent_dir = self._agent_dir(agent_id)
        agent_dir.mkdir(parents=True, exist_ok=True)

        dest_path = agent_dir / filename
        content = file.read()

        async with aiofiles.open(dest_path, "wb") as f:
            await f.write(content)

        file_size = len(content)
        mime_type = self._guess_mime_type(filename)

        logger.info("Saved file: %s (%d bytes) for agent %s", filename, file_size, agent_id)

        return StoredFile(
            filename=filename,
            path=str(dest_path.relative_to(self.base_path)),
            size_bytes=file_size,
            mime_type=mime_type,
        )

    async def get_path(self, agent_id: str, filename: str) -> Path:
        return self._agent_dir(agent_id) / filename

    async def delete(self, agent_id: str, filename: str) -> None:
        file_path = self._agent_dir(agent_id) / filename
        if await aiofiles.os.path.exists(file_path):
            await aiofiles.os.remove(file_path)
            logger.info("Deleted file: %s for agent %s", filename, agent_id)

    async def list_files(self, agent_id: str) -> list[StoredFile]:
        agent_dir = self._agent_dir(agent_id)
        if not agent_dir.exists():
            return []

        files: list[StoredFile] = []
        for entry in agent_dir.iterdir():
            if entry.is_file():
                files.append(
                    StoredFile(
                        filename=entry.name,
                        path=str(entry.relative_to(self.base_path)),
                        size_bytes=entry.stat().st_size,
                        mime_type=self._guess_mime_type(entry.name),
                    )
                )
        return files

    async def delete_all(self, agent_id: str) -> None:
        agent_dir = self._agent_dir(agent_id)
        if agent_dir.exists():
            shutil.rmtree(agent_dir)
            logger.info("Deleted all files for agent %s", agent_id)

    @staticmethod
    def _guess_mime_type(filename: str) -> str:
        ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
        mime_map = {
            "pdf": "application/pdf",
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "txt": "text/plain",
            "csv": "text/csv",
            "db": "application/x-sqlite3",
            "sqlite": "application/x-sqlite3",
            "md": "text/markdown",
            "json": "application/json",
        }
        return mime_map.get(ext, "application/octet-stream")
