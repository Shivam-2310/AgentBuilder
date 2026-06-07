"""Abstract base class for file storage."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO


@dataclass
class StoredFile:
    """Metadata about a stored file."""

    filename: str
    path: str
    size_bytes: int
    mime_type: str


class BaseStorage(ABC):
    """Interface that all storage backends must implement."""

    @abstractmethod
    async def save(self, file: BinaryIO, filename: str, agent_id: str) -> StoredFile:
        """Save a file for the given agent. Returns file metadata."""
        ...

    @abstractmethod
    async def get_path(self, agent_id: str, filename: str) -> Path:
        """Get the path to a stored file."""
        ...

    @abstractmethod
    async def delete(self, agent_id: str, filename: str) -> None:
        """Delete a stored file."""
        ...

    @abstractmethod
    async def list_files(self, agent_id: str) -> list[StoredFile]:
        """List all files for an agent."""
        ...

    @abstractmethod
    async def delete_all(self, agent_id: str) -> None:
        """Delete all files for an agent."""
        ...
