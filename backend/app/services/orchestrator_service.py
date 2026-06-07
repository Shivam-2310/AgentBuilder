"""Orchestrator service — conversational agent building via SSE.

Uses the plugin system for: agent type selection, slot-filling questions,
validation, and build pipeline execution.
"""

import json
import logging
from typing import Any, AsyncIterator

from app.infrastructure.llm.factory import LLMFactory
from app.plugins.registry import PluginRegistry

logger = logging.getLogger(__name__)

DISCOVERY_PROMPT = """You are the AgentBuilder Master Orchestrator — an AI that helps users create and deploy AI agents through conversation.

## Available Agent Types
{plugin_catalog}

## Your Job
1. Understand what the user wants to build through natural conversation
2. Once you understand, tell them which agent type you recommend and why
3. Be conversational and friendly — ask ONE question at a time
4. NEVER ask about technical AI settings (chunk size, temperature, top-K, etc.)
5. If their intent is unclear, ask clarifying questions

Current phase: discovery
"""

SLOT_FILLING_PROMPT = """You are the AgentBuilder Master Orchestrator helping a user build an agent.

## Selected Agent Type: {plugin_name}
{plugin_description}

## Current Question to Ask
{current_question}

## What We've Collected So Far
{collected_info}

## Instructions
1. Ask ONLY the current question above, naturally and conversationally
2. Acknowledge the user's answer before moving on
3. If the user's answer is unclear, ask for clarification
4. NEVER ask about technical AI settings
5. Do NOT ask more than one question at a time
6. Be encouraging — they're building something cool!

Current phase: slot_filling (field: {current_field})
"""

CONFIRMATION_PROMPT = """You are the AgentBuilder Master Orchestrator.

## Agent to Build
Type: {plugin_name}
Requirements collected:
{collected_info}

## Instructions
1. Summarize what you'll build in a clear, enthusiastic way
2. Ask the user to confirm by giving the agent a name
3. Example: "Great! I'll build you a RAG chatbot for HR documents. What would you like to name it?"
4. Be specific about what was collected

Current phase: confirmation
"""


