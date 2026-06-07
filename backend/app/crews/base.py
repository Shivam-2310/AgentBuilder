"""Base CrewAI crew template — provides common setup for all agent types."""

import logging
import os
from typing import Any

from crewai import Agent as CrewAIAgent
from crewai import Crew, LLM, Process, Task

logger = logging.getLogger(__name__)

# Provider → (base_url, crewai_provider) mapping for OpenAI-compatible APIs
_PROVIDER_CONFIG = {
    "deepseek": {
        "base_url": "https://api.deepseek.com/v1",
        "provider": "openai",  # DeepSeek is OpenAI-compatible
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "provider": "openai",
    },
}


def _resolve_api_key(provider: str, api_key: str | None = None) -> str:
    """Resolve API key for a provider."""
    if api_key:
        return api_key
    env_keys = {
        "deepseek": "DEEPSEEK_API_KEY",
        "openai": "OPENAI_API_KEY",
    }
    env_var = env_keys.get(provider)
    if env_var:
        key = os.environ.get(env_var, "")
        if key:
            return key
    raise ValueError(
        f"No API key configured for provider '{provider}'. "
        f"Set the environment variable or pass api_key."
    )


class BaseCrew:
    """Base CrewAI crew template.

    Provides common setup: CrewAI-compatible LLM initialization,
    agent/task/crew factory methods, tool registration, error handling,
    and logging.

    Subclasses for specific agent types (RAG, NL2SQL, etc.) extend this.
    """

    def __init__(
        self,
        agent_config: dict[str, Any],
        runtime_config: dict[str, Any],
        api_key: str | None = None,
    ) -> None:
        self.agent_config = agent_config
        self.runtime_config = runtime_config
        self._llm: LLM | None = None
        self._tools: list[Any] = []
        self._api_key = api_key

    @property
    def llm(self) -> LLM:
        """Lazy-load a CrewAI-compatible LLM instance.

        Uses CrewAI's native LLM class with OpenAI-compatible API config.
        Supports DeepSeek (via OpenAI-compat), OpenAI, and future providers.
        """
        if self._llm is None:
            provider = self.agent_config.get("provider", "deepseek")
            model = self.agent_config.get("model", "deepseek-chat")
            temperature = self.runtime_config.get("temperature", 0.7)

            config = _PROVIDER_CONFIG.get(provider, _PROVIDER_CONFIG["deepseek"])
            api_key = _resolve_api_key(provider, self._api_key)

            self._llm = LLM(
                model=f"openai/{model}",  # CrewAI uses litellm format
                api_key=api_key,
                base_url=config["base_url"],
                provider=config["provider"],
                temperature=temperature,
            )
            logger.info(
                "CrewAI LLM created: provider=%s model=%s base_url=%s",
                provider, model, config["base_url"],
            )

        return self._llm

    def register_tools(self, tools: list[Any]) -> None:
        """Register tools available to agents in this crew."""
        self._tools.extend(tools)

    def create_agent(
        self,
        role: str,
        goal: str,
        backstory: str,
        tools: list[Any] | None = None,
        **kwargs: Any,
    ) -> CrewAIAgent:
        """Factory method for creating a CrewAI Agent with consistent config."""
        return CrewAIAgent(
            role=role,
            goal=goal,
            backstory=backstory,
            llm=self.llm,
            tools=tools or self._tools,
            verbose=True,
            allow_delegation=False,
            max_iter=kwargs.pop("max_iter", 5),
            **kwargs,
        )

    def create_task(
        self,
        description: str,
        expected_output: str,
        agent: CrewAIAgent,
        **kwargs: Any,
    ) -> Task:
        """Factory method for creating a Task."""
        return Task(
            description=description,
            expected_output=expected_output,
            agent=agent,
            **kwargs,
        )

    def build_crew(
        self,
        agents: list[CrewAIAgent],
        tasks: list[Task],
        process: Process = Process.sequential,
    ) -> Crew:
        """Assemble the crew."""
        return Crew(
            agents=agents,
            tasks=tasks,
            process=process,
            verbose=True,
        )

    def kickoff(self, inputs: dict[str, Any] | None = None) -> str:
        """Run the crew. Override in subclasses for custom logic."""
        raise NotImplementedError("Subclasses must implement kickoff()")
