"""Analytics repository."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import AnalyticsEvent
from app.repositories.base import BaseRepository


class AnalyticsRepository(BaseRepository[AnalyticsEvent]):
    """Data access for AnalyticsEvent entities."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, AnalyticsEvent)

    async def get_agent_stats(self, agent_id: str) -> dict:
        """Get aggregated stats for an agent."""
        # Total conversations
        conv_result = await self.session.execute(
            select(func.count(func.distinct(AnalyticsEvent.conversation_id)))
            .where(
                AnalyticsEvent.agent_id == agent_id,
                AnalyticsEvent.conversation_id.isnot(None),
            )
        )
        total_conversations = conv_result.scalar() or 0

        # Total messages
        msg_result = await self.session.execute(
            select(func.count())
            .where(
                AnalyticsEvent.agent_id == agent_id,
                AnalyticsEvent.event_type == "message_sent",
            )
        )
        total_messages = msg_result.scalar() or 0

        # Total tokens
        token_result = await self.session.execute(
            select(
                func.sum(AnalyticsEvent.tokens_in),
                func.sum(AnalyticsEvent.tokens_out),
            ).where(AnalyticsEvent.agent_id == agent_id)
        )
        tokens = token_result.one_or_none()
        total_tokens_in = tokens[0] or 0 if tokens else 0
        total_tokens_out = tokens[1] or 0 if tokens else 0

        # Average response time
        latency_result = await self.session.execute(
            select(func.avg(AnalyticsEvent.duration_ms))
            .where(
                AnalyticsEvent.agent_id == agent_id,
                AnalyticsEvent.duration_ms.isnot(None),
            )
        )
        avg_latency = latency_result.scalar()

        # Error count
        error_result = await self.session.execute(
            select(func.count())
            .where(
                AnalyticsEvent.agent_id == agent_id,
                AnalyticsEvent.event_type == "error",
            )
        )
        error_count = error_result.scalar() or 0

        return {
            "total_conversations": total_conversations,
            "total_messages": total_messages,
            "total_tokens_in": total_tokens_in,
            "total_tokens_out": total_tokens_out,
            "avg_response_ms": round(avg_latency, 2) if avg_latency else None,
            "error_count": error_count,
        }

    async def get_usage_over_time(
        self, agent_id: str, days: int = 30
    ) -> list[dict]:
        """Get daily usage counts for the last N days."""
        result = await self.session.execute(
            select(
                func.date(AnalyticsEvent.created_at).label("day"),
                func.count().label("count"),
            )
            .where(
                AnalyticsEvent.agent_id == agent_id,
                AnalyticsEvent.event_type == "message_sent",
                AnalyticsEvent.created_at >= func.date("now", f"-{days} days"),
            )
            .group_by(func.date(AnalyticsEvent.created_at))
            .order_by(func.date(AnalyticsEvent.created_at))
        )
        return [{"date": str(row[0]), "count": row[1]} for row in result.all()]

    async def get_global_user_stats(self, user_id: str) -> dict:
        """Get aggregated stats across all user's agents."""
        result = await self.session.execute(
            select(
                func.count(func.distinct(AnalyticsEvent.agent_id)),
                func.count().filter(AnalyticsEvent.event_type == "message_sent"),
                func.sum(AnalyticsEvent.tokens_in),
                func.sum(AnalyticsEvent.tokens_out),
            ).where(
                AnalyticsEvent.agent.has(user_id=user_id)
            )
        )
        row = result.one_or_none()
        if row:
            return {
                "total_agents": row[0] or 0,
                "total_messages": row[1] or 0,
                "total_tokens_in": row[2] or 0,
                "total_tokens_out": row[3] or 0,
            }
        return {
            "total_agents": 0,
            "total_messages": 0,
            "total_tokens_in": 0,
            "total_tokens_out": 0,
        }
