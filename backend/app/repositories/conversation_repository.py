"""Conversation repository."""

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.repositories.base import BaseRepository


class ConversationRepository(BaseRepository[Conversation]):
    """Data access for Conversation entities."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Conversation)

    async def get_by_session(self, agent_id: str, session_id: str) -> Conversation | None:
        result = await self.session.execute(
            select(Conversation).where(
                Conversation.agent_id == agent_id,
                Conversation.session_id == session_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_agent_conversations(
        self, agent_id: str, offset: int = 0, limit: int = 20
    ) -> list[Conversation]:
        result = await self.session.execute(
            select(Conversation)
            .where(Conversation.agent_id == agent_id)
            .order_by(Conversation.last_message_at.desc().nullslast())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def increment_message_count(self, conversation_id: str) -> None:
        await self.session.execute(
            update(Conversation)
            .where(Conversation.id == conversation_id)
            .values(message_count=Conversation.message_count + 1)
        )
        await self.session.commit()
