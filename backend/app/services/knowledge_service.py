"""Knowledge base and document management service."""

import logging
from pathlib import Path
from typing import BinaryIO

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.infrastructure.document_loader.factory import DocumentLoaderFactory
from app.infrastructure.storage.factory import StorageFactory
from app.models.knowledge_base import KnowledgeBase, Document
from app.repositories.knowledge_repository import KnowledgeBaseRepository, DocumentRepository

logger = logging.getLogger(__name__)


class KnowledgeService:
    """Manages knowledge bases and document processing."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.kb_repo = KnowledgeBaseRepository(db)
        self.doc_repo = DocumentRepository(db)

    async def upload_document(
        self, agent_id: str, file: BinaryIO, filename: str, mime_type: str
    ) -> Document:
        """Upload and store a document for an agent's knowledge base."""
        # Get or create knowledge base
        kb = await self.kb_repo.get_by_agent_id(agent_id)
        if not kb:
            kb = KnowledgeBase(agent_id=agent_id, status="empty")
            self.db.add(kb)
            await self.db.flush()

        # Save file to storage
        storage = StorageFactory.create("local", base_path=settings.UPLOADS_DIR)
        stored = await storage.save(file, filename, agent_id)

        # Create document record
        doc = Document(
            knowledge_base_id=kb.id,
            filename=filename,
            original_filename=filename,
            mime_type=mime_type,
            file_size_bytes=stored.size_bytes,
            storage_path=stored.path,
            status="uploaded",
            version=1,
        )
        self.db.add(doc)

        # Update KB stats
        kb.document_count = (kb.document_count or 0) + 1
        kb.total_size_bytes = (kb.total_size_bytes or 0) + stored.size_bytes
        kb.status = "processing"

        await self.db.commit()
        await self.db.refresh(doc)

        logger.info("Document uploaded: %s for agent %s", filename, agent_id)
        return doc

    async def get_documents(self, agent_id: str) -> list[Document]:
        kb = await self.kb_repo.get_by_agent_id(agent_id)
        if not kb:
            return []
        return await self.doc_repo.get_by_kb_id(kb.id)

    async def delete_document(self, agent_id: str, document_id: str) -> None:
        doc = await self.doc_repo.get_by_id(document_id)
        if not doc:
            raise ValueError(f"Document not found: {document_id}")

        kb = await self.kb_repo.get_by_id(doc.knowledge_base_id)
        if not kb or kb.agent_id != agent_id:
            raise ValueError("Document does not belong to this agent")

        # Delete from storage
        storage = StorageFactory.create("local", base_path=settings.UPLOADS_DIR)
        await storage.delete(agent_id, doc.filename)

        # Delete from DB
        await self.doc_repo.delete(doc)

        # Update KB stats
        if kb:
            kb.document_count = max(0, (kb.document_count or 1) - 1)
            kb.total_size_bytes = max(0, (kb.total_size_bytes or doc.file_size_bytes) - doc.file_size_bytes)
            if kb.document_count == 0:
                kb.status = "empty"

        await self.db.commit()
        logger.info("Document deleted: %s from agent %s", document_id, agent_id)

    async def get_kb_stats(self, agent_id: str) -> dict:
        kb = await self.kb_repo.get_by_agent_id(agent_id)
        if not kb:
            return {"document_count": 0, "total_size_bytes": 0, "status": "empty"}

        return {
            "document_count": kb.document_count,
            "chunk_count": kb.chunk_count,
            "total_size_bytes": kb.total_size_bytes,
            "status": kb.status,
            "last_indexed_at": kb.last_indexed_at.isoformat() if kb.last_indexed_at else None,
        }
