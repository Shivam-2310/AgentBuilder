"""Abstract base class for LLM providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, AsyncIterator


@dataclass
class LLMResponse:
    """Normalized response from any LLM provider."""
    content: str
    model: str
    tokens_in: int = 0
    tokens_out: int = 0
    finish_reason: str = "stop"


class BaseLLMProvider(ABC):
    """Interface that all LLM providers must implement."""

    def __init__(self, api_key: str, model: str, **kwargs: Any) -> None:
        self.api_key = api_key
        self.model = model
        self.kwargs = kwargs

    @abstractmethod
    async def generate(self, messages: list[dict[str, str]], **kwargs: Any) -> LLMResponse:
        """Generate a completion for the given messages."""
        ...

    @abstractmethod
    async def stream(self, messages: list[dict[str, str]], **kwargs: Any) -> AsyncIterator[str]:
        """Stream a completion token-by-token."""
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Unique provider identifier."""
        ...
