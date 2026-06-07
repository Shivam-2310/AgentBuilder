"""Branding configuration routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.branding import BrandingUpdate, BrandingOut
from app.services.agent_service import AgentService
from app.services.branding_service import BrandingService

router = APIRouter(prefix="/agents/{agent_id}/branding", tags=["Branding"])


@router.get("")
async def get_branding(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the branding configuration for an agent."""
    agent_service = AgentService(db)
    agent = await agent_service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    service = BrandingService(db)
    branding = await service.get_branding(agent_id)
    if not branding:
        raise HTTPException(status_code=404, detail="Branding not found")

    return {
        "success": True,
        "data": BrandingOut.model_validate(branding).model_dump(),
    }


@router.put("")
async def update_branding(
    agent_id: str,
    body: BrandingUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update the branding configuration for an agent."""
    agent_service = AgentService(db)
    agent = await agent_service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    service = BrandingService(db)
    updates = body.model_dump(exclude_unset=True)
    branding = await service.update_branding(agent_id, **updates)
    return {
        "success": True,
        "data": BrandingOut.model_validate(branding).model_dump(),
    }
