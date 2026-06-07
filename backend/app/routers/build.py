"""Build pipeline API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.services.agent_service import AgentService
from app.services.build_service import BuildService

router = APIRouter(prefix="/agents/{agent_id}/build", tags=["Build"])


@router.post("")
async def trigger_build(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Trigger a build for an agent."""
    agent_service = AgentService(db)
    agent = await agent_service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    build_service = BuildService(db)
    job = await build_service.start_build(agent_id, triggered_by="user")

    return {
        "success": True,
        "message": "Build started",
        "build_job_id": job.id,
    }


@router.get("/jobs")
async def list_build_jobs(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List build jobs for an agent."""
    agent_service = AgentService(db)
    agent = await agent_service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    build_service = BuildService(db)
    jobs = await build_service.get_agent_builds(agent_id)

    return {
        "success": True,
        "data": [
            {
                "id": j.id,
                "status": j.status,
                "triggered_by": j.triggered_by,
                "started_at": j.started_at.isoformat() if j.started_at else None,
                "completed_at": j.completed_at.isoformat() if j.completed_at else None,
                "error_message": j.error_message,
                "created_at": j.created_at.isoformat(),
                "step_count": len(j.steps) if j.steps else 0,
            }
            for j in jobs
        ],
    }


@router.get("/jobs/{job_id}")
async def get_build_job(
    agent_id: str,
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get build job details with steps."""
    agent_service = AgentService(db)
    agent = await agent_service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    build_service = BuildService(db)
    job = await build_service.get_build_job(job_id)
    if not job or job.agent_id != agent_id:
        raise HTTPException(status_code=404, detail="Build job not found")

    return {
        "success": True,
        "data": {
            "id": job.id,
            "status": job.status,
            "triggered_by": job.triggered_by,
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "error_message": job.error_message,
            "created_at": job.created_at.isoformat(),
            "steps": [
                {
                    "id": s.id,
                    "name": s.name,
                    "display_name": s.display_name,
                    "status": s.status,
                    "order": s.order,
                    "started_at": s.started_at.isoformat() if s.started_at else None,
                    "completed_at": s.completed_at.isoformat() if s.completed_at else None,
                    "duration_ms": s.duration_ms,
                    "log": s.log,
                    "error_message": s.error_message,
                }
                for s in sorted(job.steps, key=lambda x: x.order)
            ] if job.steps else [],
        },
    }
