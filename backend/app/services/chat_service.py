"""Chat service — SSE streaming for deployed agents.

Architecture:
- RAG agents: Async vector retrieval → streaming LLM with context
- NL2SQL agents: Schema-aware LLM generates SQL → execute → format results
- CrewAI crews are used for build pipelines and complex orchestration.
  For low-latency streaming chat, we use the infrastructure layer directly.
"""

import asyncio
import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings


# Module-level helper (used by static methods, no self needed)
def _extract_table_names_sync(db_path: str) -> list[str]:
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
        names = [r[0] for r in cursor.fetchall()]
        conn.close()
        return names
    except Exception:
        return []
from app.infrastructure.embeddings.factory import EmbeddingFactory
from app.infrastructure.llm.factory import LLMFactory
from app.infrastructure.vector_store.factory import VectorStoreFactory
from app.models.agent import Agent
from app.models.analytics import AnalyticsEvent
from app.repositories.conversation_repository import ConversationRepository

logger = logging.getLogger(__name__)


class ChatService:
    """Handles chat message processing and SSE streaming for deployed agents."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.conv_repo = ConversationRepository(db)

    # ── Public API ──────────────────────────────────────────────────────

    async def stream_response(
        self,
        agent: Agent,
        message: str,
        session_id: str,
    ) -> AsyncIterator[dict[str, Any]]:
        """Process a chat message and stream the AI response via SSE events.

        Routes to the appropriate handler based on agent type.
        """
        try:
            conversation = await self._get_or_create_conversation(agent.id, session_id, message)
            history = await self._get_history(agent.id, conversation.id)

            if agent.agent_type == "rag":
                handler = self._handle_rag_chat
            elif agent.agent_type == "nl2sql":
                handler = self._handle_nl2sql_chat
            else:
                handler = self._handle_generic_chat

            full_response = ""
            sources = []
            metadata = {}

            async for event in handler(agent, message, history):
                # Parse SSE data (JSON string → dict) for internal tracking
                raw_data = event.get("data", "{}")
                parsed = json.loads(raw_data) if isinstance(raw_data, str) else raw_data

                if event["event"] == "token":
                    full_response += parsed.get("text", "")
                elif event["event"] == "sources":
                    sources = parsed.get("sources", [])
                elif event["event"] == "metadata":
                    metadata.update(parsed)
                yield event

            # Persist messages
            await self._save_message(agent.id, conversation.id, session_id, "user", message)
            await self._save_message(
                agent.id, conversation.id, session_id, "assistant",
                full_response, {"sources": sources, **metadata}
            )
            await self.conv_repo.increment_message_count(conversation.id)

            # Track analytics
            self.db.add(AnalyticsEvent(
                agent_id=agent.id,
                conversation_id=conversation.id,
                session_id=session_id,
                event_type="message_sent",
                payload=json.dumps({"message_length": len(message)}),
            ))
            await self.db.commit()

            yield {"event": "done", "data": json.dumps({"message_id": str(uuid.uuid4())})}

        except Exception as e:
            logger.error("Chat error for agent %s: %s", agent.id, e, exc_info=True)
            yield {"event": "error", "data": json.dumps({"message": str(e)})}

    # ── RAG Chat Handler ────────────────────────────────────────────────

    async def _handle_rag_chat(
        self, agent: Agent, message: str, history: list[dict]
    ) -> AsyncIterator[dict[str, Any]]:
        """RAG agent: retrieve from vector store → stream LLM with context."""
        runtime = agent.runtime_config
        context = ""
        sources = []

        # Vector retrieval
        try:
            embedding_provider = EmbeddingFactory.create("local")
            vector_store = VectorStoreFactory.create(
                "chromadb",
                agent_id=agent.id,
                persist_directory=settings.CHROMA_DATA_DIR,
            )
            query_embedding = await embedding_provider.embed_query(message)
            results = await vector_store.search(
                query_embedding,
                top_k=runtime.top_k if runtime else 5,
            )

            if results:
                context_parts = []
                for i, r in enumerate(results):
                    src = r.metadata.get("filename", "Unknown")
                    context_parts.append(f"[Source: {src}]\n{r.content}")
                    sources.append({
                        "content": r.content[:300],
                        "filename": src,
                        "score": round(r.score, 3),
                    })
                context = "\n\n---\n\n".join(context_parts)
        except Exception as e:
            logger.warning("RAG retrieval failed for agent %s: %s", agent.id, e)

        # Build system prompt with context
        system_prompt = self._build_system_prompt(agent, context)
        llm_messages = self._build_llm_messages(system_prompt, history, message, runtime)

        # Stream LLM
        llm = await self._create_llm(agent)
        async for token in llm.stream(llm_messages):
            yield {"event": "token", "data": json.dumps({"text": token}, ensure_ascii=False)}

        if sources:
            yield {"event": "sources", "data": json.dumps({"sources": sources})}

    # ── NL2SQL Chat Handler ─────────────────────────────────────────────

    async def _handle_nl2sql_chat(
        self, agent: Agent, message: str, history: list[dict]
    ) -> AsyncIterator[dict[str, Any]]:
        """NL2SQL agent: discover schema → generate SQL → execute → format."""
        runtime = agent.runtime_config
        db_path = self._get_nl2sql_db_path(agent.id)

        if not db_path or not Path(db_path).exists():
            yield {"event": "token", "data": json.dumps(
                {"text": "I'm sorry, the database for this agent is not available. Please contact the administrator."}
            )}
            return

        # Discover schema
        schema_info = await self._discover_schema(db_path)
        allowed_tables = self._get_allowed_tables(runtime)

        # Step 1: Generate SQL from natural language
        sql_system = (
            f"You are a SQL expert. Given a database schema and a user question, "
            f"generate a valid SQLite SELECT query.\n\n"
            f"Database Schema:\n{schema_info}\n\n"
            f"Allowed Tables: {', '.join(allowed_tables) if allowed_tables else 'All'}\n\n"
            f"Rules:\n"
            f"1. Generate ONLY a SELECT query — no INSERT, UPDATE, DELETE, DROP\n"
            f"2. Add a LIMIT clause (max {runtime.max_query_rows if runtime else 100} rows)\n"
            f"3. Use proper JOINs where needed\n"
            f"4. Return ONLY the SQL query, no explanation, no markdown formatting"
        )
        sql_messages = [
            {"role": "system", "content": sql_system},
            {"role": "user", "content": message},
        ]

        llm = await self._create_llm(agent, temperature=0.1)
        sql_response = await llm.generate(sql_messages)
        sql_query = self._extract_sql(sql_response.content)

        yield {"event": "metadata", "data": json.dumps({"sql_query": sql_query})}

        # Step 2: Execute SQL
        max_rows = runtime.max_query_rows if runtime else 100
        results, error = await self._execute_sql(db_path, sql_query, allowed_tables, max_rows)
        if error:
            yield {"event": "token", "data": json.dumps(
                {"text": f"I wasn't able to answer that query. {error}"}
            )}
            return

        if not results:
            yield {"event": "token", "data": json.dumps(
                {"text": "The query returned no results. Try rephrasing your question."}
            )}
            return

        # Step 3: Format results
        results_json = json.dumps(results, default=str)
        format_system = (
            f"You are a helpful data assistant. Convert these SQL query results "
            f"into a natural, conversational response.\n\n"
            f"Original Question: {message}\n"
            f"SQL Query: {sql_query}\n"
            f"Results ({len(results)} rows): {results_json}\n\n"
            f"Rules:\n"
            f"1. Present findings clearly and naturally\n"
            f"2. Highlight key numbers and insights\n"
            f"3. Do NOT show the raw SQL or row data unless asked\n"
            f"4. If results seem incomplete, mention the row limit"
        )
        format_messages = [{"role": "system", "content": format_system}]

        llm = await self._create_llm(agent)
        async for token in llm.stream(format_messages):
            yield {"event": "token", "data": json.dumps({"text": token}, ensure_ascii=False)}

        yield {"event": "sources", "data": json.dumps({"sources": [
            {"content": f"SQL: {sql_query}", "filename": f"Query ({len(results)} rows)", "score": 1.0}
        ]})}

    # ── Generic Chat Handler ────────────────────────────────────────────

    async def _handle_generic_chat(
        self, agent: Agent, message: str, history: list[dict]
    ) -> AsyncIterator[dict[str, Any]]:
        """Fallback: direct LLM chat with no retrieval."""
        runtime = agent.runtime_config
        system_prompt = self._build_system_prompt(agent)
        llm_messages = self._build_llm_messages(system_prompt, history, message, runtime)
        llm = await self._create_llm(agent)

        async for token in llm.stream(llm_messages):
            yield {"event": "token", "data": json.dumps({"text": token}, ensure_ascii=False)}

    # ── Helpers ─────────────────────────────────────────────────────────

    def _build_system_prompt(self, agent: Agent, context: str = "") -> str:
        """Build the system prompt from agent config, optionally with RAG context."""
        runtime = agent.runtime_config
        prompt = runtime.system_prompt if runtime and runtime.system_prompt else None
        if not prompt:
            prompt = f"You are {agent.name}, a helpful AI assistant."

        if agent.description:
            prompt += f"\n\nAbout this agent: {agent.description}"

        if context:
            prompt += (
                f"\n\nUse the following context to answer questions. "
                f"Always cite sources when using specific information. "
                f"If the answer is not in the context, say so honestly.\n\n"
                f"Context:\n{context}"
            )

        # Add general guardrails
        prompt += (
            "\n\nGuidelines:\n"
            "- Be helpful, accurate, and conversational\n"
            "- If you're unsure, say so rather than guessing\n"
            "- Keep responses focused and relevant"
        )

        return prompt

    def _build_llm_messages(
        self,
        system_prompt: str,
        history: list[dict],
        message: str,
        runtime: Any,
    ) -> list[dict]:
        """Build the full message list: system + history + current message."""
        messages = [{"role": "system", "content": system_prompt}]

        retention = runtime.conversation_retention if runtime else 10
        for h in history[-(retention * 2):]:
            messages.append({"role": h["role"], "content": h["content"]})

        messages.append({"role": "user", "content": message})
        return messages

    async def _create_llm(self, agent: Agent, temperature: float | None = None):
        """Create an LLM provider instance, preferring user-configured API keys."""
        runtime = agent.runtime_config
        temp = temperature if temperature is not None else (runtime.temperature if runtime else 0.7)

        # Try to find user-configured API key
        api_key = await self._get_user_api_key(agent.user_id, agent.provider)

        return LLMFactory.create(
            provider=agent.provider,
            model=agent.model,
            api_key=api_key,
            temperature=temp,
        )

    async def _get_user_api_key(self, user_id: str, provider: str) -> str | None:
        """Look up a user's configured API key for a given provider."""
        try:
            from sqlalchemy import select
            from app.models.provider import ProviderConfig, ApiKey
            from app.infrastructure.storage.factory import _get_cipher as get_cipher_module

            result = await self.db.execute(
                select(ApiKey.encrypted_key)
                .join(ProviderConfig, ApiKey.provider_config_id == ProviderConfig.id)
                .where(
                    ProviderConfig.user_id == user_id,
                    ProviderConfig.provider == provider,
                    ProviderConfig.is_active == True,
                )
            )
            row = result.first()
            if row:
                try:
                    from app.services.provider_service import _get_cipher
                    cipher = _get_cipher()
                    return cipher.decrypt(row[0].encode()).decode()
                except Exception:
                    return None
        except Exception:
            pass
        return None

    async def _get_or_create_conversation(
        self, agent_id: str, session_id: str, message: str
    ):
        """Get or create a conversation for this session."""
        conv = await self.conv_repo.get_by_session(agent_id, session_id)
        if not conv:
            title = message.strip()[:80] + ("..." if len(message) > 80 else "")
            conv = await self.conv_repo.create(
                agent_id=agent_id,
                session_id=session_id,
                title=title,
            )
        return conv

    # ── History Persistence ─────────────────────────────────────────────

    async def _get_history(self, agent_id: str, conversation_id: str) -> list[dict]:
        """Load conversation history from per-agent SQLite DB (non-blocking)."""
        db_path = self._agent_db_path(agent_id)
        if not db_path.exists():
            return []

        return await asyncio.to_thread(
            self._get_history_sync, str(db_path), conversation_id, agent_id
        )

    @staticmethod
    def _get_history_sync(db_path_str: str, conversation_id: str, agent_id: str) -> list[dict]:
        try:
            conn = sqlite3.connect(db_path_str)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                "SELECT role, content FROM messages "
                "WHERE conversation_id = ? ORDER BY created_at ASC",
                (conversation_id,),
            )
            rows = cursor.fetchall()
            conn.close()
            return [{"role": r["role"], "content": r["content"]} for r in rows]
        except Exception as e:
            logger.error("Failed to load history for agent %s: %s", agent_id, e)
            return []

    async def _save_message(
        self, agent_id: str, conversation_id: str, session_id: str,
        role: str, content: str, metadata: dict | None = None,
    ) -> None:
        """Save a message to the per-agent SQLite DB (non-blocking)."""
        db_path = str(self._agent_db_path(agent_id))
        await asyncio.to_thread(self._ensure_message_table_sync, db_path)
        await asyncio.to_thread(
            self._save_message_sync,
            db_path, str(uuid.uuid4()), conversation_id, session_id,
            role, content, json.dumps(metadata) if metadata else None,
        )

    @staticmethod
    def _save_message_sync(
        db_path: str, msg_id: str, conversation_id: str, session_id: str,
        role: str, content: str, metadata_json: str | None,
    ) -> None:
        conn = sqlite3.connect(db_path)
        conn.execute(
            "INSERT INTO messages (id, conversation_id, session_id, role, content, metadata, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (msg_id, conversation_id, session_id, role, content, metadata_json,
             datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        conn.close()

    def _agent_db_path(self, agent_id: str) -> Path:
        return Path(settings.AGENTS_DB_DIR) / f"{agent_id}.db"

    @staticmethod
    def _ensure_message_table_sync(db_path: str) -> None:
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                metadata TEXT,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_msg_conv ON messages(conversation_id, created_at);
            CREATE INDEX IF NOT EXISTS idx_msg_session ON messages(session_id, created_at);
        """)
        conn.commit()
        conn.close()

    # ── NL2SQL Helpers ──────────────────────────────────────────────────

    def _get_nl2sql_db_path(self, agent_id: str) -> str | None:
        """Find the uploaded SQLite database for an NL2SQL agent."""
        uploads_dir = Path(settings.UPLOADS_DIR) / agent_id
        if not uploads_dir.exists():
            return None
        for f in uploads_dir.iterdir():
            if f.suffix in (".db", ".sqlite"):
                return str(f)
        return None

    async def _discover_schema(self, db_path: str) -> str:
        """Extract schema information from a SQLite database (non-blocking)."""
        return await asyncio.to_thread(self._discover_schema_sync, db_path)

    @staticmethod
    def _discover_schema_sync(db_path: str) -> str:
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%'"
            )
            tables = cursor.fetchall()

            parts = []
            for (table_name,) in tables:
                cursor.execute(f"PRAGMA table_info('{table_name}')")
                columns = cursor.fetchall()
                col_descs = [f"  {col[1]} ({col[2]})" for col in columns]
                cursor.execute(f"SELECT COUNT(*) FROM '{table_name}'")
                count = cursor.fetchone()[0]
                parts.append(f"Table: {table_name} ({count} rows)\n" + "\n".join(col_descs))

            conn.close()
            return "\n\n".join(parts) if parts else "No tables found."
        except Exception as e:
            return f"Schema error: {e}"

    @staticmethod
    def _get_allowed_tables(runtime: Any) -> list[str]:
        """Parse allowed tables from runtime config."""
        if not runtime or not runtime.allowed_tables:
            return []
        try:
            return json.loads(runtime.allowed_tables)
        except (json.JSONDecodeError, TypeError):
            return []

    async def _execute_sql(
        self, db_path: str, query: str,
        allowed_tables: list[str], max_rows: int
    ) -> tuple[list[dict], str | None]:
        """Execute a SQL query (non-blocking)."""
        return await asyncio.to_thread(
            self._execute_sql_sync, db_path, query, allowed_tables, max_rows
        )

    @staticmethod
    def _execute_sql_sync(
        db_path: str, query: str,
        allowed_tables: list[str], max_rows: int,
    ) -> tuple[list[dict], str | None]:
        """Execute a SQL query. Enforces read-only and table restrictions."""
        normalized = query.strip().upper()

        # Safety: SELECT only
        if not normalized.startswith("SELECT"):
            return [], "Only SELECT queries are allowed."

        # Safety: check allowed tables
        if allowed_tables:
            query_lower = query.lower()
            for table in _extract_table_names_sync(db_path):
                if table.lower() not in [t.lower() for t in allowed_tables]:
                    if table.lower() in query_lower:
                        return [], f"Access to table '{table}' is not permitted."

        try:
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(query)
            rows = cursor.fetchall()
            conn.close()
            return [dict(row) for row in rows[:max_rows]], None
        except Exception as e:
            return [], str(e)

    @staticmethod
    def _extract_table_names(db_path: str) -> list[str]:
        return _extract_table_names_sync(db_path)

    def _extract_sql(self, text: str) -> str:
        """Extract SQL query from LLM response (handles markdown code blocks)."""
        text = text.strip()
        if "```" in text:
            lines = text.split("\n")
            sql_lines = []
            in_block = False
            for line in lines:
                if line.startswith("```"):
                    if in_block:
                        break
                    in_block = True
                    continue
                if in_block:
                    sql_lines.append(line)
            if sql_lines:
                return "\n".join(sql_lines).strip()
        # If no code block, return as-is
        return text
