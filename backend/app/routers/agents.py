"""Agent CRUD API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.agent import AgentCreate, AgentOut, AgentUpdate, AgentListResponse
from app.services.agent_service import AgentService

router = APIRouter(prefix="/agents", tags=["Agents"])


@router.get("")
async def list_agents(
    search: Optional[str] = Query(None, description="Search by name or description"),
    agent_type: Optional[str] = Query(None, alias="type", description="Filter by agent type"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status"),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List the current user's agents with search, filters, and pagination."""
    service = AgentService(db)
    agents, total = await service.list_user_agents(
        current_user.id,
        search=search,
        agent_type=agent_type,
        status=status_filter,
        offset=offset,
        limit=limit,
    )
    return {
        "success": True,
        "data": [AgentOut.from_orm_agent(a) for a in agents],
        "total": total,
        "offset": offset,
        "limit": limit,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_agent(
    body: AgentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new agent in draft status."""
    service = AgentService(db)
    agent = await service.create_agent(
        user_id=current_user.id,
        name=body.name,
        agent_type=body.agent_type,
        description=body.description,
        provider=body.provider,
        model=body.model,
    )
    return {
        "success": True,
        "message": "Agent created",
        "data": AgentOut.from_orm_agent(agent),
    }


@router.get("/{agent_id}")
async def get_agent(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get an agent by ID."""
    service = AgentService(db)
    agent = await service.get_agent(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {
        "success": True,
        "data": AgentOut.from_orm_agent(agent),
    }


@router.patch("/{agent_id}")
async def update_agent(
    agent_id: str,
    body: AgentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update an agent's metadata."""
    service = AgentService(db)
    agent = await service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    updates = body.model_dump(exclude_unset=True)
    agent = await service.update_agent(agent_id, **updates)
    return {
        "success": True,
        "data": AgentOut.from_orm_agent(agent),
    }


@router.delete("/{agent_id}")
async def delete_agent(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete an agent permanently."""
    service = AgentService(db)
    agent = await service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    await service.delete_agent(agent_id)
    return {"success": True, "message": "Agent deleted"}


@router.post("/{agent_id}/clone", status_code=status.HTTP_201_CREATED)
async def clone_agent(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Clone an existing agent."""
    service = AgentService(db)
    agent = await service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    clone = await service.clone_agent(agent_id)
    return {
        "success": True,
        "message": "Agent cloned",
        "data": AgentOut.from_orm_agent(clone),
    }


@router.post("/{agent_id}/disable")
async def disable_agent(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Disable an active agent."""
    service = AgentService(db)
    agent = await service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    try:
        await service.transition_status(agent_id, "disabled")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"success": True, "message": "Agent disabled"}


@router.post("/{agent_id}/enable")
async def enable_agent(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Re-enable a disabled agent."""
    service = AgentService(db)
    agent = await service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    try:
        await service.transition_status(agent_id, "active")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"success": True, "message": "Agent enabled"}


@router.get("/{agent_id}/export")
async def export_agent(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Export an agent's configuration as JSON."""
    from app.services.export_service import ExportService
    service = ExportService(db)
    agent = await service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    data = await service.export_agent(agent_id)
    return {"success": True, "data": data}


@router.post("/import", status_code=status.HTTP_201_CREATED)
async def import_agent(
    body: dict,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Import an agent from previously exported JSON data."""
    from app.services.export_service import ExportService
    service = ExportService(db)
    try:
        agent = await service.import_agent(current_user.id, body)
        return {
            "success": True,
            "message": "Agent imported successfully",
            "data": {"id": agent.id, "slug": agent.slug},
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
