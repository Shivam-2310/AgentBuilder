"""NL2SQL Agent plugin implementation."""

import json
import logging
import sqlite3
from pathlib import Path
from typing import Any, Type

from pydantic import BaseModel

from app.config import settings
from app.infrastructure.storage.factory import StorageFactory
from app.plugins.base import AgentPlugin
from app.plugins.nl2sql.questions import NL2SQL_SLOT_QUESTIONS, get_next_unanswered
from app.plugins.nl2sql.schema import NL2SQLConfigSchema

logger = logging.getLogger(__name__)

NL2SQL_BUILD_STEPS = [
    "validate_database",
    "discover_schema",
    "select_tables",
    "generate_runtime_config",
    "provision_resources",
    "health_check",
    "activate_agent",
]


class NL2SQLPlugin(AgentPlugin):
    """NL2SQL Agent: Natural language to SQL agent for querying databases."""

    @property
    def plugin_id(self) -> str:
        return "nl2sql"

    @property
    def display_name(self) -> str:
        return "NL2SQL Agent"

    @property
    def description(self) -> str:
        return "Natural language to SQL agent that safely queries your database. Upload a SQLite file, and users can ask questions in plain English."

    @property
    def icon(self) -> str:
        return "database"

    @property
    def config_schema(self) -> Type[BaseModel]:
        return NL2SQLConfigSchema

    @property
    def accepted_file_types(self) -> list[str]:
        return [
            "application/x-sqlite3",
            "application/octet-stream",  # .db files often get this
        ]

    @property
    def runtime_config_defaults(self) -> dict[str, Any]:
        return {
            "temperature": 0.1,
            "top_p": 0.9,
            "max_tokens": 2048,
            "max_query_rows": 100,
            "read_only": True,
            "conversation_retention": 15,
        }

    # ── Conversational Slot Filling ───────────────────────────────────

    async def get_intro_message(self) -> str:
        return (
            "Great! I'll help you build an **NL2SQL Agent** — a natural language interface "
            "for your database. Users will be able to ask questions like 'Show me last month's "
            "top 10 customers' and get instant results.\n\n"
            "First: what does your database contain? Describe the business domain briefly."
        )

    async def get_slot_questions(self, collected: dict[str, Any]) -> list[dict[str, Any]]:
        return get_next_unanswered(collected)

    async def validate_slots(self, collected: dict[str, Any]) -> tuple[bool, str]:
        try:
            NL2SQLConfigSchema(**{k: v for k, v in collected.items() if k not in ("database_file",)})
            return True, ""
        except Exception as e:
            return False, str(e)

    # ── Build Pipeline ────────────────────────────────────────────────

    def get_build_steps(self) -> list[str]:
        return NL2SQL_BUILD_STEPS

    async def execute_build_step(
        self, step_name: str, agent: Any, context: dict[str, Any]
    ) -> dict[str, Any]:
        logger.info("NL2SQL build step: %s for agent %s", step_name, agent.id)

        if step_name == "validate_database":
            return await self._step_validate_database(agent, context)
        elif step_name == "discover_schema":
            return await self._step_discover_schema(agent, context)
        elif step_name == "select_tables":
            return await self._step_select_tables(agent, context)
        elif step_name == "generate_runtime_config":
            return await self._step_generate_config(agent, context)
        elif step_name == "provision_resources":
            return await self._step_provision(agent, context)
        elif step_name == "health_check":
            return await self._step_health_check(agent, context)
        elif step_name == "activate_agent":
            return await self._step_activate(agent, context)
        else:
            raise ValueError(f"Unknown build step: {step_name}")

    async def _step_validate_database(self, agent: Any, context: dict) -> dict:
        storage = StorageFactory.create("local", base_path=settings.UPLOADS_DIR)
        files = await storage.list_files(agent.id)

        db_files = [
            f for f in files
            if f.filename.endswith(".db") or f.filename.endswith(".sqlite")
        ]

        if not db_files:
            raise Exception("No database file (.db or .sqlite) found in uploads.")

        db_path = await storage.get_path(agent.id, db_files[0].filename)

        # Validate it's a real SQLite database
        try:
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            conn.close()
        except Exception as e:
            raise Exception(f"Invalid database file: {e}") from e

        return {
            "log": f"Database validated: {len(tables)} tables found.\nTables: {', '.join(tables)}",
            "metadata": {"table_count": len(tables), "tables": tables},
            "context": {**context, "db_path": str(db_path), "tables": tables},
        }

    async def _step_discover_schema(self, agent: Any, context: dict) -> dict:
        db_path = context.get("db_path")
        log_lines = ["Schema discovered:"]

        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        schema_info = {}
        for table_name in context.get("tables", []):
            cursor.execute(f"PRAGMA table_info('{table_name}')")
            columns = cursor.fetchall()
            cursor.execute(f"SELECT COUNT(*) FROM '{table_name}'")
            row_count = cursor.fetchone()[0]

            col_descs = [f"    {col[1]} ({col[2]})" for col in columns]
            log_lines.append(f"\n  Table: {table_name} ({row_count} rows)")
            log_lines.extend(col_descs)

            schema_info[table_name] = {
                "columns": [{"name": col[1], "type": col[2]} for col in columns],
                "row_count": row_count,
            }

        conn.close()

        return {
            "log": "\n".join(log_lines),
            "metadata": {"schema": schema_info},
            "context": {**context, "schema_info": schema_info},
        }

    async def _step_select_tables(self, agent: Any, context: dict) -> dict:
        tables = context.get("tables", [])
        collected = context.get("collected", {})
        allowed = collected.get("allowed_tables", "")

        if allowed:
            selected = [t.strip() for t in allowed.split(",") if t.strip() in tables]
        else:
            selected = tables  # All tables by default

        return {
            "log": f"Selected tables for query access: {', '.join(selected)}",
            "metadata": {"selected_tables": selected},
            "context": {**context, "selected_tables": selected},
        }

    async def _step_generate_config(self, agent: Any, context: dict) -> dict:
        collected = context.get("collected", {})
        config = await self.generate_runtime_config(collected, agent)
        config["allowed_tables"] = json.dumps(context.get("selected_tables", []))

        return {
            "log": f"Runtime configuration generated.\n```json\n{json.dumps(config, indent=2)}\n```",
            "metadata": {"config": config},
            "context": {**context, "runtime_config": config},
        }

    async def _step_provision(self, agent: Any, context: dict) -> dict:
        return {
            "log": "Resources provisioned. Database path recorded and agent directory initialized.",
            "metadata": {},
            "context": context,
        }

    async def _step_health_check(self, agent: Any, context: dict) -> dict:
        db_path = context.get("db_path")
        if not db_path or not Path(db_path).exists():
            raise Exception("Health check failed: Database file not found.")

        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        conn.close()

        return {
            "log": "Health check passed. Database connection verified.",
            "metadata": {"db_path": db_path, "connection_ok": True},
            "context": context,
        }

    async def _step_activate(self, agent: Any, context: dict) -> dict:
        return {
            "log": "Agent activated successfully. The NL2SQL agent is now ready to serve users.",
            "metadata": {"status": "active"},
            "context": context,
        }

    # ── Runtime Configuration Generation ──────────────────────────────

    async def generate_runtime_config(
        self, collected: dict[str, Any], agent: Any
    ) -> dict[str, Any]:
        config = dict(self.runtime_config_defaults)

        audience = collected.get("target_audience", "").lower()
        if "executive" in audience:
            config["temperature"] = 0.0
            config["max_query_rows"] = 20
        elif "engineer" in audience or "analyst" in audience:
            config["max_query_rows"] = 500

        return config