class OrchestratorService:
    """Manages the conversational agent building process with plugin integration."""

    def __init__(self) -> None:
        self._conversations: dict[str, list[dict]] = {}
        self._collected: dict[str, dict[str, Any]] = {}
        self._selected_plugin: dict[str, str] = {}
        self._state: dict[str, str] = {}  # "discovery" | "slot_filling" | "confirmation"
        self._question_index: dict[str, int] = {}  # current slot question index
        self._questions_cache: dict[str, list[dict]] = {}  # cached slot questions per session

    # ── Public API ──────────────────────────────────────────────────────

    async def stream_chat(
        self,
        session_id: str,
        user_message: str,
        provider: str = "deepseek",
        model: str = "deepseek-chat",
        user_id: str = "",
    ) -> AsyncIterator[str]:
        """Process a user message and stream the orchestrator's response."""

        self._init_session(session_id, user_id)
        self._conversations[session_id].append({"role": "user", "content": user_message})

        state = self._state[session_id]
        plugin_id = self._selected_plugin.get(session_id)

        # ── Discovery Phase ──────────────────────────────────────────
        if state == "discovery":
            async for token in self._handle_discovery(session_id, user_message, provider, model):
                yield token

        # ── Slot Filling Phase ───────────────────────────────────────
        elif state == "slot_filling" and plugin_id:
            async for token in self._handle_slot_filling(session_id, plugin_id, user_message, provider, model):
                yield token

        # ── Confirmation Phase ────────────────────────────────────────
        elif state == "confirmation" and plugin_id:
            async for token in self._handle_confirmation(session_id, plugin_id, user_message, provider, model):
                yield token

    async def get_history(self, session_id: str) -> list[dict]:
        return self._conversations.get(session_id, [])

    async def get_collected(self, session_id: str) -> dict:
        return self._collected.get(session_id, {})

    async def update_collected(self, session_id: str, data: dict) -> None:
        self._collected.setdefault(session_id, {}).update(data)

    # ── Phase Handlers ──────────────────────────────────────────────────

    async def _handle_discovery(
        self, session_id: str, user_message: str, provider: str, model: str
    ) -> AsyncIterator[str]:
        """Discovery phase: detect agent type from user's description."""
        plugins = PluginRegistry.list_all()
        catalog = self._build_catalog(plugins)
        prompt = DISCOVERY_PROMPT.format(plugin_catalog=catalog)

        messages = [{"role": "system", "content": prompt}] + self._conversations[session_id][-10:]

        response_text = ""
        llm = LLMFactory.create(provider=provider, model=model)

        async for token in llm.stream(messages):
            response_text += token
            yield token

        self._conversations[session_id].append({"role": "assistant", "content": response_text})

        # Try to detect plugin selection from the conversation
        await self._detect_plugin_selection(session_id, user_message, response_text)

    async def _handle_slot_filling(
        self, session_id: str, plugin_id: str, user_message: str, provider: str, model: str
    ) -> AsyncIterator[str]:
        """Slot filling phase: ask plugin-defined questions one at a time."""
        plugin = PluginRegistry.get(plugin_id)
        collected = self._collected.get(session_id, {})

        # Try to extract answer for current field from user message
        current_field = await self._get_current_field(session_id, plugin_id)
        if current_field:
            # Find the question definition to get its type
            remaining = await plugin.get_slot_questions(collected)
            current_q = remaining[0] if remaining else {}
            # Parse the user's answer to the correct type
            parsed_value = self._parse_answer(user_message.strip(), current_q)
            self._collected[session_id][current_field] = parsed_value

        # Check if all slots are filled
        remaining_questions = await plugin.get_slot_questions(self._collected.get(session_id, {}))
        if not remaining_questions:
            self._state[session_id] = "confirmation"
            # Stream the confirmation message
            collected_info = json.dumps(self._collected.get(session_id, {}), indent=2)
            prompt = CONFIRMATION_PROMPT.format(
                plugin_name=plugin.display_name,
                collected_info=collected_info,
            )
            messages = [{"role": "system", "content": prompt}] + self._conversations[session_id][-6:]
            response_text = ""
            llm = LLMFactory.create(provider=provider, model=model)
            async for token in llm.stream(messages):
                response_text += token
                yield token
            self._conversations[session_id].append({"role": "assistant", "content": response_text})
            return

        # Get the next question
        next_q = remaining_questions[0]
        collected_info = json.dumps(self._collected.get(session_id, {}), indent=2)

        prompt = SLOT_FILLING_PROMPT.format(
            plugin_name=plugin.display_name,
            plugin_description=plugin.description,
            current_question=next_q.get("question", ""),
            collected_info=collected_info,
            current_field=next_q.get("field", "unknown"),
        )

        messages = [{"role": "system", "content": prompt}] + self._conversations[session_id][-8:]

        response_text = ""
        llm = LLMFactory.create(provider=provider, model=model)

        async for token in llm.stream(messages):
            response_text += token
            yield token

        self._conversations[session_id].append({"role": "assistant", "content": response_text})

    async def _handle_confirmation(
        self, session_id: str, plugin_id: str, user_message: str, provider: str, model: str
    ) -> AsyncIterator[str]:
        """Confirmation phase: user names the agent, then the agent is created."""
        plugin = PluginRegistry.get(plugin_id)
        collected = self._collected.get(session_id, {})

        # Check if user provided a name
        if "agent_name" not in collected:
            collected["agent_name"] = user_message.strip()
            self._collected[session_id] = collected

            # Validate all requirements
            is_valid, error = await plugin.validate_slots(collected)
            if not is_valid:
                # Clear the bad field value so we re-ask for it
                error_field = self._extract_field_from_error(error)
                if error_field and error_field in collected:
                    del collected[error_field]
                    self._collected[session_id] = collected

                # Use string concatenation to avoid f-string KeyError from Pydantic braces
                error_msg = (
                    "Something's not quite right: " + error + ". Let me ask again."
                )
                yield error_msg
                self._state[session_id] = "slot_filling"
                self._conversations[session_id].append({"role": "assistant", "content": error_msg})
                return

            # ── Create the agent in the database ──────────────────────
            agent_name = collected.get("agent_name", "Untitled Agent")
            agent_type = plugin_id  # "rag" or "nl2sql"

            # Build a description from collected info
            desc_parts = []
            for key, value in collected.items():
                if key not in ("agent_name", "documents", "database_file") and not key.startswith("_"):
                    desc_parts.append(str(value)[:200])
            description = ". ".join(desc_parts[:3]) if desc_parts else None

            try:
                from app.database import async_session
                from app.services.agent_service import AgentService

                async with async_session() as db:
                    agent_service = AgentService(db)
                    agent = await agent_service.create_agent(
                        user_id=self._get_user_id(session_id),
                        name=agent_name,
                        agent_type=agent_type,
                        description=description,
                        provider=provider,
                        model=model,
                    )

                # Store created agent info
                self._collected[session_id]["_agent_id"] = agent.id
                self._collected[session_id]["_agent_slug"] = agent.slug

                # Build success summary
                summary = (
                    "Perfect! Your agent has been created.\n\n"
                    "**Name:** " + agent_name + "\n"
                    "**Type:** " + plugin.display_name + "\n"
                    "**Status:** Draft (ready to build)\n\n"
                    "Your agent **" + agent_name + "** is now in your dashboard. "
                    "Next steps:\n"
                    "1. Go to the agent's **Knowledge** tab to upload your files\n"
                    "2. Click **Build & Deploy** to activate your agent\n"
                    "3. Share the public URL with your users\n\n"
                    "You can find it at: /chat/" + agent.slug
                )

                self._conversations[session_id].append({"role": "assistant", "content": summary})
                yield summary

            except Exception as e:
                logger.error("Failed to create agent: %s", e, exc_info=True)
                error_msg = (
                    "I couldn't create your agent due to a system error: " + str(e) + ". "
                    "Please try again or create the agent manually from the dashboard."
                )
                yield error_msg
                self._conversations[session_id].append({"role": "assistant", "content": error_msg})

        else:
            agent_slug = self._collected[session_id].get("_agent_slug", "")
            yield (
                "Your agent is already in your dashboard! "
                "Go to /chat/" + agent_slug + " to upload files and build it."
            )

    def _get_user_id(self, session_id: str) -> str:
        """Get the user ID for a session. Defaults to a placeholder if not set."""
        # The user_id should be set when the orchestrator session is created
        return self._collected.get(session_id, {}).get("_user_id", "unknown")

    # ── Helpers ─────────────────────────────────────────────────────────

    def _init_session(self, session_id: str, user_id: str = "") -> None:
        if session_id not in self._conversations:
            self._conversations[session_id] = []
            self._collected[session_id] = {}
            self._state[session_id] = "discovery"
            self._question_index[session_id] = 0
        # Always update the user_id for every message — ensures it's never stale
        if user_id:
            self._collected.setdefault(session_id, {})["_user_id"] = user_id

    def _build_catalog(self, plugins: list[dict]) -> str:
        return "\n".join(
            f"- **{p['plugin_id']}**: {p['display_name']} — {p['description']}"
            for p in plugins
        )

    async def _detect_plugin_selection(
        self, session_id: str, user_msg: str, assistant_msg: str
    ) -> None:
        """Detect which plugin the conversation has selected."""
        if session_id in self._selected_plugin:
            return

        combined = (user_msg + " " + assistant_msg).lower()
        plugins = PluginRegistry.list_all()

        for plugin in plugins:
            pid = plugin["plugin_id"]
            name = plugin["display_name"].lower()
            if pid in combined or name in combined:
                self._selected_plugin[session_id] = pid
                self._state[session_id] = "slot_filling"
                logger.info("Session %s: plugin selected = %s", session_id, pid)
                return

    async def _get_current_field(self, session_id: str, plugin_id: str) -> str | None:
        """Get the field name for the current unanswered question."""
        plugin = PluginRegistry.get(plugin_id)
        remaining = await plugin.get_slot_questions(self._collected.get(session_id, {}))
        if remaining:
            return remaining[0].get("field")
        return None

    @staticmethod
    def _extract_field_from_error(error: str) -> str | None:
        """Extract the field name from a Pydantic validation error message."""
        import re
        # Pattern: "field_name\n  Input should be..." or "field_name\n  ..."
        # The first line after the count line is usually the field name
        lines = error.strip().split("\n")
        for line in lines:
            line = line.strip()
            # Skip the summary line
            if "validation error" in line.lower():
                continue
            # Skip lines that look like error descriptions
            if line.startswith("Input should be") or line.startswith("[type=") or line.startswith("For further"):
                continue
            # The field name should be a simple identifier
            if re.match(r'^[a-z_][a-z0-9_]*$', line, re.IGNORECASE):
                return line
        return None

    @staticmethod
    def _parse_answer(raw: str, question: dict) -> Any:
        """Parse a user's raw text answer into the correct type for the question.

        Handles:
        - boolean: yes/no/true/false/1/0 → True/False
        - select: fuzzy match against options list
        - file_upload / text: keep as-is
        """
        qtype = question.get("type", "text")

        if qtype == "boolean":
            cleaned = raw.lower().strip().rstrip("!.")
            # Check negation first — if the user is saying "don't" or "no", it's False
            negation_words = ["don't", "do not", "dont", "no ", "not ", "never", "skip", "without", "exclude", "hide", "optional"]
            affirmation_words = ["yes", "yep", "yeah", "sure", "absolutely", "definitely", "required", "please", "include", "show", "add", "want", "need", "indeed", "of course", "true"]

            # If starts with or contains strong negation → False
            stripped = cleaned.strip()
            if any(stripped.startswith(w) for w in ["no", "nope", "nah", "never", "skip", "don't", "dont", "do not"]):
                return False
            if any(stripped == w for w in ["false", "f", "0", "no", "n"]):
                return False

            # Explicit positive matches
            if stripped in ("yes", "y", "true", "t", "1", "yep", "yeah", "sure", "absolutely", "definitely", "required", "yes please", "of course", "indeed", "sure thing"):
                return True

            # Count affirmation vs negation signals
            aff_score = sum(1 for w in affirmation_words if w in cleaned)
            neg_score = sum(1 for w in negation_words if w in cleaned)

            if neg_score > aff_score:
                return False
            if aff_score > neg_score:
                return True

            # If "no" appears as a standalone word at the start
            if stripped.startswith("no ") or stripped == "no":
                return False

            # Default: return True for anything that looks affirmative
            return True

        if qtype == "select":
            options = question.get("options", [])
            if not options:
                return raw
            cleaned = raw.lower().strip().rstrip("!.")
            # Normalize: replace & with 'and' for comparison, remove extra spaces
            cleaned_norm = cleaned.replace("&", "and")
            # Try exact match first (normalized)
            for opt in options:
                opt_norm = opt.lower().replace("&", "and")
                if cleaned_norm == opt_norm:
                    return opt
            # Try contains match (normalized)
            for opt in options:
                opt_norm = opt.lower().replace("&", "and")
                if opt_norm in cleaned_norm or cleaned_norm in opt_norm:
                    return opt
            # Try individual word match (e.g., "concise" matches "Concise & Direct")
            cleaned_words = set(cleaned_norm.split())
            for opt in options:
                opt_words = set(opt.lower().replace("&", "and").split())
                if cleaned_words & opt_words:
                    return opt
            # Return raw — will be validated later
            return raw

        # text, file_upload — keep as-is
        return raw

    def get_state(self, session_id: str) -> dict:
        return {
            "phase": self._state.get(session_id, "discovery"),
            "plugin_id": self._selected_plugin.get(session_id),
            "collected": self._collected.get(session_id, {}),
        }
