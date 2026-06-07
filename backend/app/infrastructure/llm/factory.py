"""LLM provider factory — creates provider instances from configuration."""

import logging
from typing import Any

from app.config import settings
from app.infrastructure.llm.base import BaseLLMProvider
from app.infrastructure.llm.deepseek import DeepSeekProvider
from app.infrastructure.llm.openai import OpenAIProvider

logger = logging.getLogger(__name__)

_PROVIDER_CLASSES: dict[str, type[BaseLLMProvider]] = {
    "deepseek": DeepSeekProvider,
    "openai": OpenAIProvider,
}


def _get_api_key(provider: str, user_api_key: str | None = None) -> str:
    """Resolve API key: user-provided overrides platform default."""
    if user_api_key:
        return user_api_key

    env_key_map = {
        "deepseek": settings.DEEPSEEK_API_KEY,
        "openai": settings.OPENAI_API_KEY,
    }
    key = env_key_map.get(provider)
    if not key:
        raise ValueError(
            f"No API key configured for provider '{provider}'. "
            f"Set the environment variable or provide a key via the dashboard."
        )
    return key


class LLMFactory:
    """Creates LLM provider instances based on configuration."""

    @staticmethod
    def create(
        provider: str,
        model: str | None = None,
        api_key: str | None = None,
        **kwargs: Any,
    ) -> BaseLLMProvider:
        provider_cls = _PROVIDER_CLASSES.get(provider)
        if provider_cls is None:
            raise ValueError(
                f"Unknown LLM provider: '{provider}'. "
                f"Available providers: {list(_PROVIDER_CLASSES.keys())}"
            )

        resolved_key = _get_api_key(provider, api_key)

        default_models = {
            "deepseek": "deepseek-chat",
            "openai": "gpt-4o",
        }
        resolved_model = model or default_models.get(provider, "gpt-4o")

        logger.info("Creating LLM provider: %s (model=%s)", provider, resolved_model)
        return provider_cls(api_key=resolved_key, model=resolved_model, **kwargs)

    @staticmethod
    def register_provider(name: str, provider_cls: type[BaseLLMProvider]) -> None:
        """Register a custom LLM provider at runtime."""
        _PROVIDER_CLASSES[name] = provider_cls
        logger.info("Registered LLM provider: %s", name)

    @staticmethod
    def list_providers() -> list[str]:
        """List all registered provider names."""
        return list(_PROVIDER_CLASSES.keys())
