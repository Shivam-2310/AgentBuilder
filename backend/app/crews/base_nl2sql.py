"""Base NL2SQL (Natural Language to SQL) crew template."""

import logging
import sqlite3
from typing import Any

from crewai import Process

from app.crews.base import BaseCrew

logger = logging.getLogger(__name__)


class BaseNL2SQLCrew(BaseCrew):
    """Template for NL2SQL agent crews.

    Translates natural language questions into SQL queries against
    an uploaded SQLite database.
    """

    def __init__(
        self,
        agent_config: dict[str, Any],
        runtime_config: dict[str, Any],
        db_path: str | None = None,
        api_key: str | None = None,
    ) -> None:
        super().__init__(agent_config, runtime_config, api_key)
        self.db_path = db_path
        self._schema_info: str | None = None

    def _get_schema_info(self) -> str:
        """Extract schema information from the database."""
        if self._schema_info is not None:
            return self._schema_info

        if not self.db_path:
            return "No database connected."

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Get tables
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
            tables = cursor.fetchall()

            schema_parts = []
            for (table_name,) in tables:
                cursor.execute(f"PRAGMA table_info('{table_name}')")
                columns = cursor.fetchall()
                col_descs = [
                    f"  {col[1]} ({col[2]})" for col in columns
                ]
                schema_parts.append(f"Table: {table_name}\n" + "\n".join(col_descs))

                # Sample row count
                cursor.execute(f"SELECT COUNT(*) FROM '{table_name}'")
                count = cursor.fetchone()[0]
                schema_parts[-1] += f"\n  Rows: {count}"

            conn.close()
            self._schema_info = "\n\n".join(schema_parts)
            return self._schema_info

        except Exception as e:
            logger.error("Schema discovery failed: %s", e)
            return f"Error reading schema: {e}"

    def _execute_sql(self, query: str) -> tuple[list[dict], str | None]:
        """Execute a SQL query against the database. Enforces read-only."""
        if not self.db_path:
            return [], "No database connected."

        # Safety: enforce read-only
        read_only = self.runtime_config.get("read_only", True)
        if read_only:
            normalized = query.strip().upper()
            if not normalized.startswith("SELECT"):
                return [], "Only SELECT queries are allowed for this agent."

        # Enforce row limit
        max_rows = self.runtime_config.get("max_query_rows", 100)

        try:
            conn = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(query)
            rows = cursor.fetchall()[:max_rows]
            conn.close()

            results = [dict(row) for row in rows]
            return results, None

        except Exception as e:
            return [], str(e)

    def build_crew(self) -> Any:
        """Build a standard NL2SQL crew."""
        schema_info = self._get_schema_info()

        sql_generator = self.create_agent(
            role="SQL Query Generator",
            goal=(
                "Convert natural language questions into accurate SQL queries "
                "based on the database schema."
            ),
            backstory=(
                "You are an expert SQL developer who understands database schemas "
                "deeply. You write safe, efficient queries and always consider "
                "edge cases."
            ),
        )

        response_formatter = self.create_agent(
            role="Response Formatter",
            goal=(
                "Take SQL query results and format them into natural, "
                "easy-to-understand responses for the user."
            ),
            backstory=(
                "You excel at translating raw data into conversational insights. "
                "You present numbers clearly, highlight key findings, and never "
                "expose raw SQL or technical details unless asked."
            ),
        )

        generate_sql_task = self.create_task(
            description=(
                f"Database Schema:\n{schema_info}\n\n"
                "Convert this natural language question to a SQL query: {query}\n\n"
                "Rules:\n"
                "1. Only generate SELECT queries\n"
                "2. Add reasonable LIMIT if not specified\n"
                "3. Use proper JOINs where needed\n"
                "4. Return ONLY the SQL query, no explanation"
            ),
            expected_output="A valid SQL SELECT query",
            agent=sql_generator,
        )

        format_response_task = self.create_task(
            description=(
                "Query: {query}\n"
                "SQL executed: {sql_query}\n"
                "Results: {sql_results}\n"
                "Error (if any): {sql_error}\n\n"
                "Format these results into a natural, helpful response.\n"
                "Do NOT show the raw SQL unless the user asks for it.\n"
                "If there's an error, explain it simply without technical jargon."
            ),
            expected_output="A formatted natural language response",
            agent=response_formatter,
        )

        return self.build_crew(
            agents=[sql_generator, response_formatter],
            tasks=[generate_sql_task, format_response_task],
            process=Process.sequential,
        )

    def kickoff(self, inputs: dict[str, Any] | None = None) -> str:
        """Run the NL2SQL crew with query execution."""
        crew = self.build_crew()
        return crew.kickoff(inputs=inputs)
