"""Analytics API routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.analytics_repository import AnalyticsRepository
from app.services.agent_service import AgentService

router = APIRouter(prefix="/agents/{agent_id}/analytics", tags=["Analytics"])


@router.get("/overview")
async def get_agent_overview(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get analytics overview for an agent."""
    agent_service = AgentService(db)
    agent = await agent_service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    repo = AnalyticsRepository(db)
    stats = await repo.get_agent_stats(agent_id)
    return {"success": True, "data": stats}


@router.get("/usage")
async def get_agent_usage(
    agent_id: str,
    days: int = 30,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get daily usage data for an agent."""
    agent_service = AgentService(db)
    agent = await agent_service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    repo = AnalyticsRepository(db)
    usage = await repo.get_usage_over_time(agent_id, days=days)
    return {"success": True, "data": usage}
