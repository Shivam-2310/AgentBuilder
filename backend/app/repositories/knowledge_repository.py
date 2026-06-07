"""Knowledge base repository."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.knowledge_base import KnowledgeBase, Document
from app.repositories.base import BaseRepository


class KnowledgeBaseRepository(BaseRepository[KnowledgeBase]):
    """Data access for KnowledgeBase entities."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, KnowledgeBase)

    async def get_by_agent_id(self, agent_id: str) -> KnowledgeBase | None:
        result = await self.session.execute(
            select(KnowledgeBase)
            .options(joinedload(KnowledgeBase.documents))
            .where(KnowledgeBase.agent_id == agent_id)
        )
        return result.unique().scalar_one_or_none()


class DocumentRepository(BaseRepository[Document]):
    """Data access for Document entities."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Document)

    async def get_by_kb_id(
        self, knowledge_base_id: str, offset: int = 0, limit: int = 50
    ) -> list[Document]:
        result = await self.session.execute(
            select(Document)
            .where(Document.knowledge_base_id == knowledge_base_id)
            .order_by(Document.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())
