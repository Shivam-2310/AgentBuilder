"""Build pipeline orchestration service."""

import asyncio
import json
import logging
import traceback
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.database import async_session
from app.domain.agent_lifecycle import AgentStatus, transition
from app.models.agent import Agent
from app.models.build_job import BuildJob, BuildStep
from app.plugins.registry import PluginRegistry
from app.repositories.agent_repository import AgentRepository
from app.repositories.build_repository import BuildJobRepository

logger = logging.getLogger(__name__)

# Track background build tasks so they don't get garbage-collected
_background_tasks: set[asyncio.Task] = set()


class BuildService:
    """Orchestrates the execution of build pipelines for agents."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.agent_repo = AgentRepository(db)
        self.build_repo = BuildJobRepository(db)

    async def start_build(self, agent_id: str, triggered_by: str = "user") -> BuildJob:
        """Start a new build for an agent."""
        agent = await self.agent_repo.get_by_id(agent_id)
        if not agent:
            raise ValueError(f"Agent not found: {agent_id}")

        # Transition to building
        agent.status = transition(agent.status, AgentStatus.BUILDING.value)
        agent.last_active_at = datetime.now(timezone.utc)

        # Create build job
        build_job = BuildJob(
            agent_id=agent_id,
            status="running",
            triggered_by=triggered_by,
            started_at=datetime.now(timezone.utc),
        )
        self.db.add(build_job)
        await self.db.flush()

        # Get plugin and steps
        plugin = PluginRegistry.get(agent.agent_type)
        step_names = plugin.get_build_steps()

        for i, name in enumerate(step_names):
            step = BuildStep(
                build_job_id=build_job.id,
                name=name,
                display_name=name.replace("_", " ").title(),
                order=i,
                status="pending",
            )
            self.db.add(step)

        await self.db.commit()

        # Schedule pipeline execution as a background task with its OWN session
        task = asyncio.create_task(
            self._execute_pipeline(build_job.id, agent_id, agent.agent_type)
        )
        _background_tasks.add(task)
        task.add_done_callback(_background_tasks.discard)

        return build_job

    @staticmethod
    async def _execute_pipeline(job_id: str, agent_id: str, agent_type: str) -> None:
        """Execute all build steps sequentially in an independent DB session."""
        # Create a fresh session for the background task — NOT the request-scoped one
        async with async_session() as db:
            build_repo = BuildJobRepository(db)
            agent_repo = AgentRepository(db)
            plugin = PluginRegistry.get(agent_type)

            build_job = await build_repo.get_with_steps(job_id)
            if not build_job:
                logger.error("Build job not found: %s", job_id)
                return

            agent = await agent_repo.get_by_id(agent_id)
            if not agent:
                logger.error("Agent not found: %s", agent_id)
                return

            context: dict[str, Any] = {"collected": {}}

            for step in sorted(build_job.steps, key=lambda s: s.order):
                step.status = "running"
                step.started_at = datetime.now(timezone.utc)
                await db.commit()

                try:
                    result = await plugin.execute_build_step(step.name, agent, context)

                    step.status = "completed"
                    step.log = result.get("log", "")
                    step.metadata_json = json.dumps(result.get("metadata", {}))
                    context.update(result.get("context", {}))

                except Exception as e:
                    step.status = "failed"
                    step.error_message = str(e)
                    step.log = traceback.format_exc()
                    build_job.status = "failed"
                    build_job.error_message = str(e)

                    # Mark agent as failed
                    agent.status = AgentStatus.FAILED.value
                    await db.commit()
                    logger.error(
                        "Build step '%s' failed for agent %s: %s",
                        step.name, agent_id, e
                    )
                    return

                finally:
                    step.completed_at = datetime.now(timezone.utc)
                    if step.started_at:
                        step.duration_ms = int(
                            (step.completed_at - step.started_at).total_seconds() * 1000
                        )
                    await db.commit()

            # ── All steps completed successfully ──
            build_job.status = "completed"
            build_job.completed_at = datetime.now(timezone.utc)

            # Activate the agent
            agent.status = AgentStatus.ACTIVE.value
            agent.last_active_at = datetime.now(timezone.utc)

            await db.commit()
            logger.info("Build completed successfully for agent %s — agent activated", agent_id)

    async def get_build_job(self, job_id: str) -> BuildJob | None:
        return await self.build_repo.get_with_steps(job_id)

    async def get_agent_builds(self, agent_id: str, limit: int = 10) -> list[BuildJob]:
        return await self.build_repo.get_agent_jobs(agent_id, limit)
