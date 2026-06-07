"""Agent lifecycle state machine."""

from enum import Enum
from typing import Callable


class AgentStatus(str, Enum):
    DRAFT = "draft"
    BUILDING = "building"
    ACTIVE = "active"
    FAILED = "failed"
    DISABLED = "disabled"


# Valid transitions
VALID_TRANSITIONS: dict[AgentStatus, set[AgentStatus]] = {
    AgentStatus.DRAFT: {AgentStatus.BUILDING},
    AgentStatus.BUILDING: {AgentStatus.ACTIVE, AgentStatus.FAILED},
    AgentStatus.ACTIVE: {AgentStatus.DISABLED, AgentStatus.DRAFT},
    AgentStatus.FAILED: {AgentStatus.DRAFT},  # Edit and retry
    AgentStatus.DISABLED: {AgentStatus.ACTIVE},  # Re-enable
}


def can_transition(from_status: str, to_status: str) -> bool:
    """Check if a status transition is valid."""
    try:
        from_enum = AgentStatus(from_status)
        to_enum = AgentStatus(to_status)
        return to_enum in VALID_TRANSITIONS.get(from_enum, set())
    except ValueError:
        return False


def transition(from_status: str, to_status: str) -> str:
    """Attempt a status transition. Raises ValueError if invalid."""
    if not can_transition(from_status, to_status):
        raise ValueError(
            f"Invalid transition: {from_status} → {to_status}. "
            f"Allowed: {VALID_TRANSITIONS.get(AgentStatus(from_status), set())}"
        )
    return to_status


class LifecycleHooks:
    """Optional hooks that fire on lifecycle transitions."""

    def __init__(self) -> None:
        self._on_activate: list[Callable] = []
        self._on_disable: list[Callable] = []
        self._on_fail: list[Callable] = []

    def on_activate(self, callback: Callable) -> None:
        self._on_activate.append(callback)

    def on_disable(self, callback: Callable) -> None:
        self._on_disable.append(callback)

    def on_fail(self, callback: Callable) -> None:
        self._on_fail.append(callback)

    async def fire(self, event: str, agent_id: str) -> None:
        callbacks = {
            "activate": self._on_activate,
            "disable": self._on_disable,
            "fail": self._on_fail,
        }.get(event, [])

        for cb in callbacks:
            await cb(agent_id)
