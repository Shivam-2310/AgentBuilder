"""Abstract base class for all agent type plugins."""

from abc import ABC, abstractmethod
from typing import Any, AsyncIterator, Type

from pydantic import BaseModel


class AgentPlugin(ABC):
    """Every agent type (RAG, NL2SQL, etc.) must implement this interface.

    This is the core extensibility point. Adding a new agent type means:
    1. Creating a new directory under plugins/
    2. Implementing this class
    3. That's it — the registry discovers it at startup.
    """

    # ── Metadata ──────────────────────────────────────────────────────

    @property
    @abstractmethod
    def plugin_id(self) -> str:
        """Unique plugin identifier: 'rag', 'nl2sql', etc."""
        ...

    @property
    @abstractmethod
    def display_name(self) -> str:
        """Human-readable name: 'RAG Chatbot', 'NL2SQL Agent'"""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """Short description for the plugin catalog."""
        ...

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def icon(self) -> str:
        return "bot"

    # ── Configuration Schema ──────────────────────────────────────────

    @property
    @abstractmethod
    def config_schema(self) -> Type[BaseModel]:
        """Pydantic model defining plugin-specific configuration."""
        ...

    @property
    def runtime_config_defaults(self) -> dict[str, Any]:
        """Default runtime configuration values."""
        return {
            "chunk_size": 500,
            "chunk_overlap": 50,
            "top_k": 5,
            "temperature": 0.7,
            "top_p": 0.9,
            "max_tokens": 4096,
            "conversation_retention": 20,
        }

    # ── Conversational Slot Filling ───────────────────────────────────

    @abstractmethod
    async def get_intro_message(self) -> str:
        """First message the orchestrator sends when this plugin is selected."""
        ...

    @abstractmethod
    async def get_slot_questions(self, collected: dict[str, Any]) -> list[dict[str, Any]]:
        """Return the next set of questions based on what's already collected.

        Each question dict:
        {
            "field": str,          # Unique field identifier
            "question": str,       # The question to ask the user
            "type": str,           # "text" | "select" | "multi_select" | "boolean" | "file_upload"
            "options": list[str],  # For select/multi_select types
            "required": bool,
            "hint": str,           # Optional helper text
        }
        Returns an empty list when all required slots are filled.
        """
        ...

    @abstractmethod
    async def validate_slots(self, collected: dict[str, Any]) -> tuple[bool, str]:
        """Validate all collected requirements. Returns (is_valid, error_message)."""
        ...

    # ── File Upload Handling ──────────────────────────────────────────

    @property
    def accepted_file_types(self) -> list[str]:
        """MIME types this plugin accepts for file uploads."""
        return []

    async def process_uploaded_file(
        self, file_path: str, mime_type: str, agent_id: str
    ) -> dict[str, Any]:
        """Process an uploaded file. Returns processing metadata."""
        return {}

    # ── Build Pipeline ────────────────────────────────────────────────

    @abstractmethod
    def get_build_steps(self) -> list[str]:
        """Return ordered list of build step names for this plugin type.

        Each step name maps to an execute_build_step implementation.
        """
        ...

    @abstractmethod
    async def execute_build_step(
        self, step_name: str, agent: Any, context: dict[str, Any]
    ) -> dict[str, Any]:
        """Execute a single build step.

        Returns:
            {
                "log": str,           # Human-readable log output
                "metadata": dict,     # Step-specific data
                "context": dict,      # Data to pass to next steps
            }
        """
        ...

    # ── Runtime Configuration Generation ──────────────────────────────

    @abstractmethod
    async def generate_runtime_config(
        self, collected: dict[str, Any], agent: Any
    ) -> dict[str, Any]:
        """Auto-generate technical runtime config from business requirements."""
        ...

