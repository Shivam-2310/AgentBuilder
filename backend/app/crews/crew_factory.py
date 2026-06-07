"""Crew factory — creates appropriate crew instances from agent configuration."""

import logging
from typing import Any

from app.crews.base_rag import BaseRAGCrew
from app.crews.base_nl2sql import BaseNL2SQLCrew

logger = logging.getLogger(__name__)

_CREW_MAP = {
    "rag": BaseRAGCrew,
    "nl2sql": BaseNL2SQLCrew,
}


class CrewFactory:
    """Creates CrewAI crew instances based on agent type."""

    @staticmethod
    def create(
        agent_type: str,
        agent_config: dict[str, Any],
        runtime_config: dict[str, Any],
        **kwargs: Any,
    ):
        """Create a crew instance for the given agent type.

        Args:
            agent_type: The plugin ID ('rag', 'nl2sql', etc.)
            agent_config: Agent-level configuration (provider, model, etc.)
            runtime_config: Runtime settings (temperature, top_k, etc.)
            **kwargs: Additional type-specific arguments (vector_store, db_path, etc.)

        Returns:
            A BaseCrew subclass instance.
        """
        crew_cls = _CREW_MAP.get(agent_type)
        if crew_cls is None:
            raise ValueError(
                f"No crew registered for agent type: '{agent_type}'. "
                f"Available: {list(_CREW_MAP.keys())}"
            )

        logger.info("Creating crew for agent type: %s", agent_type)
        return crew_cls(agent_config=agent_config, runtime_config=runtime_config, **kwargs)

    @staticmethod
    def register_crew(agent_type: str, crew_cls: type) -> None:
        """Register a custom crew class for an agent type."""
        _CREW_MAP[agent_type] = crew_cls
        logger.info("Registered crew for agent type: %s", agent_type)
