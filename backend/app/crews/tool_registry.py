"""Tool registry — manages CrewAI tool registration."""

import logging
from typing import Any, Callable

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Central registry for CrewAI tools.

    Tools are callable functions decorated with @tool from crewai.
    They can be registered here and retrieved by name for any crew.
    """

    _tools: dict[str, Callable] = {}

    @classmethod
    def register(cls, name: str, tool_fn: Callable) -> None:
        """Register a tool function."""
        cls._tools[name] = tool_fn
        logger.info("Registered tool: %s", name)

    @classmethod
    def get(cls, name: str) -> Callable:
        """Get a registered tool by name."""
        if name not in cls._tools:
            raise KeyError(f"Tool not found: '{name}'. Available: {list(cls._tools.keys())}")
        return cls._tools[name]

    @classmethod
    def list_all(cls) -> list[str]:
        """List all registered tool names."""
        return list(cls._tools.keys())
